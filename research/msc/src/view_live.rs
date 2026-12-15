// Research-only caller in the standalone Metal host. Validate a precomputed
// key against a stable snapshot from this command's actual buffer contents.
include!("view_key.rs");

fn matches(records: &[i32], root: &[u32], table: &[u32]) -> Option<bool> {
    let mut key = ViewKey(BTreeMap::new());
    let mut current = Snapshot { roots: BTreeMap::new(), words: BTreeMap::new() };
    for row in records.chunks_exact(3) {
        let o = Origin { root: row[0].try_into().ok()?, bias: row[1] };
        let bit = match row[2] { 0 => false, 1 => true, _ => return None };
        if key.0.insert(o, bit).is_some() { return None; }
        let &bytes = root.get(o.root as usize)?;
        let slot = bytes.checked_add_signed(o.bias)? >> 5;
        current.roots.insert(o.root, bytes);
        current.words.insert(slot, *table.get(slot as usize)?);
    }
    Some(key.admits(&current))
}

/// # Safety
/// The local host supplies aligned immutable slices for the duration of this call.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn study_view_admit(
    records: *const i32, n: usize, root: *const u32, m: usize,
    table: *const u32, k: usize,
) -> bool {
    if records.is_null() || root.is_null() || table.is_null()
        || n == 0 || n > 192 || n % 3 != 0 || m > 256 || k > (1 << 21) {
        return false;
    }
    let array = |ptr, len| unsafe { std::slice::from_raw_parts(ptr, len) };
    let keys = unsafe { std::slice::from_raw_parts(records, n) };
    matches(keys, array(root, m), array(table, k)).unwrap_or(false)
}
