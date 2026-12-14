// Deliberately small backend for the synthetic 64 x 1 x 1 compute contract.
// Register dwords stay i32. Only the typed operations materialize float views.
use crate::gfx10::{Fields, Operand};
use crate::ir::{Exit, Reg, Value};
use crate::native::{ResourceType, RootType, StageIo};
use crate::resource::{Role, Source};
use crate::{NativeProgram, io, range, resource};
use std::collections::HashMap;
use std::fmt::Write;

type Result<T> = std::result::Result<T, String>;
macro_rules! require {
    ($pred:expr) => {
        if !($pred) {
            return Err(format!("unsupported: {}", stringify!($pred)));
        }
    };
}
fn reg(o: Operand) -> Result<Reg> {
    match o {
        Operand::Vector { reg, dwords: 1 } => Ok(Reg::V(reg)),
        Operand::Scalar { code, dwords: 1 } => Ok(Reg::S(code)),
        _ => Err(format!("register {o:?}")),
    }
}
pub(super) fn translate(n: &NativeProgram) -> Result<String> {
    let StageIo::Cs(cs) = &n.io else {
        return Err("stage".into());
    };
    require!(cs.threads == [64, 1, 1] && !n.wave64 && n.layout.len() == 1);
    let table = &n.layout[0];
    require!(
        table.root == RootType::Table && table.user_data == 4 && table.table_offset_dwords == 0
    );
    let (p, s) = range::build(&n.code, n.wave64, n.vgprs).map_err(|e| e.to_string())?;
    let st = s.map_err(|e| e.to_string())?;
    require!(p.blocks.len() == 1 && p.blocks[0].phis.is_empty() && p.blocks[0].exit == Exit::End);
    require!(st.guards.iter().flatten().all(Option::is_none));
    let res = resource::track(&p, &n.layout, n.stage, Some(&st)).map_err(|e| e.to_string())?;
    let io = io::raise(&p, n).map_err(|e| e.to_string())?;
    let mut vals: HashMap<Value, String> = HashMap::new();
    for (id, role) in io.inputs {
        let name = match role {
            io::Input::GroupId(0) => "%group",
            io::Input::ThreadIdInGroup(0) => "%lane",
            _ => return Err(format!("system value {role:?}")),
        };
        vals.insert(id, name.into());
    }
    let mut code = String::new();
    let mut global = None;
    let mut addressed = None;
    let (mut reads, mut writes) = (0, 0);
    for (index, i) in p.blocks[0].insts.iter().enumerate() {
        let op = i.name();
        let id = |o| i.read(reg(o)?).ok_or_else(|| format!("missing input {op}"));
        let get = |o| -> Result<String> {
            match o {
                Operand::Const(c @ 128..=192) => Ok((c - 128).to_string()),
                Operand::Const(240) => Ok("1056964608".into()),
                Operand::Const(242) => Ok("1065353216".into()),
                Operand::Literal(bits) => Ok(bits.to_string()),
                _ => vals
                    .get(&id(o)?)
                    .cloned()
                    .ok_or_else(|| format!("unmapped {o:?}")),
            }
        };
        let mut put = |name: &str, rhs: String| writeln!(code, "  {name} = {rhs}").unwrap();
        match &i.fields {
            Fields::Valu(f) => {
                require!(
                    f.neg == 0
                        && f.neg_hi == 0
                        && f.abs == 0
                        && !f.clamp
                        && f.omod == 0
                        && f.opsel == 0
                        && f.opsel_hi == 0
                        && f.carry.is_none()
                        && f.sdwa.is_none()
                        && f.dpp.is_none()
                );
                let dest = i
                    .write(reg(f.dst.ok_or("no destination")?)?)
                    .ok_or("missing definition")?;
                let d = format!("%v{}", dest.0);
                let args = f.src.iter().map(|&o| get(o)).collect::<Result<Vec<_>>>()?;
                let a = &args[0];
                match op {
                    "v_mov_b32" => {
                        vals.insert(dest, a.clone());
                        continue;
                    }
                    "v_lshl_add_u32" => {
                        require!(args == ["%group", "6", "%lane"]);
                        put(&format!("{d}g"), format!("shl i32 {a}, 6"));
                        put(&d, format!("add i32 {d}g, %lane"));
                        global = Some(dest);
                    }
                    "v_lshlrev_b32" => {
                        require!(a == "4" && Some(id(f.src[1])?) == global);
                        put(&d, format!("shl i32 {}, 4", args[1]));
                        addressed = Some(dest);
                    }
                    "v_add_nc_u32" | "v_and_b32" | "v_xor_b32" => {
                        let oper = match op {
                            "v_add_nc_u32" => "add",
                            "v_and_b32" => "and",
                            _ => "xor",
                        };
                        put(&d, format!("{oper} i32 {a}, {}", args[1]));
                    }
                    "v_cvt_f32_u32" => {
                        put(&format!("{d}f"), format!("uitofp i32 {a} to float"));
                        put(&d, format!("bitcast float {d}f to i32"));
                    }
                    "v_add_f32" | "v_mul_f32" | "v_fma_f32" => {
                        for (j, arg) in args.iter().enumerate() {
                            put(&format!("{d}s{j}"), format!("bitcast i32 {arg} to float"));
                        }
                        let expr = match op {
                            "v_add_f32" => format!("fadd float {d}s0, {d}s1"),
                            "v_mul_f32" => format!("fmul float {d}s0, {d}s1"),
                            _ => format!(
                                "call float @air.fma.f32(float {d}s0, float {d}s1, float {d}s2)"
                            ),
                        };
                        put(&format!("{d}f"), expr);
                        put(&d, format!("bitcast float {d}f to i32"));
                    }
                    "v_cvt_f32_f16" => {
                        put(&format!("{d}b"), format!("trunc i32 {a} to i16"));
                        put(&format!("{d}h"), format!("bitcast i16 {d}b to half"));
                        put(&format!("{d}f"), format!("fpext half {d}h to float"));
                        put(&d, format!("bitcast float {d}f to i32"));
                    }
                    "v_cvt_f16_f32" => {
                        // No mode-changing instruction is accepted in this backend.
                        for (name, expr) in [
                            ("f", format!("bitcast i32 {a} to float")),
                            ("h", format!("fptrunc float {d}f to half")),
                            ("b", format!("bitcast half {d}h to i16")),
                            ("w", format!("zext i16 {d}b to i32")),
                            ("m", format!("and i32 {a}, 2147483647")),
                            ("n", format!("icmp ugt i32 {d}m, 2139095040")),
                            ("s", format!("lshr i32 {a}, 16")),
                            ("t", format!("and i32 {d}s, 32768")),
                            ("p", format!("lshr i32 {a}, 13")),
                            ("q", format!("and i32 {d}p, 511")),
                            ("z", format!("or i32 {d}q, 32256")),
                            ("r", format!("or i32 {d}t, {d}z")),
                            ("", format!("select i1 {d}n, i32 {d}r, i32 {d}w")),
                        ] {
                            put(&format!("{d}{name}"), expr);
                        }
                    }
                    _ => return Err(op.into()),
                }
                vals.insert(dest, d);
            }
            Fields::Buffer {
                data: Some(Operand::Vector { reg: r, dwords: 4 }),
                addr,
                soffset: Operand::Const(128),
                offset: 0,
                offen: true,
                idxen: false,
                format: None,
                lds: false,
                tfe: false,
                cache,
                ..
            } => {
                require!(!cache.glc && !cache.slc && !cache.dlc && Some(id(*addr)?) == addressed);
                let desc = res
                    .descriptors
                    .iter()
                    .find(|d| d.site == (0, index) && d.role == Role::Resource)
                    .ok_or("untracked descriptor")?;
                let Source::Loaded { load, first: 0 } = desc.source else {
                    return Err("indirect descriptor".into());
                };
                let (_, address) = res
                    .scalar
                    .iter()
                    .find(|(site, _)| *site == load)
                    .ok_or("missing table")?;
                require!(
                    address.param == 0 && address.dynamic.is_none() && address.offset % 32 == 0
                );
                let slot = address.offset / 32;
                let read = match op {
                    "buffer_load_dwordx4" => {
                        reads += 1;
                        require!(reads == 1 && writes == 0);
                        true
                    }
                    "buffer_store_dwordx4" => {
                        writes += 1;
                        require!(reads == 1 && writes == 1);
                        false
                    }
                    _ => return Err(op.into()),
                };
                let kind = if read {
                    ResourceType::Srv
                } else {
                    ResourceType::Uav
                };
                require!(n.used.iter().any(|x| x.user_data == 4
                    && x.root == RootType::Table
                    && x.table_offset_dwords == slot * 8
                    && x.kind == kind
                    && x.stride == 0
                    && x.dwords == 4));
                let k = format!("%b{index}");
                let byte = get(*addr)?;
                put(&format!("{k}slot"), format!("add i32 %first, {slot}"));
                put(&format!("{k}ix"), format!("mul i32 {k}slot, 3"));
                put(
                    &format!("{k}desc"),
                    format!("getelementptr i64, i64 addrspace(2)* %heap, i32 {k}ix"),
                );
                put(
                    &format!("{k}base"),
                    format!("load i64, i64 addrspace(2)* {k}desc, align 8"),
                );
                put(
                    &format!("{k}data"),
                    format!("inttoptr i64 {k}base to i32 addrspace(1)*"),
                );
                put(&format!("{k}elem"), format!("lshr i32 {byte}, 2"));
                for j in 0..4 {
                    let element = Reg::V(r + j);
                    let ptr = format!("{k}p{j}");
                    writeln!(code, "  {ptr}ix = add i32 {k}elem, {j}").unwrap();
                    writeln!(
                        code,
                        "  {ptr} = getelementptr i32, i32 addrspace(1)* {k}data, i32 {ptr}ix"
                    )
                    .unwrap();
                    if read {
                        let v = i.write(element).ok_or("missing result")?;
                        writeln!(
                            code,
                            "  %v{} = load i32, i32 addrspace(1)* {ptr}, align 4",
                            v.0
                        )
                        .unwrap();
                        vals.insert(v, format!("%v{}", v.0));
                    } else {
                        let v = i.read(element).ok_or("missing data")?;
                        let val = vals.get(&v).ok_or("undefined data")?;
                        writeln!(code, "  store i32 {val}, i32 addrspace(1)* {ptr}, align 4")
                            .unwrap();
                    }
                }
            }
            Fields::Sop {
                dst: Some(Operand::Scalar { code: 5, dwords: 1 }),
                src,
                ..
            } if op == "s_mov_b32" => {
                require!(src.as_slice() == [Operand::Const(128)]);
            }
            Fields::Smem { cache, .. } if op == "s_load_dwordx4" => {
                require!(
                    !cache.glc
                        && !cache.slc
                        && !cache.dlc
                        && res.scalar.iter().any(|(site, ad)| *site == (0, index)
                            && ad.param == 0
                            && ad.dynamic.is_none())
                );
            }
            Fields::Sopp { .. } if op == "s_endpgm" => {}
            _ => return Err(op.into()),
        }
    }
    require!(reads == 1 && writes == 1 && res.descriptors.len() == 2);
    Ok(code)
}
