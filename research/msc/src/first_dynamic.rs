#[test]
fn first_dynamic() {
    let output = std::path::PathBuf::from(std::env::var_os("FIRST_OUT").unwrap());
    let corrected = std::env::var_os("STUDY_FIRST").is_some();
    let cmp = |value: u32, guard: bool| {
        0x7c00_0000 | ((if guard { 0xd2 } else { 0xc2 }) << 17) | (11 << 9) | (128 + value)
    };
    for (label, branch, expose, nested) in [
        ("guard", false, false, false),
        ("branch", true, false, false),
        ("guardExec", false, true, false),
        ("branchExec", true, true, false),
        ("nested", true, false, true),
    ] {
        // First word of each input x4 contains a predicate, second carries
        // the lane value. First word of x4 output is zero in inactive lanes.
        let mut instructions = vec![vop2(0x1b, 11, 129, 1)];
        if branch {
            instructions.push(cmp(1, false));
            instructions.push(0xbe92_3c6a); // s_and_saveexec_b32 s18,vcc_lo
            instructions.push(0xbf88_0000 | (2 + u32::from(expose) + if nested { 4 } else { 0 }));
        } else {
            instructions.push(s_mov_b32(18, 126));
            instructions.push(cmp(1, true));
        }
        if nested {
            instructions.push(vop2(0x1b, 11, 130, 1));
            instructions.push(s_mov_b32(19, 126));
            instructions.push(cmp(2, true));
        }
        instructions.push(0x7e28_0502); // v_readfirstlane_b32 s20,v2
        instructions.push(vop1(1, 5, 20));
        if expose {
            instructions.push(vop1(1, 6, 126))
        }
        if nested {
            instructions.push(s_mov_b32(126, 19))
        }
        instructions.push(s_mov_b32(126, 18));
        instructions.push(vop1(1, 7, v(3)));
        instructions.push(vop1(1, 8, v(4)));
        let stem = output.join(format!(
            "live_{label}_{}",
            if corrected { "fixed" } else { "base" }
        ));
        LIVE_CAPTURE.with(|s| *s.borrow_mut() = Some(stem.clone()));
        let dx = probe(
            &instructions,
            Mac {
                whole_wave: true,
                exchange: true,
                exec_half_ballot: true,
                ..Mac::default()
            },
        )
        .dxil;
        std::fs::write(stem.with_extension("dxil"), dx).unwrap();
    }
}
thread_local! {
    static LIVE_CAPTURE:std::cell::RefCell<Option<std::path::PathBuf>>=const{std::cell::RefCell::new(None)};
}
