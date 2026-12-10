#!/bin/bash
# Runs the two checks, as action/checks.sh runs them, on a commit with nothing to check, with the wrappers
# and the sampler, and writes the log, the samples and their summary to <out>.
#
#   measure.sh <telltale> <swift-mutator> <checks.sh> <out> [<home>]
#
# The commit is made in a new clone of this repository's HEAD: one line added to a text file. With <home>,
# the checks run with HOME set to it. Builds nothing but what the checks build, which for such a commit
# is nothing.
set -eu
telltale=$1 mutator=$2 checks=$3 out=$4 home=${5:-}
here=$(cd "$(dirname "$0")" && pwd)
root=$(git -C "$here" rev-parse --show-toplevel)
mkdir -p "$out"
project="$out/project"
git clone --quiet "$root" "$project"
git -C "$project" checkout --quiet --detach "$(git -C "$root" rev-parse HEAD)"
echo "a line with nothing to check" >> "$project/experiments/phase3-step6/nothing.txt"
git -C "$project" add experiments/phase3-step6/nothing.txt
git -C "$project" -c user.name=measure -c user.email=measure@invalid commit --quiet -m "Nothing to check"
base=$(git -C "$project" rev-parse HEAD~1)

WRAP_REAL_GIT=$(command -v git)
WRAP_REAL_SWIFT=$(command -v swift)
WRAP_REAL_TELLTALE=$telltale
WRAP_LOG="$out/wrap.log"
export WRAP_REAL_GIT WRAP_REAL_SWIFT WRAP_REAL_TELLTALE WRAP_LOG
: > "$WRAP_LOG"
python3 "$here/sample.py" "$out/samples.txt" &
sampler=$!
trap 'kill "$sampler" 2>/dev/null' EXIT
start=$(perl -MTime::HiRes=time -e 'printf "%.3f", time')
if [ -n "$home" ]; then mkdir -p "$home"; fi
env ${home:+HOME="$home"} PATH="$here/wrap:$PATH" \
  bash "$checks" "$here/wrap/telltale" "$mutator" "$project" "$base" "$root/.github/telltale.json" "$out/out" "$out/work"
end=$(perl -MTime::HiRes=time -e 'printf "%.3f", time')
kill "$sampler"
echo "checks.sh took $(perl -e "printf '%.3f', $end - $start") s"
python3 "$here/summarize.py" "$WRAP_LOG" "$(basename "$out")" > "$out/summary.json"
