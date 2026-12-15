// Offline probe over the exact expressions emitted by the private compiler.
// Perturbed values are key tests only. Never create resources from them.
include!("view_key.rs");
use std::path::PathBuf;
use std::{env, fs};

fn main() {
    let mut args = env::args().skip(1);
    let base = PathBuf::from(args.next().unwrap());
    println!("hash,origins,slots,all_bits,missing_words,missing_roots,mixed_keys");
    for id in args {
        let text = fs::read_to_string(base.join(format!("{id}-actual.snapshot"))).unwrap();
        let actual = Snapshot::parse(&text).unwrap();
        let log = fs::read_to_string(base.join(format!("{id}-off-key-both.log"))).unwrap();
        let mut entries = BTreeMap::new();
        for l in log.lines() {
            let Some(row) = l.strip_prefix("view key ") else {
                continue;
            };
            let parts = row.split_ascii_whitespace().collect::<Vec<_>>();
            assert_eq!(parts.len(), 3);
            let origin = Origin {
                root: parts[0].parse().unwrap(),
                bias: parts[1].parse().unwrap(),
            };
            let value = match parts[2] {
                "0" => false,
                "1" => true,
                _ => panic!("key"),
            };
            assert!(entries.insert(origin, value).is_none());
        }
        let origins = entries.keys().copied().collect::<BTreeSet<_>>();
        let baseline = ViewKey(entries);
        assert_eq!(ViewKey::derive(&origins, &actual), Some(baseline.clone()));
        assert!(baseline.admits(&actual));
        let slots = origins
            .iter()
            .map(|&o| actual.resolve(o).unwrap().0)
            .collect::<BTreeSet<_>>();
        let roots = origins.iter().map(|o| o.root).collect::<BTreeSet<_>>();
        let mut toggles = 0;
        for &slot in &slots {
            for bit in 0..32 {
                let mut mutated = actual.clone();
                *mutated.words.get_mut(&slot).unwrap() ^= 1u32 << bit;
                let new = ViewKey::derive(&origins, &mutated).unwrap();
                assert_eq!(baseline.admits(&mutated), bit != 31);
                assert_eq!(new.admits(&actual), bit != 31);
                assert_eq!(new == baseline, bit != 31);
                toggles += 1;
            }
            let mut missing = actual.clone();
            missing.words.remove(&slot);
            assert!(!baseline.admits(&missing));
            assert!(ViewKey::derive(&origins, &missing).is_none());
        }
        for &root in &roots {
            let mut missing = actual.clone();
            missing.roots.remove(&root);
            assert!(!baseline.admits(&missing));
            assert!(ViewKey::derive(&origins, &missing).is_none());
        }
        assert!(slots.len() <= 16);
        let cases = 1u32 << slots.len();
        for mask in 0..cases {
            let mut alternate = actual.clone();
            for (i, &s) in slots.iter().enumerate() {
                if mask & (1 << i) != 0 {
                    *alternate.words.get_mut(&s).unwrap() ^= 1 << 31
                }
            }
            let new = ViewKey::derive(&origins, &alternate).unwrap();
            assert!(new.admits(&alternate));
            assert_eq!(new.admits(&actual), mask == 0);
            assert_eq!(baseline.admits(&alternate), mask == 0);
        }
        println!(
            "{id},{},{},{},{},{},{}",
            origins.len(),
            slots.len(),
            toggles,
            slots.len(),
            roots.len(),
            cases
        );
    }
}
