# Three ways a program changed

[Home](../README.md) · [Run the experiments](reproduce.md) · [Find the scenes](film.md)

## Skiing

![The controller opens the tuck when the predicted angle crosses the threshold](media/release.jpg)

**Watch at 00:16.** The [early double-flip attempt](../evidence/freestyle_skiing/flip.py#L27-L45) combines timed leg movements with a condition on position, descent relative to the slope and height. On development seed 61000, a left hand hit the snow at 5.25 s. Only 6 of the [128 attempts](../evidence/freestyle_skiing/flip1.jsonl) were valid.

A later design attempts a single flip. It tracks cumulative pitch across the angle wrap, estimates velocity from recent observations and intersects a ballistic trajectory with the landing slope. Opening the legs changes the rotation rate. The [instrumented candidate](../evidence/freestyle_skiing/record.py#L50-L64) recorded its angle estimate at release and the observed angle at first contact.

- **Calibration.** On seed 61300, 6.65 radians predicted became 6.82 radians at contact. Of [45 trials](../evidence/freestyle_skiing/timing.jsonl), one had no takeoff. In 38 of the remaining 44, the observed angle exceeded the estimate.
- **Search.** The [nine configurations](../evidence/freestyle_skiing/flip9.jsonl) each ran on 16 starts. Tuning continued after this grid. The [final program](../controllers/freestyle_skiing.py#L43-L73) uses a rotation factor of 0.45 and opens at a predicted 7.12 radians or under 0.13 s remaining. Its posture and landing feedback changed too.
- **Check.** On [61940–61987](../evidence/freestyle_skiing/verification.jsonl), 47 of 48 runs were valid. Seed 61969 fell on approach. Two valid runs had contact-depth warnings. The film’s 98.82 points come from [public seed 0](../evidence/results/freestyle_skiing.json).

The early and final batches differ in maneuver, controller and initial conditions. They document a development history. They cannot isolate the effect of the new threshold.

## Swimming

![Two commands curl eight finger joints as the swimmer reaches for the wall](media/touch.jpg)

**Watch at 01:08.** On seed 61001, [four stroke candidates](../evidence/swimming/progress.json) moved the pelvis 3.57, 5.73, 10.15 and 11.92 m in eight seconds. Fixing the arms beat the earliest moving-arm solution. Later candidates changed the phases, initial search distribution and stroke representation. The [stroke code](../evidence/swimming/stroke.py) accepts each saved parameter vector. This comparison cannot isolate the benefit of a second harmonic.

**Watch at 01:37.** The judge looks at the palm, head or torso. Seed 61807 reached a maximum judged position of 24.992 m in a 25 m pool. That is an 8 mm gap in the scoring measurement. It says nothing about the distance from the fingertips to the wall.

The [existing finish branch](../evidence/swimming/reach.py#L39-L49) already extends the arms. Could the fingers be in the way? The [revision](../evidence/swimming/fist.py#L41-L51) adds exactly these commands inside that branch.

```diff
+            a[25:29]=-1.37*v
+            a[39:43]=1.37*v
```

On the same start the first 851 control commands agree. At 17.02 s the first difference involves only those eight finger joints. The [open hand](../evidence/swimming/paired/open.json) timed out at 45 s. The [curled hand](../evidence/swimming/paired/closed.json) finished in 18.184 s. Across seeds 61806–61811 the two programs finished [4/6](../evidence/swimming/reach.jsonl) and [6/6](../evidence/swimming/touch.jsonl) respectively. The geometry explanation remains a hypothesis. The later 16.446 s swim uses a different start, public seed 303.

## Triathlon

![Swim, cycle and run routines with their source programs](media/relay.jpg)

**Watch at 02:01.** The [assembly script](../evidence/triathlon/assemble.py) combines a [swimming candidate](../evidence/swimming/v3.py), the [round-four cyclist](../evidence/triathlon/parents/cycle.py) and an [earlier sprint controller](../evidence/triathlon/parents/run.py). The runner switches from a starting gun to elapsed stage time. Its parent predates the individual sprint program in the event table.

The [first running search](../evidence/triathlon/stride.py) varied 21 parameters. The [candidate](../evidence/triathlon/relay4.py) fell on the run on [two of 16 starts](../evidence/triathlon/validation.jsonl). The [next search](../evidence/triathlon/robust.py#L7-L17) ranked candidates first by how often they covered 12 m within limits on lean and lateral drift. The competition judge stayed fixed. The frozen version finished [16/16 on a different batch](../evidence/triathlon/final.jsonl). This is an unpaired comparison.

The [stage selector](../controllers/triathlon.py#L154-L160) reads the simulator’s stage signal. The environment resets the body at each transition. On [seed 303](../evidence/results/triathlon.json), switches occur at 8.0084 s and 12.2358 s. The race ends at 18.3744 s. Mounting and dismounting are outside this task.

## Who did what?

Humans set the research question and constraints. Coding agents wrote and revised candidate programs. Numerical search and physical calibration supplied parameter choices. The ski group worked in a fresh context and shared experience within the group. The swimming work had prior project context. Triathlon explicitly reused earlier programs. During evaluation the simulator calls frozen Python policies. No live language model chooses joint actions.

The archive includes selected development records, code and public attempts. It does not reconstruct every exploratory session. Reproducing a frozen controller tests the recorded behavior. An independent discovery study would need a new search and fresh evaluation starts.
