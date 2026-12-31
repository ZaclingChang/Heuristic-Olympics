# Heuristic Olympics · The film

[Download the film from GitHub Releases](https://github.com/ZaclingChang/Heuristic-Olympics/releases) · [All 29 chapters](chapters.json) · [Technical checks](verification.json) · [Event index](../README.md#19-events)

**05:58.300 · 1920 × 1080 · 30 fps · H.264 / AAC**
Look for **v0.1.0 — Research Preview**. The release contains one complete film, with English on-screen text and no voice-over. Download `Heuristic-Olympics.mp4` and `SHA256SUMS` together. Run `sha256sum -c SHA256SUMS` in that directory to check the file.

[![Opening sequence with a slow-motion front flip](media/front-flip.gif)](../controllers/freestyle_skiing.py#L43-L64)

[![The skier opens the tuck at 4.64 seconds](media/release.jpg)](../controllers/freestyle_skiing.py#L43-L64)

| Time | Scene | Inspect |
| --- | --- | --- |
| 00:00 | A front flip from takeoff to landing | [Simulation replay](../replays/freestyle_skiing.olyr) |
| 00:16 | An early landing crash and a new prediction | [First failure](../evidence/freestyle_skiing/flip1.jsonl) |
| 00:39 | Comparing the prediction with observed rotation | [Calibration and release](experiments.md#skiing) |
| 01:08 | Four ways to move through water | [Stroke candidates](../evidence/swimming/progress.json) |
| 01:37 | The last eight millimeters | [Paired test](experiments.md#swimming) |
| 02:01 | Two falls on the running leg | [Selection rule](../evidence/triathlon/robust.py#L7-L17) |
| 02:12 | A program composed from three skills | [Stage selector](../controllers/triathlon.py#L154-L160) |
| 02:31 | A tour of the benchmark | [19 selected runs from 02:36](../README.md#19-events) |
| 05:30 | Could learning discover the algorithms themselves? | [Research scope](experiments.md#who-did-what) |

All movement comes from local MuJoCo simulations. The film uses rendered replay states and matched reruns for close-ups. Cameras, lighting and explanatory graphics affect the image only. In the opening, part of the rotation plays at 0.60×. In the 19-event sequence, movement plays at original speed with a short hold for each mark. The replay buffer can extend beyond the judge’s finish time. The two resets during triathlon are part of the benchmark.

The homepage cover uses the opening ski replay in slow motion. The [sprint comparison](sprint.md) was rendered separately from two development runs. The film shows the public sprint on seed 202. The full MP4 stays outside Git history.
