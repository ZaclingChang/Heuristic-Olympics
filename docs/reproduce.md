# Reproduction guide

[Install the pinned dependencies](../README.md#quick-start) in a new Python 3.12 environment. Run the commands below from the repository root with that environment active. The examples use Linux x86-64. The runner uses CPU physics and the standard sensor interface.

## Check the archive

```sh
python verify.py
```

This reads the [manifest](../events.json), checks the SHA-256 of every selected controller, replay and five-start report, and compares the chosen result with its film chapter and decoded replay. It also checks the sprint comparisons, ski calibration counts, paired swimming action arrays and both triathlon batches. It does not start a simulation.

## Sprint comparisons

Use [the sprint guide](sprint.md#run-the-comparisons) to repeat the failure and revision on seed 62055, compare three programs on 32 matched starts, or reconstruct the two candidates from their search records.

## Rerun a frozen program

```sh
python reproduce.py freestyle_skiing
python reproduce.py touch
python reproduce.py hurdles_110m --five
python reproduce.py all
python reproduce.py all --five
```

The first command runs just seed 0. The second runs both swimming programs on development seed 61807. The last two run 19 film selections and all 95 archived public starts, respectively. Each policy runs in the benchmark's separate worker process, without the seed in its observation metadata. A match requires the same validity, raw mark, integrity status and ordered foul codes, with a passing integrity check. A reproduced failure can therefore print `MATCH`. No trial is discarded.

For a new experiment, copy a policy and use the OlympicBench CLI. The archive checks deliberately protect the reference programs from silent edits.

```sh
cp controllers/freestyle_skiing.py /tmp/my-skier.py
olympics eval --event freestyle_skiing --policy /tmp/my-skier.py:SubmittedPolicy --isolated
```

The package is pinned to [commit 1f10033](https://github.com/AgentExams/OlympicBench/tree/1f10033e32ef99e62a90f5f45a544833839161df), with MuJoCo 4.1.0 and NumPy 2.6.0 for the film reruns. The original round-five search used NumPy 2.5.5. Small differences in floating-point behavior can compound in contact-rich simulations. If a run differs, retain the observed result and report the platform, package versions, event and seed.

## Revisit a failure or rerun a search

The ski scripts read the event name from the working directory. These commands replay the exact first records in two historical logs, including their parameter overrides. Row ranges start at zero and exclude the upper bound.

```sh
(
  cd evidence/freestyle_skiing
  python replay.py flip1.jsonl 0 1
  python replay.py timing.jsonl 0 1
  python angle_check.py timing.jsonl
)
```

Expected first two results are an invalid 0.0 and a valid 98.05. To repeat the earlier cross-entropy search in a temporary directory, run the following **optional** 448 simulations. This stage optimized nine parameters in a chosen program structure. It predates the final calibration. [Original configuration](../evidence/freestyle_skiing/flip7.json) · [Original candidate log](../evidence/freestyle_skiing/flip7.jsonl)

```sh
(
  work=$(mktemp -d)
  cp -R evidence/freestyle_skiing "$work/"
  cd "$work/freestyle_skiing" || exit 1
  cp flip7.json repeat.json
  python search.py repeat.json
  echo "$PWD/repeat.jsonl"
)
```

To reconstruct the triathlon controller from its parent programs and the saved search ranking, run the following check. It compares the assembled candidate and the final program byte for byte.

```sh
(cd evidence/triathlon && python verify_policy.py)
```

The [swimming traces](../evidence/swimming/paired) store actions, state samples and timing for both attempts. The [development logs](../evidence) are selected evidence. This preview does not include every search stage or the film production environment.

## Watch a replay

Download a raw `.olyr` file from the [event table](../README.md#19-events) or use the copy in your clone. Drop it onto the [OlympicBench viewer](https://olympicbench.com/watch/). For a matching local viewer, use the [pinned web source](https://github.com/AgentExams/OlympicBench/tree/1f10033e32ef99e62a90f5f45a544833839161df/web) and its Node.js dependencies.

```sh
cd "$(mktemp -d)" || exit 1
git clone https://github.com/AgentExams/OlympicBench.git viewer-source
cd viewer-source
git checkout --detach 1f10033e32ef99e62a90f5f45a544833839161df
cd web
npm ci
npm run dev
```

Open the local address printed by the development server and drag in the replay. The viewer chooses its own cameras. The [film](film.md) also uses custom camera framing, close-ups, overlays and slow motion.
