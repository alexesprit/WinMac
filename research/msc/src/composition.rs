// Inside f16_host_tests::gpu. Generate the exact same inputs in the separate
// signed and tagged compiler trees. Bitwise checks use the stock translation.
#[test]
fn compose_probes() {
    let Some(out) = std::env::var_os("COMPOSE_OUT") else {
        return;
    };
    let out = std::path::PathBuf::from(out);
    let variant = std::env::var("COMPOSE_VARIANT").unwrap();
    let mut programs = vec![];
    for (name, steps, mixed) in [
        ("serial", 12, false),
        ("mac", 12, true),
        ("short", 2, true),
        ("long", 31, true),
    ] {
        let mut stream = vec![];
        for i in 1u8..=4 {
            let dst = i + 4;
            let mut prev = i;
            for k in 0..steps {
                let b = (i + k) % 4 + 1;
                let c = b % 4 + 1;
                let op = if mixed {
                    [0x10, 0xe, 0xf, 0xe][k as usize % 4]
                } else {
                    0xe
                };
                stream.extend(vop3p(
                    op,
                    dst,
                    [v(prev), v(b), if op == 0xe { v(c) } else { 128 }],
                ));
                prev = dst;
            }
        }
        programs.push((name, stream));
    }
    // Pack 4 input f32 words after RNE. For one fixture store both packed
    // words directly too. For the other, consume each through a packed op.
    for (name, escape) in [("pack", false), ("escape", true)] {
        let mut stream: Vec<_> = (1..=4).map(|i| vop1(10, i + 10, v(i))).collect();
        for k in 0..=1 {
            stream.push(vop2(0x1a, 12 + k * 2, 144, 12 + k * 2));
            stream.push(vop2(0x1c, 5 + k, v(11 + k * 2), 12 + k * 2));
        }
        stream.extend(vop3p(0xe, 7, [v(5), v(6), v(1)]));
        stream.extend(vop3p(0xf, 8, [v(6), v(5), 128]));
        if !escape {
            stream.extend(vop3p(0xe, 5, [v(7), v(6), v(5)]));
            stream.extend(vop3p(0x10, 6, [v(8), v(6), 128]));
        }
        programs.push((name, stream));
    }
    for (name, mask) in [("feedback", false), ("expose", true)] {
        let mut stream = vec![];
        for i in 1..=4 {
            let dst = i + 4;
            stream.push(vop1(10, dst, v(i)));
            if mask && i % 2 == 1 {
                stream.push(vop2(0x1b, dst, 129, dst)); // payload bit zero
            } else {
                stream.push(vop1(11, dst, v(dst)));
                stream.extend(vop3(
                    0x14b,
                    dst,
                    [v(dst), v(i % 4 + 1), v((i + 1) % 4 + 1)],
                    false,
                ));
                stream.push(vop1(10, dst, v(dst)));
            }
        }
        programs.push((name, stream));
    }
    for (name, body) in programs {
        let path = out.join(format!("probe_{name}"));
        CAPTURE.with(|slot| *slot.borrow_mut() = Some(path.clone()));
        let base = probe(&body, Mac::default()).dxil;
        let candidate = probe(
            &body,
            Mac {
                native_f16_rne: true,
                ..Mac::default()
            },
        )
        .dxil;
        let file = path.with_extension("dxil");
        if variant == "signed" {
            std::fs::write(file, &base).unwrap()
        } else {
            assert_eq!(std::fs::read(file).unwrap(), base)
        }
        std::fs::write(path.with_extension(format!("{variant}.dxil")), &candidate).unwrap();
        println!("probe_{name} {variant} {} {}", base.len(), candidate.len());
    }
}
