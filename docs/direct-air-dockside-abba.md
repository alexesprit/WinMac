# Stock Direct AIR dockside ABBA results

Stock Direct AIR (B) averaged **29.64 FPS** on the dockside route.
Stock MSC (A) averaged **29.61 FPS**. B changed mean FPS by
**+0.1%** and Metal GPU time per frame by **+0.1%**
(32.87 to 32.89 ms).

| Run | FPS | GPU ms/frame | Route time (s) | In-route shader cache misses |
|---|---:|---:|---:|---:|
| A1 | 30.37 | 32.09 | 80.93 | 2 |
| B1 | 29.10 | 33.50 | 81.11 | 0 |
| B2 | 30.17 | 32.28 | 80.80 | 0 |
| A2 | 28.85 | 33.65 | 83.40 | 2 |

The FPS differences for B1 vs. A1 and B2 vs. A2 were -4.2% and +4.6%.
The average difference was smaller than the variation between the two runs
of either backend.
All four drives finished with their paths within 2.58 m of a recorded road
trajectory. Metal reported zero GPU errors in every run.

| Run | Direct AIR pipelines selected | Pipelines with completed work | In-route direct dispatches | In-route indirect slots |
|---|---:|---:|---:|---:|
| A1 | 0 | 0 | 0 | 0 |
| B1 | 133 | 133 | 4,672 | 777,652 |
| B2 | 133 | 133 | 4,842 | 808,867 |
| A2 | 0 | 0 | 0 | 0 |

Indirect counts are slots reported by completed GPU work and can include
slots that did not execute. Pipeline selection and use counts cover the whole
session. The dispatch and slot counts use reporting windows ending within the drive.

The runs used the [dockside runner](../tools/macos/ai-drive/README.md) on the
Apple M5 Pro with macOS 26.6.2. Both variants used the stock compiler profile,
the same shader cache, hardware ray tracing, Series S settings, a 1920×1080
drawable, and balanced MetalFX temporal scaling from 1120×624. The game clock
target was 60 Hz and frame generation was off. B used the 133-entry stock
manifest. Both variants ran one warm-up, followed by A1, B1, B2, A2, with a
30-second cooldown between runs. FPS and GPU time use complete Metal reporting
intervals within the route. The reported means weight each run equally.

These four drives measure the stock backend switch on this route. Traffic
varied and the result is directional. The earlier
[optimized ADDA benchmark](direct-air-dockside-adda.md) changed the compiler
passes as well as the backend.

Local logs, route traces, and the machine-readable sequence are retained in
`/private/tmp/winmac-direct-air-abba.wlNCEY`.
