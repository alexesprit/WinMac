// Select whole origin expressions, never individual branch numbers. The
// current snapshot still must satisfy every origin actually specialized.
if let Ok(text) = env::var("STUDY_VIEW_ORIGINS") {
    let eligible = sites.iter().map(|s| s.op.binding).collect::<BTreeSet<_>>();
    let mut requested = BTreeSet::new();
    for input in text.split(',') {
        let value = input.split_once('/').and_then(|(a, b)| {
            Some(Origin { root: a.parse().ok()?, bias: b.parse().ok()? })
        });
        if !value.is_some_and(|v| eligible.contains(&v) && requested.insert(v)) {
            eprintln!("view selection refused");
            return;
        }
    }
    sites.retain(|s| requested.contains(&s.op.binding));
    eprintln!("view subset {} {}", requested.len(), sites.len());
}
