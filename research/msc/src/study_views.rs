// Installed only under the private copy of emit::bitcode.
use super::super::shader::{
    HEAP_VIEWS, ROOT_CBV_SPACE, USER_DATA_SPACE, VIEW_INTEGER, VIEW_STRIDES,
};
use super::*;
use std::{env, fs};
include!("view_key.rs");

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Arm {
    binding: Origin,
    store: bool,
    coordinate: V,
    mask: Option<V>,
}
struct Decision {
    block: usize,
    yes: usize,
    no: usize,
    op: Arm,
}
struct Inspect<'a>(&'a Module, u32);
impl Inspect<'_> {
    fn op(&self, v: V) -> Option<&Op> {
        let V::Inst(i) = v else { return None };
        Some(&self.0.insts.get(i as usize)?.op)
    }
    fn simm(&self, v: V) -> Option<i32> {
        i32::try_from(self.0.int_value(v)?).ok()
    }
    fn imm(&self, v: V) -> Option<u32> {
        Some(self.simm(v)? as u32)
    }
    fn undef(&self, v: V) -> bool {
        matches!(v,V::Const(i) if self.0.consts[i as usize].1==Const::Undef)
    }
    fn call(&self, v: V, name: &str, code: u32) -> Option<&[V]> {
        let Op::Call(f, args) = self.op(v)? else {
            return None;
        };
        if self.0.funcs.get(*f as usize)?.name != name || self.imm(*args.first()?)? != code {
            return None;
        }
        Some(&args[1..])
    }
    fn aggregate(&self, v: V) -> Option<Vec<u32>> {
        let V::Const(i) = v else { return None };
        let Const::Aggregate(values) = &self.0.consts.get(i as usize)?.1 else {
            return None;
        };
        values.iter().map(|&v| self.imm(V::Const(v))).collect()
    }
    fn annotated(&self, h: V) -> Option<(V, [u32; 2])> {
        let &[under, props] = self.call(h, "dx.op.annotateHandle", 216)? else {
            return None;
        };
        Some((under, self.aggregate(props)?.try_into().ok()?))
    }
    fn bound(&self, h: V, slot: u32, space: u32, class: u32, props: [u32; 2]) -> Option<()> {
        let (v, attr) = self.annotated(h)?;
        let &[bind, idx, nonuniform] = self.call(v, "dx.op.createHandleFromBinding", 217)? else {
            return None;
        };
        (attr == props
            && self.aggregate(bind)? == [slot, slot, space, class]
            && self.imm(idx)? == slot
            && self.imm(nonuniform)? == 0)
            .then_some(())
    }
    // Same byte computation as the original SSA, with exact root provenance.
    fn origin(&self, v: V) -> Option<Origin> {
        let &Op::Select(cond, limit, raw) = self.op(v)? else {
            return None;
        };
        if self.imm(limit)? != HEAP_VIEWS - 1
            || !matches!(*self.op(cond)?,
            Op::Cmp(pred::IUGT,x,z) if x==raw && z==limit)
        {
            return None;
        }
        // Accept just a single join whose incoming values all have independently
        // proved roots and offsets. Reject loops, nested joins and partial matches.
        if let Op::Phi(incoming) = self.op(raw)? {
            let first = self.shifted(incoming.first()?.0)?;
            for &(v, _) in &incoming[1..] {
                if self.shifted(v)? != first {
                    return None;
                }
            }
            return Some(first);
        }
        self.shifted(raw)
    }
    fn shifted(&self, raw: V) -> Option<Origin> {
        let &Op::Bin(Bin::LShr, offset, shift) = self.op(raw)? else {
            return None;
        };
        if self.imm(shift)? != 5 {
            return None;
        }
        let (word, bias) = match *self.op(offset)? {
            Op::Bin(Bin::Add, reg, b) => (reg, self.simm(b)?),
            _ => (offset, 0),
        };
        let &Op::Extract(load, lane) = self.op(word)? else {
            return None;
        };
        let &[cb, row] = self.call(load, "dx.op.cbufferLoadLegacy.i32", 59)? else {
            return None;
        };
        self.bound(cb, 0, USER_DATA_SPACE, 2, [13, self.1])?;
        let root = self.imm(row)?.checked_mul(4)?.checked_add(lane)?;
        (lane < 4 && root < self.1 / 4).then_some(Origin { root, bias })
    }
    fn predicate(&self, v: V) -> Option<Origin> {
        let &Op::Cmp(pred::NE, bits, zero) = self.op(v)? else {
            return None;
        };
        let &Op::Bin(Bin::And, word, sign) = self.op(bits)? else {
            return None;
        };
        if self.imm(zero)? != 0 || self.imm(sign)? != VIEW_INTEGER {
            return None;
        }
        let &Op::Cast(Cast::Bitcast, elem) = self.op(word)? else {
            return None;
        };
        let &Op::Extract(load, 0) = self.op(elem)? else {
            return None;
        };
        let &[table, byte, off, count, align] = self.call(load, "dx.op.rawBufferLoad.f32", 139)?
        else {
            return None;
        };
        self.bound(table, VIEW_STRIDES.into(), ROOT_CBV_SPACE, 0, [11, 0])?;
        if !self.undef(off) || self.imm(count)? != 1 || self.imm(align)? != 4 {
            return None;
        }
        let &Op::Bin(Bin::Mul, index, factor) = self.op(byte)? else {
            return None;
        };
        if self.imm(factor)? != 4 {
            return None;
        }
        self.origin(index)
    }
    fn arm(&self, plan: &Plan, b: usize, integer: bool) -> Option<Arm> {
        let mut calls = self.0.blocks[plan.to(b)].body.iter().copied().filter(|&i| {
            plan.live[i as usize] && matches!(self.0.insts[i as usize].op, Op::Call(..))
        });
        let item = V::Inst(calls.next()?);
        if calls.next().is_some() {
            return None;
        }
        let (reader, writer, component) = if integer {
            ("dx.op.bufferLoad.i32", "dx.op.bufferStore.i32", 1028)
        } else {
            ("dx.op.bufferLoad.f32", "dx.op.bufferStore.f32", 1033)
        };
        let (h, coordinate, store, mask) =
            if let Some(&[h, idx, unused]) = self.call(item, reader, 68) {
                if !self.undef(unused) {
                    return None;
                }
                (h, idx, false, None)
            } else {
                let &[h, idx, unused, _, _, _, _, mask] = self.call(item, writer, 69)? else {
                    return None;
                };
                if !self.undef(unused) {
                    return None;
                }
                (h, idx, true, Some(mask))
            };
        let (v, props) = self.annotated(h)?;
        if props != [if store { 4106 } else { 10 }, component] {
            return None;
        }
        let &[index, sampler, nonuniform] = self.call(v, "dx.op.createHandleFromHeap", 218)? else {
            return None;
        };
        if self.imm(sampler)? != 0 || self.imm(nonuniform)? != 0 {
            return None;
        }
        Some(Arm {
            binding: self.origin(index)?,
            store,
            coordinate,
            mask,
        })
    }
    fn branch(&self, plan: &Plan, b: usize) -> Option<Decision> {
        let Some(Term::CondBr(test, yes, no)) = self.0.blocks[b].term else {
            return None;
        };
        let binding = self.predicate(test)?;
        let a = self.arm(plan, yes, true)?;
        let other = self.arm(plan, no, false)?;
        (a == other && a.binding == binding).then_some(Decision {
            block: b,
            yes,
            no,
            op: a,
        })
    }
}

fn snapshot(name: &str) -> Option<Snapshot> {
    let source = fs::read_to_string(env::var_os(name)?).ok()?;
    Snapshot::parse(&source)
}

impl Module {
    pub(crate) fn study_views(&mut self, ud_bytes: u32) {
        let mode = env::var("STUDY_VIEW").unwrap_or_default();
        if mode.is_empty() || mode == "off" {
            return;
        }
        assert_eq!(VIEW_INTEGER, 1 << 31);
        assert_eq!(HEAP_VIEWS, 1 << 21);
        assert!(matches!(
            mode.as_str(),
            "inspect" | "read" | "write" | "both"
        ));
        let plan = self.plan();
        let inspect = Inspect(self, ud_bytes);
        let mut patterns = 0;
        let mut sites = Vec::new();
        for &b in &plan.layout {
            let Some(Term::CondBr(cond, ..)) = plan.terms[b] else {
                continue;
            };
            if let Some(expected) = inspect.predicate(cond) {
                patterns += 1;
                if let Some(site) = inspect.branch(&plan, b) {
                    if (mode == "read" && site.op.store) || (mode == "write" && !site.op.store) {
                        continue;
                    }
                    let kind = if site.op.store { "write" } else { "read" };
                    eprintln!(
                        "view hit {} {} {} {}",
                        plan.pos[b], kind, expected.root, expected.bias
                    );
                    sites.push(site);
                } else {
                    eprintln!(
                        "view miss {} {} {}",
                        plan.pos[b], expected.root, expected.bias
                    );
                }
            }
        }
        let origins = sites.iter().map(|s| s.op.binding).collect::<BTreeSet<_>>();
        eprintln!("view plan {patterns} {} {}", sites.len(), origins.len());
        if mode == "inspect" {
            return;
        }
        // The dispatch check is deliberately independent of the snapshot
        // used to build the variant. A miss makes no mutation at all.
        let key = snapshot("STUDY_VIEW_BUILD").and_then(|s| ViewKey::derive(&origins, &s));
        let Some(key) =
            key.filter(|key| snapshot("STUDY_VIEW_USE").is_some_and(|now| key.admits(&now)))
        else {
            eprintln!("view fallback");
            return;
        };
        for (o, bit) in &key.0 {
            eprintln!("view key {} {} {}", o.root, o.bias, u32::from(*bit));
        }
        for s in &sites {
            let next = if key.0[&s.op.binding] { s.yes } else { s.no };
            self.terminate(s.block, Term::Br(next));
        }
        eprintln!("view changed {}", sites.len());
    }
}
