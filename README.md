<p align="center">
  <a href="docs/film.md"><img src="docs/media/cover.webp" width="100%" alt="Heuristic Olympics — a simulated Unitree G1 completes a front flip on skis. Slow motion."></a>
</p>

<div align="center">

**Can a machine learn from a fall by rewriting the program that made it run?**

[Film · 05:58](docs/film.md)  ·  [Run](#quick-start)  ·  [19 events](#19-events)  ·  [Hardware](#from-simulation-to-hardware)  ·  [中文](docs/zh.md)

</div>

**Heuristic Olympics** explores how machines discover specialized algorithms through experience. Each of the 19 simulated [OlympicBench](https://github.com/AgentExams/OlympicBench) events has a Python controller you can read, change and run. Start with the moment a runner lost its footing.

## One fall, two programs

[![Synchronized replay of the same 25 m sprint start. The earlier runner falls while the revised runner stays upright.](docs/media/sprint.webp)](docs/sprint.md)

<sub>25 m sprint · MuJoCo · development seed 62055 · synchronized at half speed · [earlier program](evidence/sprint/a436.py#L25-L41) · [revision](controllers/sprint_100m.py#L25-L41)</sub>

On the left, the runner’s right knee hit the track. Its farthest recorded position was **6.843 m**. The runner on the right finished in **10.0045 s**. Both started with the same pose, track friction and starting signal.

**What changed?** The earlier controller switched gradually from a launch gait to a cruising gait on a fixed schedule. After the fall, the coding agent made the start and duration of that transition searchable. Here is the part of the [blend calculation](controllers/sprint_100m.py#L27) that changed.

```diff
- (self.n - 65) / 75.0
+ (self.n - RAMP[0]) / RAMP[1]
```

The [search](evidence/sprint/launch.py#L47-L79) tried 360 candidates. The selected program begins the transition about 0.83 seconds after the gun, down from 1.30 seconds. It also changes the launch gait. The failed start was reused during tuning, so this replay tells us the fix worked **on a known failure**.

### Did it work on other starts?

[![Each column is a matched start. A436 finished all 32. C321 was faster on all 30 shared finishes, with a lane foul and a fall on the other two.](docs/media/sprint-times.png)](docs/sprint.md#the-32-start-comparison)

**A436 finished 32/32. C321 finished 30/32.** The revision was faster on every shared finish, saving **0.472 s** on average. On the other two it [left the lane](evidence/sprint/judge/part1.json) and [fell](evidence/sprint/judge/part7.json). Each column above pairs one start. Crosses indicate failed attempts.

The earlier candidate was retested after the original evaluation. [Inspect all 32 pairs, the original baseline and the exact test protocol →](docs/sprint.md)

## What can a program learn?

In **heuristic learning**, a failed attempt can change what the next program measures, how it acts or which candidates a search keeps. People set the task and constraints. Coding agents propose and edit programs. Simulation and numerical search test those choices. The frozen controllers execute without a language model.

[![Three simulations show a skier predicting a landing, a swimmer reaching for the wall and the cycling leg of a triathlon.](docs/media/three-skills.jpg)](docs/experiments.md)

**01 · Predict a landing.** A skier has to open the tuck before touching snow. In 38 of 44 comparable trials the body rotated farther than predicted. [See how the estimate changed.](docs/experiments.md#skiing)

**02 · Change two lines.** A swimmer stopped 8 mm short of the finish criterion. Two lines curl eight finger joints near the wall. On six matched starts, finishes went from four to six. [Compare the first 851 identical commands and the first difference.](docs/experiments.md#swimming)

**03 · Reuse a skill.** A triathlon program combines swimming, cycling and running. Two falls on the run led to a change in how the search ranked candidates. [Trace the three parents and the new selection rule.](docs/experiments.md#triathlon)

## Quick start

Use Git, uv and Python 3.12 on Linux. This installs the [pinned simulator and judge](requirements.txt) and runs both sides of the sprint replay on CPU.

```sh
git clone https://github.com/ZaclingChang/Heuristic-Olympics.git
cd Heuristic-Olympics
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
python reproduce.py sprint-pair
```

Expect `FALL_DNF` followed by `10.0045 s`. Both should print `MATCH`. A reproduced failure counts as a match.

```sh
python verify.py                 # Check archived evidence without running physics
python reproduce.py sprint-32    # Three sprint versions on 32 starts each
python reproduce.py touch        # Open fingers and curled fingers
python reproduce.py all --five   # All 95 public attempts, including failures
```

[Replay viewer and setup](docs/reproduce.md) · [Rebuild the sprint programs](docs/sprint.md#rebuild-the-two-programs) · [Film chapters](docs/film.md)

## From simulation to hardware

Jiayi Weng’s locomotion challenge asks a harder question. **Can the same program run a physical robot without a neural locomotion policy?**

The [sprint controller](controllers/sprint_100m.py#L25-L62) computes joint targets directly from gait phase and feedback. The simulator supplies body state and a start signal. A physical robot would have to estimate that state, with noise and delay. Would the revised timing still help?

**We have run zero hardware trials.** Zero-shot success and the number of revisions needed after hardware feedback are both unknown. [What a real-world test would need to show →](docs/hardware.md)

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

## Research scope

Each controller is a local simulation result. Several build on earlier programs. These experiments do not establish independent discovery in every sport or superiority over neural policies.

Built on [OlympicBench](https://github.com/AgentExams/OlympicBench). Inspired by Jiayi Weng’s [*Beating Neural Nets with Code*](https://trinkle23897.github.io/beating-neural-nets/#en).

[Apache-2.0 code license](LICENSE) · [Third-party notices](NOTICE.md) · [Cite this work](CITATION.cff)
