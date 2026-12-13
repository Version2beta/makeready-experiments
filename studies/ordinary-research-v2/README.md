# After search: a matched ordinary reader experiment

We compared one-page and bounded-continuation search menus and direct evidence supply on **three new questions**, using the same isolated on-device model and the actual ordinary Research reader v2. The agent proposed the search and selected records within both menus. The route and direct packet were assigned; the agent did not choose among those routes. Each question ran once per arm. The three kinds of question were a reported result, a cross-study attribution, and a measurement the evidence could not support.

| Stage | One page | Continuation | Direct supply |
|---|---:|---:|---:|
| Predeclared reference positions found | 5/6 | 5/6 | Not applicable |
| Required references delivered | 2/6 | 0/6 | 6/6 |
| Useful partial answers | 1/3 | 0/3 | 3/3 |
| Fully supported under the prospectively frozen method, scope and citation checklist | 0/3 | 0/3 | 0/3 |

The continuation did not add a target in these three bounded searches. The agent sometimes selected none of the useful records even when the complete set was on its menu. Direct delivery made more useful work possible, but did not remove interpretation or reporting errors: one answer omitted a necessary method detail, another stopped before explaining a disagreement, and one correctly withheld a production estimate while misstating a fixture observation. These are not retrieval misses. We did not prove that pagination hurts, that complete evidence guarantees correctness, or that this reader is better than its predecessor on matched tasks.

A separate, model-free paired transport check held the two target IDs per block fixed. Three native batch requests returned the same six full projections as six serial reads, without refusal. The summed supervised times were **6.565 s batch vs 14.071 s serial**, including deliberate pacing and possible connection setup. This is not a comparison of backend latency or capacity. The study had 18 local model turns, no cloud inference, no retries, and no deliberate rate-limit challenge.

Run `python3 -B summarize.py` to recompute the counts and times from nine anonymous answer rows and three transport pairs. The released dispositions are author-coded; they cannot independently regrade private answers. A fresh replication needs lawful ordinary access, independently frozen questions, exact source revisions and a new rubric; the historical service state and underlying records are not distributed here.
