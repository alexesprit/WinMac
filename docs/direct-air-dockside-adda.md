# Direct AIR dockside ADDA results

On the Apple M5 Pro running macOS 26.6.2, optimized Direct AIR (D) averaged
**34.13 FPS** over two runs. Stock MSC (A) averaged **31.93 FPS**.
D changed mean FPS by **+6.9%** and Metal GPU time per frame by
**-6.9%** (30.27 to 28.17 ms).

| Run | FPS | GPU ms/frame | Route time (s) | In-route shader cache misses |
|---|---:|---:|---:|---:|
| A1 | 31.88 | 30.33 | 76.79 | 10 |
| D1 | 33.95 | 28.03 | 72.61 | 32 |
| D2 | 34.30 | 28.31 | 72.56 | 1 |
| A2 | 31.97 | 30.20 | 78.93 | 2 |

The two order-balanced pair differences in FPS were +6.5% and +7.3%.
All four drives finished from the same starting position, with their sampled paths
within 1 m of a recorded road trajectory. Metal reported zero GPU errors.
D selected all 133 optimized pipelines on each run, and each pipeline had a
completed dispatch or indirect slot in each session. A selected zero.
During the measured routes, D1 reported 4,754 direct dispatches and 794,902
indirect slots. D2 reported 4,810 direct dispatches and 798,177 indirect slots.

The experiment used WinMac `df6937d` and the
[dockside ADDA runner](../tools/macos/ai-drive/README.md) from `1b34bf0`.
Both configurations used hardware ray tracing, Series S settings, a 1920×1080
drawable, and balanced MetalFX temporal scaling from 1120×624. The game clock
target was 60 Hz and frame generation was off. The four scored drives followed
one warm-up per variant and a 30-second cooldown between runs. FPS and GPU
time use complete five-second Metal reporting intervals inside each AI drive.
The reported means give equal weight to the two runs in each configuration.
The A warm-up finished before Wine removed six entries from the disposable
benchmark seed through staging symlinks. The entries were restored and checked
against their original hashes. All measured runs staged the seed with hard links
and verified those hashes again after exit.

A and D differ in both compiler passes and compute backend. The result measures
the combined configuration on this route. Vehicle traffic varied between runs,
and some shaders still compiled during scoring. These four drives support a
directional result for the dockside scene.

Local logs, route traces, and the machine-readable sequence are retained in
`/private/tmp/winmac-direct-air-adda.wAa4ik`.
