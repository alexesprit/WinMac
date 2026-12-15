// Synthetic GFX10 programs in a private test module. Use the upstream
// halves test resource layout and WinMac's real decoder and lowering.
fn mixed_addresses(threads: u32) -> Vec<u32> {
    use super::halves_local_tests::{k, vop2};
    let mut w = PROLOGUE.to_vec();
    w.extend([
        0x3420_0085, // v16 = 32 * thread ID for the output record
        0xF408_0B02,
        0xFA00_0020,
        S_WAITCNT_LGKM, // SRV
        0x3404_0082,    // v2 = 4 * local ID
        0xE030_1000,
        0x800B_0402,
        0xBF8C_3F70,            // v4 = dynamic byte address
        vop2(1, 0x25, k(1), 0), // v1 = local ID + 1
        vop2(5, 0x25, k(64), 1),
        vop2(12, 0x25, 196, 2), // v12 = v2 - 4, wraps for thread 0
        vop2(13, 0x1d, 255, 2),
        128, // toggle the SIMD half
        0xD834_0000,
        0x0000_0102, // word i = i + 1
    ]);
    if threads == 64 {
        w.extend([0xD834_0100, 0x0000_0502]);
    } // also initialize words 64..127
    w.extend([
        0xD834_0200,
        0x0000_0502, // all stores at and beyond the LDS end must be dropped
        S_WAITCNT_LGKM,
        0xBF8A_0000,
    ]);
    for (reg, (addr, offset)) in [
        (2, 0),
        (2, 256),
        (2, 260),
        (2, 512),
        (12, 0),
        (12, 4),
        (13, 0),
        (4, 0),
    ]
    .into_iter()
    .enumerate()
    {
        w.extend([0xD8D8_0000 | offset, ((reg as u32 + 17) << 24) | addr]);
    }
    w.push(S_WAITCNT_LGKM);
    for j in 0..8 {
        w.extend(store(17 + j, 4 * j as u32));
    }
    w.push(S_ENDPGM);
    w
}
#[test]
fn emit_lds_controls() {
    let out = std::path::PathBuf::from(std::env::var_os("LDS_DIR").unwrap());
    let mode = std::env::var("STUDY_LDS").unwrap();
    for t in [64, 128] {
        let w = mixed_addresses(t);
        let path = out.join(format!("mixed-{t}-{mode}"));
        std::fs::write(
            path.with_extension("gfx"),
            w.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<_>>(),
        )
        .unwrap();
        let dx = lock_shader(&w, t, 512).unwrap().dxil;
        std::fs::write(path.with_extension("dxil"), dx).unwrap();
    }
}
