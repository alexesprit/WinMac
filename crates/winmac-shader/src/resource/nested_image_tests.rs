use super::tests::WATERFALL_INDEXED_WAVE32;
use super::*;
use crate::{ir, structure};

// These are compile-only perturbations of a synthetic test fixture. They
// must remain unoptimized when the conditions of the proof are violated.
#[test]
fn nested_images_require_a_closed_sample_and_exact_exec_retry() {
    let base = WATERFALL_INDEXED_WAVE32;
    let mut words = base[..4].to_vec();
    words.extend([
        base[6],
        0xfa00_0400,
        base[8],
        base[9],
        base[10],
        0x7e24_0202,
        0x3424_2487,
        0x3820_2112,
    ]); // one output per lane
    words.extend([0x360e_0087, base[12]]); // eight image indices
    words.extend([0x2c22_0083, 0x3622_2280, 0x3422_2284]);
    words.extend([0xbe97_037e, 0xbe99_037e]);
    let outer = words.len();
    words.extend([0x7e38_0511, 0x7da4_221c, 0xbe9a_037e, 0xbe95_037e]);
    let inner = words.len();
    words.extend([
        base[16],
        base[17],
        base[4],
        0x3800_0000,
        base[18],
        base[19],
        base[21],
        base[22],
        base[24],
    ]);
    let back =
        |target: usize, at: usize| 0xbf89_0000 | u32::from((target as i32 - at as i32 - 1) as u16);
    words.push(back(inner, words.len()));
    words.extend([0xbefe_031a, 0xbe99_4719]);
    words.push(back(outer, words.len()));
    words.extend_from_slice(&base[26..]);
    let w = words.as_slice();
    let table = |slot| RootParam {
        root: RootType::Table,
        table_offset_dwords: 0,
        sgprs: 1,
        base_register: 0,
        user_data: slot,
        slot,
    };
    let check = |what: &str, x: &[u32], accept: bool| {
        let code: Vec<u8> = x.iter().flat_map(|v| v.to_le_bytes()).collect();
        let p = ir::build(&code, false, 32).unwrap();
        let st = structure::structure(&p).unwrap();
        let r = track_with_waterfalls(
            &p,
            &[table(0), table(1)],
            HwStage::Cs,
            Some(&st),
            WaterfallOptions {
                nested_images: true,
                ..Default::default()
            },
        )
        .unwrap();
        assert_eq!(r.waterfall.loads.len(), accept as usize, "{what}");
        assert_eq!(r.waterfall.guarded_images.len(), accept as usize, "{what}");
    };
    check("canonical", w, true);
    let mut x = w.to_vec();
    x[inner + 2..inner + 6].rotate_left(2);
    check("reordered", &x, true);
    for (name, pos, word) in [
        ("wrong_key", inner + 1, 0x7da4_0014), // compare with v0 instead of v7
        ("wrong_init", inner - 1, 0xbe95_0317), // s21 comes from pre-sampler s23
        ("wrong_retry", inner + 8, 0xbe95_4719), // retry uses parent todo s25
        ("feedback", inner + 7, 0x0043_0702),  // sample result overwrites v7
        ("coordinate", inner + 7, 0x0043_0c0c), // sample address aliases destination
    ] {
        let mut x = w.to_vec();
        x[pos] = word;
        check(name, &x, false);
    }
    for (name, word) in [("image_escape", 0x7e12_020c), ("index_escape", 0x7e12_0214)] {
        let mut x = w.to_vec();
        x.insert(inner + 13, word);
        check(name, &x, false);
    }
    let mut x = w.to_vec();
    x.insert(inner + 8, 0x7e12_0280); // an unmodeled VGPR write in the loop
    x[inner + 10] -= 1;
    x[inner + 13] -= 1;
    check("extra_write", &x, false);
    assert_eq!(outer + 4, inner);
}
