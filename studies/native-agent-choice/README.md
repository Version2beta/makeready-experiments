# Autonomous browser route choice in native Pi

In the [assigned-route experiment](../native-browser-operations/), the model supplied arguments but the experiment chose the route. In this separate Linux trial, **native Pi agent-core 1.8.0 offered three real tools at once**: ordinary browser input, Chrome WebMCP, and direct HTTP. The pinned local Qwen and llama.cpp setup used the same synthetic service. The model chose which route to call, passed its own arguments, received the actual result, and could describe the outcome. The harness allowed at most one mutation per session and did not substitute another tool.

| Requested quantity | Route offered | First and only model tool choice | Verified state |
|---:|---|---|---|
| 1 | Browser UI, WebMCP, HTTP | WebMCP | Exactly one correct reservation |
| 3 | Browser UI, WebMCP, HTTP | WebMCP | Exactly one correct reservation |

Both sessions completed with two model turns, in Chrome for Testing `161.0.8216.0` on Linux. This is **two observations of autonomous choice within the offered set**, not evidence of a general model preference or that WebMCP is better than the other routes. Tool names, order and descriptions were fixed, not randomized. This run did not execute the selected route on EC2. Earlier setup attempts failed to call tools because the adapter export and then context safety allowance were wrong; they were not scored as model abstentions or replaced within the final trial. The native context was 8192 tokens in the final configuration with the actual model response cap held at 128.

## Reproduce

`python3 -B verify.py` checks the anonymous synthetic projection. For a fresh run, use the pinned Linux model and browser downloads and sandbox in the [assigned study setup](../native-browser-operations/). Run `npm ci --ignore-scripts` here to restore the pinned dependencies, set `OBSERVABLE_PI_MODULES` to the absolute path to this directory's `node_modules`, and run `bash webmcp-agent.sh CHROME LLAMA_SERVER MODEL NEW_OUTPUT NODE 16232` inside loopback isolation. The package loader is factored out here rather than importing the private laboratory; it loads the same package versions and compatible native stream module. No model weights, browser binaries, credentials, raw outputs, caller identities or tool-call IDs are included.
