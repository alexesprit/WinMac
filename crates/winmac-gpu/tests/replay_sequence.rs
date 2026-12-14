//! Offline two-present probe for the host D3D12 recorder.
//! Run explicitly on a D3D12 host with the synthetic workload in replay::testing.
#![cfg(windows)]

use winmac_gpu::replay::{play::{Options, Player}, record, testing};

#[test]
#[ignore = "requires a D3D12 device"]
fn two_consecutive_presents_replay_as_one_sequence() {
    let dir = tempfile::tempdir().unwrap();
    // SAFETY: this is the only test in its process, before starting the GPU host.
    unsafe {
        std::env::set_var("WINMAC_RECORD", dir.path());
        std::env::set_var("WINMAC_RECORD_AT", "w5");
        std::env::set_var("WINMAC_RECORD_FRAMES", "2");
    }
    testing::run(14, 4).expect("D3D12 device required");
    let capture = record::finished().expect("complete capture");
    let options = Options { loops: 2, ..Default::default() };
    let mut player = Player::load(&capture, &options).unwrap();
    let frame = player.frame();
    assert!(!frame.partial);
    assert_eq!(frame.presents.len(), 2);
    assert_eq!(frame.presents[0].submits, 3);
    assert_eq!(frame.presents[1].submits, 6);
    assert_ne!(
        std::fs::read(capture.join("frame-0.png")).unwrap(),
        std::fs::read(capture.join("frame-1.png")).unwrap(),
        "frames 9 and 10 use different indirect arguments"
    );
    let report = player.run(&options).unwrap();
    assert_eq!(report.submits.len(), 6);
    assert_eq!(report.picture, Some((f64::INFINITY, true)));
}
