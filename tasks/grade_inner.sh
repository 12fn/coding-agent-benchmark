#!/usr/bin/env bash
# Runs inside the grading container (called by grade.sh). /src = the agent's tree (read-only), /stage = hidden tests.
set -eo pipefail
task_id=$1 sub=$2
cb=/models/bench/coding; python=$cb/venvs/grade/bin/python; go=$cb/toolchains/go/bin/go
export PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 GOENV=off GOWORK=off
export UV_THREADPOOL_SIZE=4 NODE_DISABLE_COMPILE_CACHE=1 GOTELEMETRYDIR=/tmp/telemetry
error_result() {
    printf '%s\n' "$1" >&2
    "$python" -B -c 'import json, sys; print(json.dumps(dict(task=sys.argv[1], passed=0, failed=0, errors=1, ok=False)))' "$task_id"
    exit 1
}
workdir=/tmp/w scratch=/tmp/scratch; mkdir "$scratch"
[[ -d /src/$sub && ! -L /src/$sub ]] || error_result 'Agent removed its work directory'
mkdir "$workdir"
cp -R -P -- "/src/$sub/." "$workdir/" || error_result "Could not copy the work directory"
rm -rf -- "$workdir/.git"
cp -R --remove-destination -- /stage/hidden/. "$workdir/" || error_result 'Could not copy grading tests'
read -r lang seconds <<< "$("$python" -B -c 'import json; m = json.load(open("/stage/meta.json")); print(m["lang"], m["timeout_s"])')"
case "$lang" in
    python) command=("$python" -m pytest -o cache_dir="$scratch/pytest-cache" --basetemp="$scratch/pytest-tmp" --junitxml="$scratch/junit.xml") ;;
    typescript) command=(node --test --test-concurrency=1 --test-reporter=tap) ;;
    go) command=("$go" test -json -count=1 ./...) ;;
    *) error_result 'Unsupported task language' ;;
esac
cd -- "$workdir"
status=0
timeout --kill-after=2s "${seconds}s" "${command[@]}" >"$scratch/output" 2>&1 || status=$?
cat -- "$scratch/output" >&2
"$python" -B /stage/report.py "$task_id" "$lang" "$status" "$scratch"
