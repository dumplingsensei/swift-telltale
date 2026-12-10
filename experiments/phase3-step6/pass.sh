#!/bin/bash
# Runs the two checks once, with action/checks.sh, with the wrappers first on PATH and the sampler going,
# for one pass of the run on GitHub. Writes the wrappers' log, the samples and their summary to <record>.
#
#   pass.sh <label> <record> <checks.sh> <telltale> <swift-mutator> <project> <base commit> <configuration> <out> <work>
#
# The arguments after <checks.sh> are those of checks.sh. <record> must be outside <project>: the checks
# refuse a project with files that git does not track. Ends with the status of checks.sh.
set -u
label=$1 record=$2 checks=$3 telltale=$4
shift 4
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$record"

# The real ones, found before the wrappers are put first on PATH.
WRAP_REAL_GIT=$(command -v git)
WRAP_REAL_SWIFT=$(command -v swift)
WRAP_REAL_TELLTALE=$telltale
WRAP_LOG="$record/wrap.log"
export WRAP_REAL_GIT WRAP_REAL_SWIFT WRAP_REAL_TELLTALE WRAP_LOG
: > "$WRAP_LOG"
echo "pass $label: git is $WRAP_REAL_GIT, swift is $WRAP_REAL_SWIFT, telltale is $telltale"

now() { perl -MTime::HiRes=time -e 'printf "%.3f", time'; }
python3 -B "$here/sample.py" "$record/samples.txt" &
sampler=$!
start=$(now)
PATH="$here/wrap:$PATH" bash "$checks" "$here/wrap/telltale" "$@"
status=$?
end=$(now)
kill "$sampler"
echo "pass $label: checks.sh ended with status $status and took $(perl -e "printf '%.3f', $end - $start") s"
printf '%s\t%s\t%s\n' "$start" "$end" "$status" > "$record/checks.txt"
python3 -B "$here/summarize.py" "$WRAP_LOG" "$label" > "$record/summary.json"
python3 -B -c 'import json, sys
for check in json.load(open(sys.argv[1]))["checks"]:
    kinds = ", ".join("%s %s s in %s" % (k, v["seconds"], v["calls"]) for k, v in check["byKind"].items())
    print("pass %s: %s %s s (%s; the rest %s s)" % (sys.argv[2], check["check"], check["seconds"], kinds, check["rest"]))' \
  "$record/summary.json" "$label"

# What was measured, checked here so that a pass that measured nothing says so in the run.
calls=$(python3 -B -c 'import json, sys; print(len(json.load(open(sys.argv[1]))["checks"]))' "$record/summary.json" 2>/dev/null || echo 0)
listed=$(grep -c -v -e '^@ ' -e '^! ' "$record/samples.txt" 2>/dev/null || true)
failed=$(grep -c '^! ' "$record/samples.txt" 2>/dev/null || true)
if [ "$calls" -lt 3 ]; then
  echo "::warning title=Pass $label measured less than it should::The wrappers' log has $calls of the 3 starts of telltale that a pass makes."
fi
if [ "${listed:-0}" -eq 0 ] || [ "${failed:-0}" -gt 0 ]; then
  echo "::warning title=Pass $label sampled less than it should::The sampler listed ${listed:-0} processes, and ps failed in ${failed:-0} of its samples."
fi
exit $status
