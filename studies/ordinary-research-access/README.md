# Ordinary Research access: from search to supported conclusions

Four matched questions tested whether ordinary Research access helps an agent investigate existing studies. The questions tested a particular finding, a two-study synthesis, a reviewed relationship and a deliberately unsupported measurement. Both arms used the same local Apple Foundation Models adapter and fresh sessions. In each case the model proposed a query, chose up to three records from one page, and answered from the full evidence actually delivered. The no-access control received an empty page and an empty evidence packet. A separate credentialed broker used ordinary read-only MCP and respected gateway pacing; the model process could not directly access the network or private home. No calls were retried. The study did not test on-demand relationship discovery.

| Outcome | Access | No access |
|---|---:|---:|
| Fully substantiated conclusions or abstentions under the frozen citation rule | 0/4 | 0/4 |
| Useful partial outcomes grounded in delivered evidence | 3/4 | 0/4 |
| Complete cross-record conclusions | 0/4 | 0/4 |
| Local model turns | 12 | 12 |
| Ordinary read attempts | 12 | 0 |
| Median session wall time | 17.769 s | 2.574 s |

Of five predeclared target references, four appeared in search and two reached the final model input. The losses were different: one reference was not on the returned page, the agent did not select one, and one selected evidence read received HTTP 429. In the case designed to test abstention, the evidence reached the agent and it correctly explained why the measurement was unavailable, but it omitted the source ID. In the no-access arm, three answers appropriately withheld missing facts; one claimed findings with placeholder citations.

The access arm spent 20.493 seconds in local inference versus 11.092 seconds without access, and processed 12,166 versus 4,925 input bytes. Session time also includes gateway pacing and the initial connection. These figures are not standalone service latency, provider tokens, or cost. There was no external inference. One run per question and condition does not establish a population effect or ordinary-customer acceptance.

## Reproduce the analysis

Run `python3 -B summarize.py` from this directory. It recomputes the totals from the released cell-level counters and author-coded dispositions in `observations.json`. These counters do not let a reader regrade the private answers. They contain no subscriber content, record IDs, questions, model outputs or customer information. The [synthetic companion](../evidence-access/) provides a fully public example that can be run again with the same local model interface. A new ordinary-service replication needs the investigator's own authorized access, prospectively pinned questions, citations from lawful sources, and a separate scoring checklist; it is not a replay against the historical service state.
