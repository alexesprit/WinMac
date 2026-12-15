#[test]
fn first_lane_metal() {
    let a = [0x7e28_0501, 0x7e04_0214]; // v_readfirstlane_b32 s20, v1 then v_mov_b32 v2, s20
    let b = [0x7e04_027e]; // v_mov_b32 v2, exec_lo
    for mask in [1, 3, 7, 15, 31] {
        for branch in [false, true] {
            for (kind, ops) in [("first", &a[..]), ("exec", &b[..])] {
                let label = format!("{kind} mask={mask} branch={branch}");
                let exec = (0..32)
                    .filter(|l| (l & mask) == mask)
                    .fold(0u32, |x, l| x | (1u32 << l));
                let val = if kind == "first" { lane_v1(mask) } else { exec };
                let expected = std::array::from_fn(|k| {
                    if exec >> k & 1 == 1 {
                        val
                    } else {
                        lane_v2_old(k as u32)
                    }
                });
                let shader = build_first(mask as u8, branch, ops);
                let title = format!("{}{}_{}", kind, mask, if branch { "br" } else { "guard" });
                check_cases(&title, &[(&label, shader, expected)]);
                PROGRAMS.with(|p| p.borrow_mut().clear());
            }
        }
    }
}
