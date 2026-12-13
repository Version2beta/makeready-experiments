# Evidence access and supported answers

Can an agent that retrieves the right evidence use it correctly? This small **synthetic** experiment pairs four fictional questions with and without search access to the same seven-record corpus. It does not use Makeready Research or test any subscriber feature.

A fresh on-device turn proposes a query in each cell. The available arm uses a deterministic lexical search; the unavailable arm receives no results. A second fresh turn gets the same answer instructions and question plus only the arm's search payload. The agent sees neither the reference answers nor the scoring rule. The shuffled order, model adapter, fixture, bound of 16 turns, and exact-answer rubric were frozen before execution. Full answers also had a reason field; the automatic rubric grades the answer, exact citations and their delivery, not the prose quality of reasons.

| Outcome | Access | No access |
|---|---:|---:|
| All required records delivered | 4/4 | 0/4 |
| Supported answer | 3/4 | 0/4 |
| Unsupported assertion | 1/4 | 2/4 |
| Withheld | 0/4 | 2/4 |

With access, the model answered the scoped lookup, the independent-study comparison and the incompatible-denominator question with the required citations. It answered **8** instead of **1** on the duplicate-study question: both necessary records arrived, so this was not a retrieval miss. Without access, the model correctly rejected pooling once but had no evidence to establish that answer. This is one run on four designed questions; it is not a population effect, a model ranking, or evidence that a real research subscription improves scientific reasoning.

## Reproduce

`python3 -B -m unittest -v test_study` in this directory verifies the retained answer/citation projections against the fixture and per-cell results without inference. The retained data contain the scored fields only; no prompts, free-text outputs, private corpus data or credentials are published. `results.json` distinguishes delivery, value match, support, withholding and unsupported assertions.

For a fresh replication, use Python 3.11+ and macOS with an available Apple Foundation Models on-device model and a Swift SDK that supports it:

```sh
xcrun swiftc -parse-as-library model.swift -o /tmp/evidence-access-model
python3 -B study.py run /absolute/path/to/new-run --model /tmp/evidence-access-model
python3 -B study.py report /absolute/path/to/new-run
```

The observed run used macOS 27.2.1 arm64 and Apple Swift 6.4.2. The OS does not expose the underlying model build through this program. There were 16 completed local turns, no cloud inference and no retries. A replication is not expected to produce identical outputs across OS or model versions. Keep failed or partial runs separate; do not reuse a run directory.
