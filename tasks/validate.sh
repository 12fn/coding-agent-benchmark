#!/usr/bin/env bash
set -eo pipefail

source /opt/model-bench/coding/env.sh
set -u

tasks_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
python=/models/bench/coding/venvs/grade/bin/python
scratch=$(mktemp -d /models/bench/coding/cache/tmp/validate.XXXXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
export BENCH_GO_CACHE="$scratch/go-build"
export PYTHONDONTWRITEBYTECODE=1

assert_result() {
    "$python" -B -c '
import json, sys
expected, task, result = sys.argv[1:]
data = json.loads(result)
assert data["task"] == task, data
assert data["ok"] is (expected == "true"), data
if data["ok"]:
    assert data["passed"] >= 9, data
else:
    assert data["failed"] > 0 and data["errors"] == 0, data
' "$1" "$2" "$3"
}

run_case() {
    local task_dir=$1 stage=$2 expected=$3 id workdir result
    id=${task_dir##*/}
    workdir="$scratch/$id-$stage"
    mkdir -- "$workdir" || return 1
    cp -R -- "$task_dir/repo/." "$workdir/" || return 1
    if [[ $stage == solution ]]; then
        cp -R -- "$task_dir/solution/." "$workdir/" || return 1
    fi
    if result=$("$tasks_dir/grade.sh" "$id" "$workdir" 2>"$scratch/$id-$stage.log") &&
        assert_result "$expected" "$id" "$result"; then
        return 0
    fi
    printf '%s %s: %s\n' "$id" "$stage" "$result" >&2
    cat -- "$scratch/$id-$stage.log" >&2
    return 1
}

printf '%-28s %-13s %s\n' 'Task' 'Baseline' 'Solution'
printf '%-28s %-13s %s\n' '----' '--------' '--------'
count=0
validated=0
for metadata in "$tasks_dir"/*/meta.json; do
    [[ -f $metadata ]] || continue
    task_dir=${metadata%/meta.json}
    baseline='ERROR'
    solution='ERROR'
    if run_case "$task_dir" baseline false; then baseline='fails'; fi
    if run_case "$task_dir" solution true; then solution='passes'; fi
    printf '%-28s %-13s %s\n' "${task_dir##*/}" "$baseline" "$solution"
    count=$((count + 1))
    if [[ $baseline == fails && $solution == passes ]]; then
        validated=$((validated + 1))
    fi
done
printf '\n%d/%d tasks validated\n' "$validated" "$count"
[[ $count == 18 && $validated == "$count" ]]
