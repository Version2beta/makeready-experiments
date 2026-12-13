#!/usr/bin/env bash
# Runs after the supervisor has established the private network namespace.
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "$0")"; pwd)
[[ $# == 6 ]] || { printf 'usage: %s CHROME LLAMA_SERVER MODEL OUTPUT NODE PORT\n' "$0" >&2; exit 2; }
chrome=$1 server=$2 weights=$3 out=$4 node=$5 port=$6
mkdir -- "$out"
endpoint="http://127.0.0.1:$port"
context=1024
# Native Pi reserves 4096 tokens for context-estimation safety, independently of the 128-token answer cap.
if [[ -n ${OBSERVABLE_PI_MODULES:-} ]]; then context=8192; fi
model_options=()
if [[ ${OBSERVABLE_DISABLE_REASONING:-} == 1 ]]; then
    model_options=(--chat-template-kwargs '{"enable_thinking":false}' --reasoning-budget 0)
fi
"$server" --host 127.0.0.1 --port "$port" --alias qwen-local --jinja --threads 2 --ctx-size "$context" --n-gpu-layers 0 --model "$weights" "${model_options[@]}" > "$out/llama.log" 2>&1 &
pid=$!
cleanup(){
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
}
trap cleanup EXIT
ready=0
for _ in $(seq 1 35); do
    if curl -fsS --max-time 1 "$endpoint/health" > "$out/model-health.json" 2>/dev/null; then ready=1; break; fi
    kill -0 "$pid" 2>/dev/null || break
    sleep 1
done
[[ "$ready" == 1 ]] || { printf '%s\n' 'Pinned local model did not become ready' >&2; exit 1; }
"$node" "$root/webmcp.mjs" "$chrome" "$out/experiment" "$endpoint"
