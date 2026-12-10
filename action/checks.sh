#!/bin/bash
# Runs the two checks on a pull request's head commit and makes the receipt.
#
#   checks.sh <telltale> <swift-mutator> <project> <base commit> <configuration> <out folder> <work folder>
#
# <project> is a clean checkout of the head commit with the base commit in its history. <configuration> is
# a JSON file with "testArguments", a list of what follows `swift test`, or a path at which nothing is.
# <out folder> must not hold results of an earlier run.
#
# It ends with status 0 whatever the checks find. It ends with 1 if the checks could not be run: a check
# was used wrongly or wrote no output, the receipt could not be made, the configuration could not be
# read, or an earlier run's results are in the way. It says which. What the checks print goes to files in
# <out folder>/logs, and not to standard output: a runner would take a line of it for a command.
set -u
telltale=$1 mutator=$2 project=$3 base=$4 configuration=$5 out=$6 work=$7

# A result that is there already would be taken for this run's if a check then wrote none.
for earlier in "$out/mutants.json" "$out/fail-before.json" "$out/receipt"; do
  if [ -e "$earlier" ] || [ -L "$earlier" ]; then echo "$earlier is there already, from an earlier run. Give a folder without it."; exit 1; fi
done
mkdir -p "$out/logs" "$work" || { echo "The folders for the results and the work could not be made."; exit 1; }

arguments=()
if [ -e "$configuration" ] || [ -L "$configuration" ]; then
  [ -f "$configuration" ] || { echo "The configuration is not a file: $configuration"; exit 1; }
  # One argument to a line end of its own kind: an argument can have any character in it but that one.
  python3 -c 'import json, sys
given = json.load(open(sys.argv[1])).get("testArguments", [])
assert isinstance(given, list) and all(isinstance(one, str) and "\0" not in one for one in given), "testArguments is not a list of strings"
sys.stdout.write("".join(one + "\0" for one in given))' "$configuration" > "$work/arguments" 2> "$out/logs/configuration.log" \
    || { echo "The configuration could not be read: $(tail -1 "$out/logs/configuration.log")"; exit 1; }
  while IFS= read -r -d '' argument; do arguments+=("$argument"); done < "$work/arguments"
fi

# A check ends with status 0 if it gave a result and with 1 if it judged nothing: both leave an output.
# Any other status is a check that could not be run.
"$telltale" mutants --base "$base" --tool "$mutator" --project "$project" --work "$work/mutants" --out "$out/mutants.json" \
  ${arguments[@]+-- "${arguments[@]}"} > "$out/logs/mutants.log" 2>&1
mutants=$?
echo "telltale mutants ended with status $mutants"
"$telltale" fail-before --base "$base" --project "$project" --work "$work/fail-before" --out "$out/fail-before.json" \
  ${arguments[@]+-- "${arguments[@]}"} > "$out/logs/fail-before.log" 2>&1
failBefore=$?
echo "telltale fail-before ended with status $failBefore"

kept="in the logs the run keeps when it fails"
[ "$mutants" -le 1 ] || { echo "telltale mutants could not be run. Its log is mutants.log, $kept."; exit 1; }
[ "$failBefore" -le 1 ] || { echo "telltale fail-before could not be run. Its log is fail-before.log, $kept."; exit 1; }
for check in mutants fail-before; do
  [ -s "$out/$check.json" ] || { echo "telltale $check wrote no output. Its log is $check.log, $kept."; exit 1; }
done
"$telltale" receipt --mutants "$out/mutants.json" --fail-before "$out/fail-before.json" --out-dir "$out/receipt" > "$out/logs/receipt.log" 2>&1 \
  || { echo "The receipt could not be made. Its log is receipt.log, $kept."; exit 1; }
echo "The receipt is made."
