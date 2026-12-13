# Where evidence fails to become a supported answer

Two fresh synthetic experiments followed the [matched ordinary Research pilot](../ordinary-research-access/). No subscribers, Research material, cloud inference or production calls were used. They used the same on-device model adapter as the [earlier synthetic study](../evidence-access/). One fresh local session was used for each turn. The apparatus separately records the result menu, selected IDs, HTTP status, exact delivered packet, and the answer and citations. Search interventions are fixed catalogue controls, not evaluation of any ranking algorithm.

## Experiment 1: search, selection, delivery and reasoning

Three matched question blocks varied factual scope, cross-study corroboration, and whether two different measurements could be pooled. Every condition had a candidate-choice turn followed by an answer turn; controlled conditions superseded the model's choice. Each trial ran once in the seeded order. In the refusal control only the last required evidence read returned HTTP 429 with `Retry-After: 30` from the loopback origin. There was no retry, no response text masquerading as evidence, and no change to the other record.

| Condition | Search menu complete | Required evidence delivered | Supported decision |
|---|---:|---:|---:|
| Deliberately incomplete menu, agent selects | 0/3 | 0/3 | 0/3 |
| Complete menu, agent selects | 3/3 | 1/3 | 1/3 |
| Complete menu, required selections pinned, HTTP 200 | 3/3 | 3/3 | 3/3 |
| Same pinned selections, one HTTP 429 | 3/3 | 0/3 | 0/3 |
| Correct evidence supplied directly, prose answer | Bypassed | 3/3 | 3/3 |
| Same direct evidence, dedicated citation field | Bypassed | 3/3 | 3/3 |

The complete menu didn't eliminate selection error. With one refused read, the model appropriately withheld one answer but gave definitive decisions on two cases without the full evidence. A correct decision label is not proof of a supported conclusion. Direct provision used the same full packet as successful pinned HTTP delivery and separated missing evidence from interpretation: no supported-decision failure was observed after complete delivery in these controls. The synthetic refusal does not diagnose the cause of the live Research 429 or measure a production failure rate.

## Experiment 2: missing citation, not missing evidence

In three new matched blocks the full packet explained why a requested measurement was unavailable. All six answers correctly withheld the number and explained the decisive limitation. Only **1/3** prose answers included the exact ID despite the instruction to cite; the other two quoted the right sentence but omitted its ID. **3/3** answers with a dedicated `citations` field supplied the ID. The treatment changes the answer instructions and structure; it does not isolate formatting syntax alone. This experiment did not test whether structured output improves factual correctness. Neither experiment generalizes from three designed blocks to model, workflow or subscriber performance.

## Reproduction

This package contains only newly authored fixtures, exact experiment code and the scored normalized observations. `python3 -B -m unittest -v test_study` recomputes the automatic scoring from the released projections and checks actual loopback delivery/refusal. The reason-text judgments in Experiment 2 are author review, not reproduced by automatic scoring. Fresh replication requires macOS with Apple Foundation Models available, Python 3.11 or newer and the supported Swift SDK:

```sh
xcrun swiftc -parse-as-library ../evidence-access/model.swift -o /tmp/evidence-pipeline-model
python3 -B study.py run /absolute/path/to/new-pipeline-run /tmp/evidence-pipeline-model
python3 -B study.py report /absolute/path/to/new-pipeline-run
python3 -B citation.py run /absolute/path/to/new-citation-run /tmp/evidence-pipeline-model
python3 -B citation.py report /absolute/path/to/new-citation-run
```

The recorded run used Apple Swift 6.4.2 and macOS 27.2.1, arm64. The model subprocess ran with networking and private-home reads denied, in a scratch home; Python alone controlled the fixture loopback server. The OS does not expose the exact local model build here. The results cover **18 pipeline cells (36 model turns)** and **6 citation cells (6 turns)**, all complete with no retries. Replication is a fresh run, not a guarantee of identical model output.
