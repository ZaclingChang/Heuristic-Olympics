# What would transfer to a real robot?

[Home](../README.md) · [Sprint evidence](sprint.md) · [Reproduction guide](reproduce.md)

Jiayi Weng’s real-robot locomotion challenge asks whether a policy developed through heuristic learning can control a physical robot without a neural locomotion controller. The interesting test for this project is whether the same feedback rules that helped a simulated runner still work with estimated state and real contact.

**Status · simulation only.** No physical robot has run these policies in this study. There is no hardware footage, no measured zero-shot success rate and no count of revisions needed to transfer the policy. This simulation study leaves the hardware challenge open.

## Where the sprint policy ends

The complete [runner](../controllers/sprint_100m.py#L10-L62) uses an alternating leg oscillator, an explicit launch schedule, filtered velocities, and corrections for posture and lateral drift. Its arrays hold named gait parameters. It computes 43 joint targets every 20 ms. It does not call a neural gait controller, a vendor walking primitive or an online language model.

| Layer | What runs in this simulation | What a hardware report would need |
| --- | --- | --- |
| Observations | [Body position, orientation and velocities](https://github.com/AgentExams/OlympicBench/blob/1f10033e32ef99e62a90f5f45a544833839161df/src/olympics/core/robot_loader.py#L154-L169) come from simulation state. The [event supplies the gun signal](https://github.com/AgentExams/OlympicBench/blob/1f10033e32ef99e62a90f5f45a544833839161df/src/olympics/events/sprint_100m/event.py#L350-L369). | Estimator inputs, coordinate frames, calibration, signal timing and latency |
| Locomotion | [Joint targets](../controllers/sprint_100m.py#L31-L60) depend on the program’s clock and observed motion. | The exact policy hash and every helper or SDK layer that makes movement decisions |
| Actuation | The [event passes targets to MuJoCo](https://github.com/AgentExams/OlympicBench/blob/1f10033e32ef99e62a90f5f45a544833839161df/src/olympics/events/sprint_100m/event.py#L289-L290). | Motor interface, low-level control configuration and any differences from simulation |

Coding agents participated in development. Numerical search chose gait parameters. The archived scripts and results support testing controller behavior. The archive does not establish the exact public model, prompts and tool history for every design decision. Those details would be needed to reproduce the discovery process independently.

## Two measurements worth collecting

1. **Zero-shot transfer.** Before any hardware-informed edit, record how many independent trials the frozen simulation policy completes. Include all failures and interventions in the denominator.
2. **Revisions after physical feedback.** Count each policy change informed by a real trial. For each one, retain the observation, hypothesis, code diff, new hash and before/after results in both environments. Track interface adaptation and sensor calibration separately.

A prospective study would specify the task, safe operating envelope, success criterion, randomization and stopping rules before testing. The challenge’s usual target is at least 90% success over at least ten consecutive independent randomized hardware trials after freezing the policy. The 32 [simulation starts](sprint.md#the-32-start-comparison) provide no estimate of that hardware rate.

A credible report would link each attempt to a commit, runtime configuration, uncut video and synchronized command and sensor logs. It would identify any operator intervention and preserve failed runs. The published policy and the executed policy should be traceable to the same source, with hardware adapters documented separately.

The first research question is concrete. How much of the advantage of an earlier gait transition survives when the controller loses direct access to simulator velocity and orientation?
