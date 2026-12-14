// Included inside the gpu test module of the local nearest-even research build.
thread_local! {
    static CAPTURE: std::cell::RefCell<Option<std::path::PathBuf>> = const { std::cell::RefCell::new(None) };
}
fn capture_program(native: &NativeProgram) {
    CAPTURE.with(|slot| {
        if let Some(stem) = slot.borrow_mut().take() {
            std::fs::write(stem.with_extension("gfx"), &native.code).unwrap();
            let result = air_backend::translate(native);
            match result {
                Ok(text) => {
                    std::fs::write(stem.with_extension("direct.ll"), text).unwrap();
                    std::fs::write(stem.with_extension("status"), "accepted").unwrap();
                }
                Err(msg) => std::fs::write(stem.with_extension("status"), msg).unwrap(),
            }
        }
    })
}
#[test]
fn produce_offline_probes() {
    let dir = std::path::PathBuf::from(std::env::var_os("FULL_PROBES").unwrap());
    let mut programs = cases().to_vec();
    let cvt: Vec<_> = (1..=4).map(|i| vop1(6, i + 4, v(i))).collect();
    programs.push(("uint", cvt.clone()));
    programs.push(("widen", (1..=4).map(|i| vop1(11, i + 4, v(i))).collect()));
    let mut round = Vec::new();
    let mut mixed = Vec::new();
    let mut split = Vec::new();
    for i in 1..=4 {
        let narrow = vop1(10, i + 4, v(i));
        let widen = vop1(11, i + 4, v(i + 4));
        round.extend([narrow, widen]);
        split.push(narrow);
        if i % 2 == 0 {
            split.push(widen);
        }
        if i % 2 != 0 {
            mixed.push(narrow);
            mixed.push(vop1(11, i + 5, v(i + 4)));
        }
    }
    programs.extend([("round", round), ("mixed", mixed), ("split", split)]);
    let mut chain = Vec::new();
    for _ in 0..8 {
        chain.extend_from_slice(&cvt);
        for i in 1..=4 {
            chain.push(vop2(0x25, i, v(i + 4), i));
        }
    }
    chain.extend_from_slice(&cvt);
    programs.push(("chain", chain));
    let mut logic = Vec::new();
    let mut float = cvt;
    for i in 1..=4 {
        let j = i % 4 + 1;
        logic.push(vop2(0x1b, i + 4, v(i), j));
        logic.push(vop2(0x1d, i + 4, v(i + 4), j));
        float.push(vop2(8, i + 4, 240, i + 4)); // x * 0.5
        float.push(vop2(3, i + 4, 242, i + 4)); // x + 1.0
    }
    let mut fma: Vec<_> = (1..=4).map(|i| vop1(6, i + 4, v(i))).collect();
    for i in 1..=4 {
        fma.extend(vop3(0x14b, i + 4, [v(i + 4), 240, 242], false));
    }
    programs.push(("fma", fma));
    programs.push(("logic", logic));
    programs.push(("float", float));
    for (name, body) in programs {
        let stem = dir.join(name);
        CAPTURE.with(|slot| *slot.borrow_mut() = Some(stem.clone()));
        let base = probe(&body, Mac::default()).dxil;
        let selected = probe(
            &body,
            Mac {
                native_f16_rne: true,
                ..Mac::default()
            },
        )
        .dxil;
        std::fs::write(stem.with_extension("dxil"), &base).unwrap();
        if base != selected {
            std::fs::write(stem.with_extension("signed.dxil"), &selected).unwrap();
        }
        println!(
            "{} {} {} changed={}",
            name,
            base.len(),
            selected.len(),
            base != selected
        );
    }
}
