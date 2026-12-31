<div align="center">

# Heuristic Olympics

**Can machines discover specialized algorithms through experience?**

[Film](docs/film.md) · [Quick start](#quick-start) · [Three experiments](docs/experiments.md) · [19 events](#19-events) · [中文](docs/zh.md)

<a href="docs/film.md"><img src="docs/media/front-flip.gif" width="800" alt="A simulated Unitree G1 takes off, completes one front flip and lands on skis"></a>

<sub>Freestyle big air · Unitree G1 in MuJoCo · slow motion during the flip · <a href="controllers/freestyle_skiing.py#L43-L64">read the landing prediction</a></sub>

</div>

A skier has a fraction of a second to decide when to open a tuck. Open too soon and the rotation may fall short. Wait too long and a hand can hit the snow. What should the program measure?

The [controller above](controllers/freestyle_skiing.py#L43-L64) estimates time to contact with the slope, then predicts how far the body will turn as the legs open.

```python
predicted = self.angle + omega * (0.45 * rem + 0.03)
if predicted >= 7.12 or rem < 0.13:
    self.release = t
```

How did those numbers get there? In [44 calibration trials](evidence/freestyle_skiing/timing.jsonl) with both readings, the earlier rule underestimated rotation 38 times. That observation led to a new set of trials. [Follow the revisions →](docs/experiments.md#skiing)

## Heuristic learning

We use **heuristic learning** to describe a process in which experience changes the program itself. A coding agent can propose a representation or revise a rule. Search scripts try parameter values. The simulator exposes failures, and the judge measures the next attempt. Once frozen, each Python controller runs without a language model.

Three experiments show different kinds of change.

| Question | What changed | Evidence |
| --- | --- | --- |
| [When should the skier open up?](docs/experiments.md#skiing) | A prediction of landing angle, followed by calibration and posture changes | [47 valid runs in 48 development trials](evidence/freestyle_skiing/verification.jsonl) |
| [Why did the swimmer stop 8 mm short?](docs/experiments.md#swimming) | Two lines curl eight finger joints near the wall | [4/6](evidence/swimming/reach.jsonl) to [6/6](evidence/swimming/touch.jsonl) finishes on paired starts |
| [Can three skills share one controller?](docs/experiments.md#triathlon) | A stage selector, an adapted running start and a revised search objective | [Three source programs](evidence/triathlon/assemble.py) and [one race](controllers/triathlon.py#L154-L160) |

## Quick start

Use Git, uv and Python 3.12 on Linux. The first install fetches [OlympicBench at the experimental revision](https://github.com/AgentExams/OlympicBench/tree/1f10033e32ef99e62a90f5f45a544833839161df). The checks run headlessly on CPU.

```sh
git clone https://github.com/ZaclingChang/Heuristic-Olympics.git
cd Heuristic-Olympics
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
python reproduce.py freestyle_skiing
```

Expect **98.82 pts** on seed 0. Then try the smallest program change in the film.

```sh
diff -u evidence/swimming/reach.py evidence/swimming/fist.py || test $? -eq 1
python reproduce.py touch
```

On seed 61807 the open hand times out after 45 seconds. The revised program finishes in 18.184 seconds. [Inspect the paired traces](docs/experiments.md#swimming) to see where the commands first diverge.

## 19 events

Each row links to one frozen program, its selected local replay and **all five public attempts**. The mark is the best valid result in that batch. The valid count includes attempts below a medal threshold. These batches span several rounds, with different development histories. [Manifest and checksums](events.json) · [How to replay and reproduce](docs/reproduce.md)

| Event and controller | Film | Seed | Mark | Valid | Files |
| --- | ---: | ---: | ---: | ---: | --- |
| [25 m sprint](controllers/sprint_100m.py) | 02:36 | 202 | 9.8907 s | 5/5 | [Replay](replays/sprint_100m.olyr) · [Results](evidence/results/sprint_100m.json) |
| [22 m hurdles](controllers/hurdles_110m.py) | 02:48 | 101 | 17.6093 s | 2/5 | [Replay](replays/hurdles_110m.olyr) · [Results](evidence/results/hurdles_110m.json) |
| [20 m race walk](controllers/race_walk.py) | 03:03 | 202 | 12.1131 s | 5/5 | [Replay](replays/race_walk.olyr) · [Results](evidence/results/race_walk.json) |
| [Standing long jump](controllers/long_jump.py) | 03:17 | 101 | 2.4153 m | 5/5 | [Replay](replays/long_jump.olyr) · [Results](evidence/results/long_jump.json) |
| [High jump](controllers/high_jump.py) | 03:21 | 404 | 0.9874 m | 5/5 | [Replay](replays/high_jump.olyr) · [Results](evidence/results/high_jump.json) |
| [Pole vault](controllers/pole_vault.py) | 03:25 | 0 | 1.0121 m | 4/5 | [Replay](replays/pole_vault.olyr) · [Results](evidence/results/pole_vault.json) |
| [Shot put](controllers/shot_put.py) | 03:29 | 303 | 6.0898 m | 5/5 | [Replay](replays/shot_put.olyr) · [Results](evidence/results/shot_put.json) |
| [Discus](controllers/discus_throw.py) | 03:33 | 303 | 15.4701 m | 5/5 | [Replay](replays/discus_throw.olyr) · [Results](evidence/results/discus_throw.json) |
| [Hammer throw](controllers/hammer_throw.py) | 03:38 | 101 | 13.0098 m | 5/5 | [Replay](replays/hammer_throw.olyr) · [Results](evidence/results/hammer_throw.json) |
| [Javelin](controllers/javelin_throw.py) | 03:43 | 101 | 7.1558 m | 5/5 | [Replay](replays/javelin_throw.olyr) · [Results](evidence/results/javelin_throw.json) |
| [25 m freestyle](controllers/swimming.py) | 03:47 | 303 | 16.446 s | 5/5 | [Replay](replays/swimming.olyr) · [Results](evidence/results/swimming.json) |
| [60 m cycling](controllers/cycling.py) | 04:06 | 404 | 6.324 s | 5/5 | [Replay](replays/cycling.olyr) · [Results](evidence/results/cycling.json) |
| [Triathlon](controllers/triathlon.py) | 04:14 | 303 | 18.3744 s | 5/5 | [Replay](replays/triathlon.olyr) · [Results](evidence/results/triathlon.json) |
| [Alpine skiing](controllers/alpine_skiing.py) | 04:34 | 303 | 7.9731 s | 5/5 | [Replay](replays/alpine_skiing.olyr) · [Results](evidence/results/alpine_skiing.json) |
| [Ski jumping](controllers/ski_jumping.py) | 04:44 | 303 | 27.0917 m | 4/5 | [Replay](replays/ski_jumping.olyr) · [Results](evidence/results/ski_jumping.json) |
| [Freestyle big air](controllers/freestyle_skiing.py) | 04:51 | 0 | 98.82 pts | 5/5 | [Replay](replays/freestyle_skiing.olyr) · [Results](evidence/results/freestyle_skiing.json) |
| [Curling](controllers/curling.py) | 04:59 | 202 | 99.7131 pts | 5/5 | [Replay](replays/curling.olyr) · [Results](evidence/results/curling.json) |
| [Golf drive](controllers/golf_drive.py) | 05:18 | 0 | 46.4581 m | 5/5 | [Replay](replays/golf_drive.olyr) · [Results](evidence/results/golf_drive.json) |
| [10 m air pistol](controllers/shooting_pistol.py) | 05:23 | 0 | 54.5 pts | 5/5 | [Replay](replays/shooting_pistol.olyr) · [Results](evidence/results/shooting_pistol.json) |

The 22 m hurdles result includes **4.5 seconds of penalties** for knocking down three hurdles. Three of five attempts failed. Event IDs such as `sprint_100m` follow upstream naming. The distances above describe the actual simulated courses.

## What the experiments establish

The controllers, failed attempts and revisions can be inspected and rerun. Some programs reuse earlier work. The swimming comparison changes two lines under matched initial conditions. The skiing and triathlon histories involve several changes across different batches. These records cannot establish that all 19 solutions emerged independently or that one learning method outperforms another. All results are local simulation measurements.

**Could generality lie in the ability to discover specialized algorithms?**

## Sources and reuse

Built on [OlympicBench](https://github.com/AgentExams/OlympicBench). Inspired by Jiayi Weng’s [*Beating Neural Nets with Code*](https://trinkle23897.github.io/beating-neural-nets/#en).

[Apache-2.0 code license](LICENSE) · [Third-party notices](NOTICE.md) · [Cite this work](CITATION.cff)
