# Native browser operations on Linux

## Assigned routes, real model calls

In two synthetic reservation blocks, Qwen2.5-0.5B-Instruct (Q4_K_M, `llama.cpp` b7200) supplied the operation parameters through its actual function-call interface. The experiment assigned the route: browser form, native WebMCP, or direct HTTP. Chrome for Testing `161.0.8216.0` actually discovered, invoked, and returned the registered WebMCP tool. The ordinary-browser lane used real browser input rather than calling the operation directly. Each lane applied the correct reservation **2/2**, with exactly one request and checked SQLite state every time. This does **not** measure autonomous route preference or general reliability; it is two designed blocks. It was verified on Linux CI, not on the disposable EC2 browser profile.

## Separate browser capability check

Playwright `1.66.0` drove actual Firefox `162.0` and Linux WebKit `27.2`. On the synthetic fixture, both clicked a real form control, produced the expected POST and displayed its result. DOM, accessibility and screenshot witnesses were captured. Neither of these pinned builds exposed `document.modelContext` or `navigator.modelContext` in the tested secure loopback context. This does not say that all Firefox or WebKit releases lack WebMCP. Linux WebKit is not Safari.

## Reproduction

`python3 -B verify.py` recomputes the checks from the released synthetic projections. The full traces were inspected separately; this replay verifies counts, not a new browser run.

For new runs use Linux x86-64 and Node `26.12.0`. Obtain [Chrome for Testing 161.0.8216.0](https://storage.googleapis.com/chrome-for-testing-public/161.0.8216.0/linux64/chrome-linux64.zip), [llama.cpp b7200 Ubuntu x64](https://github.com/ggml-org/llama.cpp/releases/download/b7200/llama-b7200-bin-ubuntu-x64.zip) and the [pinned GGUF weight file](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf) from their publishers. Exact SHA-256 hashes, in that order:

```text
986388881c6c021fc45e6586fef752c6451ad263297772bc5276c963b37f1ad2
7d89fe1f0c2e9a0e6f88dd17de5ae354933a9c961f70c9730e151187c417d6e2
74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db
```

Use a disposable Linux environment, set up Chrome's supported sandbox and isolate the fixture and model to loopback. Do not use `--no-sandbox` or grant the fixture Internet access. Use absolute paths: `bash webmcp-agent.sh CHROME LLAMA_SERVER MODEL NEW_OUTPUT NODE 16231`. The script starts the pinned model and runs the matched assigned-route study. For the other engines: `cd playwright`, run `npm ci --ignore-scripts`, install the pinned Firefox/WebKit browser and OS dependencies using `node_modules/.bin/playwright install --with-deps firefox webkit`, and run `node check.mjs NEW_OUTPUT` in a private loopback namespace. Third-party runtime files, hosted accounts and private artifacts are not part of this release.
