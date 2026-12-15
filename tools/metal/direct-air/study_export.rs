// Private adapter to WinMac's symbolic module. Uses the existing live layout
// and folded edge plan. No DXIL writer, bitstream parser or Metal converter.
use super::*;
use std::io::{BufWriter, Write};

fn val(v: V) -> String {
    match v {
        V::Global(i) => format!("g{i}"),
        V::Const(i) => format!("c{i}"),
        V::Inst(i) => format!("v{i}"),
        _ => panic!("indirect function"),
    }
}
fn args(a: &[V]) -> String {
    a.iter().copied().map(val).collect::<Vec<_>>().join(" ")
}
impl Module {
    fn study_ty(&self, ty: Ty) -> String {
        match &self.types[ty.0 as usize] {
            TypeDef::Void => "void".into(),
            TypeDef::Int(w) => format!("i{w}"),
            TypeDef::Half => "half".into(),
            TypeDef::Float => "float".into(),
            TypeDef::Ptr(t, s) => format!("p{s}_{}", self.study_ty(*t)),
            TypeDef::Array(n, t) => format!("a{n}_{}", self.study_ty(*t)),
            TypeDef::Struct(Some(s), _) => s.clone(),
            TypeDef::Struct(None, fields) => format!(
                "{{{}}}",
                fields.iter().map(|t| self.study_ty(*t)).collect::<Vec<_>>().join(",")
            ),
            _ => panic!("unsupported type {:?}", self.types[ty.0 as usize]),
        }
    }
    pub(crate) fn study_export(&self, size: [u32; 3], words: u32, ud: u32) -> Vec<u8> {
        let plan = self.plan();
        let mut out = BufWriter::new(Vec::new());
        let [x, y, z] = size;
        writeln!(out, "compute {x} {y} {z} {words} {ud}").unwrap();
        for (i, g) in self.globals.iter().enumerate() {
            if let Some(c)=g.init {
                assert_eq!(g.space,0);
                writeln!(out,"g{i} {} constant {} c{c}",self.study_ty(g.ptr),self.study_ty(g.ty)).unwrap();
                continue;
            }
            assert_eq!(g.space,3);
            writeln!(
                out,
                "g{i} {} global {}",
                self.study_ty(g.ptr),
                self.study_ty(g.ty)
            )
            .unwrap();
        }
        for (i, (ty, value)) in self.consts.iter().enumerate() {
            let text = match value {
                Const::Int(n) => format!("int {n}"),
                Const::Float(b) => format!("float {b}"),
                Const::Undef => "undef".into(),
                Const::Aggregate(v) => format!(
                    "record {}",
                    v.iter()
                        .map(|i| format!("c{i}"))
                        .collect::<Vec<_>>()
                        .join(" ")
                ),
            };
            writeln!(out, "c{i} {} {text}", self.study_ty(*ty)).unwrap();
        }
        for &x in &plan.layout {
            writeln!(out, "block b{}", plan.pos[x]).unwrap();
            let b = &self.blocks[x];
            for &i in b.phis.iter().chain(&b.body) {
                if !plan.live[i as usize] {
                    continue;
                }
                let inst = &self.insts[i as usize];
                let text = match &inst.op {
                    Op::Bin(op, a, b) => format!("bin {op:?} {} {}", val(*a), val(*b)),
                    Op::Cast(c, a) => format!("cast {c:?} {}", val(*a)),
                    Op::Cmp(c, a, b) => format!("cmp {c} {} {}", val(*a), val(*b)),
                    Op::Select(c, a, b) => format!("select {} {} {}", val(*c), val(*a), val(*b)),
                    Op::Extract(v, n) => format!("extract {} {n}", val(*v)),
                    Op::Call(f, a) => format!("call {} {}", self.funcs[*f as usize].name, args(a)),
                    Op::Gep(t, p, idx) => {
                        format!("gep {} {} {}", self.study_ty(*t), val(*p), args(idx))
                    }
                    Op::Load(p) => format!("load {}", val(*p)),
                    Op::Store(p, v) => format!("store {} {}", val(*p), val(*v)),
                    Op::Phi(incoming) => {
                        let mut s = String::from("phi");
                        for &(v, pb) in incoming {
                            if plan.edge_fast(pb, x) {
                                s.push_str(&format!(" {} b{}", val(v), plan.src_pos[pb]));
                            }
                        }
                        s
                    }
                    Op::AtomicRmw(op, p, v) => format!("atomic {op:?} {} {}", val(*p), val(*v)),
                    Op::CmpXchg(p, c, n) => format!("cmpxchg {} {} {}", val(*p), val(*c), val(*n)),
                };
                writeln!(out, "v{i} {} {text}", self.study_ty(inst.ty)).unwrap();
            }
            match plan.terms[x].unwrap() {
                Term::Br(t) => writeln!(out, "br b{}", plan.target_pos[t]),
                Term::CondBr(c, t, f) => writeln!(
                    out,
                    "cond {} b{} b{}",
                    val(c),
                    plan.target_pos[t],
                    plan.target_pos[f]
                ),
                Term::Ret => writeln!(out, "ret"),
            }
            .unwrap();
        }
        out.flush().unwrap();
        eprintln!(
            "ssa {} blocks {} live",
            plan.layout.len(),
            plan.live.iter().filter(|v| **v).count()
        );
        out.into_inner().unwrap()
    }
}
