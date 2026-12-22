#!/usr/bin/env bash
# grade.sh TASK_ID DIR [SUBDIR]: run the hidden tests against DIR/SUBDIR inside a sandbox container; one JSON line
# on stdout. DIR is mounted read-only and never opened on the host, because agent-written code lives in it.
set -eo pipefail
tasks_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source "$tasks_dir/../env.sh"
set -u
task_id=${1:-}
error_result() {
    printf '%s\n' "$1" >&2
    printf '{"task": "%s", "passed": 0, "failed": 0, "errors": 1, "ok": false}\n' "${task_id//[^A-Za-z0-9_]/}"
    exit 1
}
[[ $# -ge 2 && $# -le 3 && $task_id =~ ^(py|ts|go)[0-9]{2}_[a-z0-9_]+$ && -f $tasks_dir/$task_id/meta.json ]] ||
    error_result 'Usage: grade.sh <task_id> <dir> [subdir] (task ID must exist)'
[[ -d $2 ]] || error_result 'Directory does not exist'
[[ ! -L $tasks_dir/$task_id/hidden && -d $tasks_dir/$task_id/hidden ]] || error_result 'Hidden test directory is missing'
# Staged copy, because nothing under /home may be mounted. The reference solution is not staged.
mkdir -p "$CB/sbx"
stage=$(mktemp -d "$CB/sbx/grade.XXXXXXXX") || error_result 'Could not create stage'
trap 'rm -rf -- "$stage"' EXIT
cp -R -- "$tasks_dir/$task_id/hidden" "$tasks_dir/$task_id/meta.json" "$tasks_dir/report.py" "$tasks_dir/grade_inner.sh" "$stage/"
chmod -R a+rX "$stage"
"$CB/venvs/cbtools/bin/python" "$tasks_dir/../lib/sbx.py" run --profile grade --stage "$stage" --src "$2" --timeout 300 \
    --mem 3g -- bash /stage/grade_inner.sh "$task_id" "${3:-.}" || error_result 'Grading container failed'
