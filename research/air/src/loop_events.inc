        // Independent selection by the five live integer values at a single block.
        // This never changes the store address, entry type, or number of writes.
        let mut events = BTreeMap::new();
        let probe = env::var("TRACE_ROWS").unwrap();
        for entry in probe.split(';') {
            let values = entry.split(',').map(|v| v.parse::<u32>().unwrap()).collect::<Vec<_>>();
            assert_eq!(values.len(), 6);
            let tag = values[0];
            let ids = &values[1..];
            let sites = original.layout.iter().copied()
                .filter(|&b| ids.iter().all(|v| self.blocks[b].body.contains(v)))
                .collect::<Vec<_>>();
            assert_eq!(sites.len(), 1);
            let b = sites[0];
            assert!(ids.iter().all(|&i| original.live[i as usize]));
            let list = ids.iter().map(|&i| V::Inst(i)).collect::<Vec<_>>();
            assert!(events.insert(b, (tag, list)).is_none());
            eprintln!("observe-rows {tag} {b} {ids:?}");
        }
        assert!(!events.is_empty());
        if edit {
            for w in work {
                self.specialize_prefix(w);
            }
        }
