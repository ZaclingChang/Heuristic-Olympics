# Sources and attribution

Heuristic Olympics is an independent research project. The controllers run on the standard sensor interface of [OlympicBench](https://github.com/AgentExams/OlympicBench/tree/1f10033e32ef99e62a90f5f45a544833839161df) by the OlympicBench contributors. We used its event definitions, simulator, judges, replay format and viewer. [Apache License 2.0](licenses/OlympicBench.txt) covers the upstream code. Install it separately using [requirements.txt](requirements.txt).

The simulated G1 is based on Unitree Robotics' model from MuJoCo Menagerie. See the [BSD 3-Clause notice](licenses/Unitree-G1.txt). The replays contain simulation state and scene descriptions. The film and README images are rendered from simulations. The repository does not bundle a separate mesh library.

Jiayi Weng's [Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/#en) inspired this investigation. The experiments here do not compare performance against neural policies.

The licenses in the licenses directory apply to their respective upstream materials. No separate license for the original project material has been selected yet.
