// Private study. A snapshot is trusted only for one admitted dispatch, including
// lifetime of its root constants, view table and bound descriptors.
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct Origin {
    pub root: u32, // index of a user-data DWORD
    pub bias: i32, // byte offset before the heap-index shift
}

#[derive(Clone, Debug)]
pub struct Snapshot {
    roots: BTreeMap<u32, u32>,
    words: BTreeMap<u32, u32>,
}

impl Snapshot {
    pub fn parse(text: &str) -> Option<Self> {
        let mut lines = text.lines();
        if lines.next()? != "stable-view-snapshot-v1" {
            return None;
        }
        let mut roots = BTreeMap::new();
        let mut words = BTreeMap::new();
        for line in lines {
            let mut fields = line.split_ascii_whitespace();
            let table = match fields.next()? {
                "root" => &mut roots,
                "word" => &mut words,
                _ => return None,
            };
            let k = fields.next()?.parse().ok()?;
            let v = fields.next()?.parse().ok()?;
            if fields.next().is_some() || table.insert(k, v).is_some() {
                return None;
            }
        }
        Some(Self { roots, words })
    }

    pub fn resolve(&self, origin: Origin) -> Option<(u32, bool)> {
        let base = *self.roots.get(&origin.root)?;
        // Decline wrapping additions and the saturated tail of the heap.
        let slot = base.checked_add_signed(origin.bias)? >> 5;
        if slot >= (1 << 21) - 1 {
            return None;
        }
        Some((slot, (self.words.get(&slot)? >> 31) != 0))
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ViewKey(pub BTreeMap<Origin, bool>);
impl ViewKey {
    pub fn derive(origins: &BTreeSet<Origin>, inputs: &Snapshot) -> Option<Self> {
        if origins.is_empty() {
            return None;
        }
        let mut entries = BTreeMap::new();
        for &origin in origins {
            entries.insert(origin, inputs.resolve(origin)?.1);
        }
        Some(Self(entries))
    }

    pub fn admits(&self, inputs: &Snapshot) -> bool {
        !self.0.is_empty()
            && self
                .0
                .iter()
                .all(|(&o, &v)| inputs.resolve(o).is_some_and(|(_, observed)| observed == v))
    }
}
