# A faster runner with two new failures

[Home](../README.md) · [Reproduce the runs](#run-the-comparisons) · [Hardware question](hardware.md)

A 25 m sprint looks like one skill. The controller has to handle two regimes. At the gun it must accelerate from rest. At speed it must place each foot under a moving body without drifting out of its lane. **When should one gait give way to the other?**

![Two controllers rerun from development seed 62055](media/sprint.webp)

## The observed failure

The [earlier candidate, A436](../evidence/sprint/a436.py), finished 15 of [16 development races](../evidence/sprint/a436.jsonl). On the last start, seed 62055, its right knee contacted the track at simulation time 4.142 s. The greatest recorded forward position was 6.843 m. There was also a contact-depth warning.

The two views above follow the pelvis with the same camera offset, lens and clock. They show simulation time 2.38–4.14 s at half speed, with a hold at the end. The left side stops just before the terminal contact. The finish time on the right comes from the full [race record](../evidence/sprint/regression.jsonl). The split screen was rendered for this page by rerunning both programs in the pinned simulator. The film’s sprint uses public seed 202.

## What the agent changed

The original program already had an alternating gait and feedback for balance and foot placement. The agent kept those mechanisms and questioned the fixed schedule that blends the launch posture into the cruising gait. A premature or delayed shift might leave the body poorly positioned for the next few steps. The fall motivated that hypothesis. Its exact cause remains unresolved.

```diff
-        blend = min(1.0, max(0.0, (self.n - 65) / 75.0))
+        blend = min(1.0, max(0.0, (self.n - RAMP[0]) / RAMP[1]))
```

Each control step is 20 ms. The [earlier rule](../evidence/sprint/a436.py#L25-L28) blends from step 65 over 75 steps, approximately 1.30–2.80 s after the start signal. The [new rule](../controllers/sprint_100m.py#L25-L28) exposes two parameters. The [selected values](../controllers/sprint_100m.py#L61-L62) put the interval at approximately 0.83–2.42 s. These are nominal timings, sampled on a discrete clock.

The coding agent defined the variables and [screening objective](../evidence/sprint/launch.py#L29-L45). A numerical search tried [360 candidate records](../evidence/sprint/c.jsonl), varying the launch gait and the timing together. It rewarded distance at step 190 while penalizing deviations in posture and motion over the last 48 steps. Each candidate faced three starts drawn in rotation from 62052–62059. These short simulations screened candidates. The full event judge decided race outcomes.

[Candidate C321](../controllers/sprint_100m.py) finished [24/24 development races](../evidence/sprint/selection.jsonl) on 62100–62123. It also completed **62055 in 10.0045 s**. Since 62055 appeared during search, that result is a regression check. Several parameters changed together, so the benefit of timing alone is unknown.

## The 32-start comparison

![Times for each start shared by A436 and C321. The revised program has two failures.](media/sprint-times.png)

The [original experiment](../evidence/sprint/precommit.json) set aside [32 starts](../evidence/sprint/seeds.json). The [freeze record](../evidence/sprint/lock.json) identifies two programs by hash. We later ran A436 on the same starts to compare the two versions in the animation directly. Its results are retrospective and were collected after the starts and the final outcomes were known.

| Program | Role | Valid finishes | All attempts |
| --- | --- | ---: | --- |
| [Parent](../evidence/sprint/reference.py) | Original baseline | 31/32 | [Original evaluation](../evidence/sprint/comparison) |
| [A436](../evidence/sprint/a436.py) | Intermediate candidate | 32/32 | [Later retest](../evidence/sprint/a436-retest.json) |
| [C321](../controllers/sprint_100m.py) | Frozen revision | 30/32 | [Original evaluation](../evidence/sprint/judge) |

In the figure, each column follows the archived seed order. The dark dot is A436. The blue dot is C321. Lower times are faster. Crosses are failures with no finish time.

On the 30 shared finishes A436 averaged **10.4417 s** and C321 averaged **9.9694 s**. The mean of the paired differences was **0.47234 s**. On seed [1903431507](../evidence/sprint/judge/part1.json), C321 crossed the lane boundary. On [1179851686](../evidence/sprint/judge/part7.json), its right knee hit the track. A436 completed both. A larger sample would be needed to estimate how reliably this trade-off generalizes.

## Run the comparisons

After [setup](../README.md#quick-start), run these commands from the repository root.

```sh
python verify.py
python reproduce.py sprint-pair
python reproduce.py sprint-32
```

The first command checks the records and recomputes the matched difference. The second runs both programs on 62055. The last runs A436, the parent and C321 on all 32 starts, including failures. The 96 diagnostic attempts are separate from the 95 public attempts across the 19 events.

## Rebuild the two programs

The following commands extract A436 and C321 from the original [cruise](../evidence/sprint/a.jsonl) and [launch](../evidence/sprint/c.jsonl) search logs, rerun the short candidate screens and compare the generated programs byte for byte. Use a fresh temporary copy because the search tools create new output files. Linux and an activated Python environment are assumed.

```sh
(
  set -e
  root="$PWD"
  work=$(mktemp -d)
  cp -R evidence/sprint "$work/"
  cd "$work/sprint"
  python compare.py first servo.py a 436 3 62020 8
  python compare.py second burst.py c 321 3 62080 12
  cmp candidates/a436.py "$root/evidence/sprint/a436.py"
  cmp candidates/c321.py "$root/controllers/sprint_100m.py"
)
```

To repeat the launch search itself, run `python launch.py repeat burst.py a 436 62052 8 3 190 18 20 3 .55 584` inside the temporary sprint directory. This reruns the numerical search from the saved parent. It does not replay the coding agent’s design decisions. Platform differences can change the order in which candidates rank.
