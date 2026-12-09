#!/bin/bash
# Runs the two checks on a pull request's head commit and makes the receipt.
#
#   checks.sh <telltale> <swift-mutator> <project> <base commit> <configuration> <out folder> <work folder>
#
# <project> is a clean checkout of the head commit with the base commit in its history. <configuration> is
# a JSON file with "testArguments", a list of what follows `swift test`, or a path that is not there.
# It ends with status 0 whatever the checks find. It ends with 1 if a check wrote no output or the receipt
# could not be made, and says which. What the checks print goes to files in <out folder>/logs, and not to
# standard output: a runner would take a line of it for a command.
set -u
telltale=$1 mutator=$2 project=$3 base=$4 configuration=$5 out=$6 work=$7

mkdir -p "$out/logs" "$work"
arguments=()
if [ -f "$configuration" ]; then
  # One argument to a line end of its own kind: an argument can have any character in it but that one.
  python3 -c 'import json, sys
given = json.load(open(sys.argv[1])).get("testArguments", [])
assert isinstance(given, list) and all(isinstance(one, str) and "\0" not in one for one in given), "testArguments is not a list of strings"
sys.stdout.write("".join(one + "\0" for one in given))' "$configuration" > "$work/arguments" 2> "$out/logs/configuration.log" \
    || { echo "The configuration could not be read: $(tail -1 "$out/logs/configuration.log")"; exit 1; }
  while IFS= read -r -d '' argument; do arguments+=("$argument"); done < "$work/arguments"
fi

"$telltale" mutants --base "$base" --tool "$mutator" --project "$project" --work "$work/mutants" --out "$out/mutants.json" \
  ${arguments[@]+-- "${arguments[@]}"} > "$out/logs/mutants.log" 2>&1
echo "telltale mutants ended with status $?"
"$telltale" fail-before --base "$base" --project "$project" --work "$work/fail-before" --out "$out/fail-before.json" \
  ${arguments[@]+-- "${arguments[@]}"} > "$out/logs/fail-before.log" 2>&1
echo "telltale fail-before ended with status $?"

for check in mutants fail-before; do
  [ -s "$out/$check.json" ] || { echo "telltale $check wrote no output. Its log is $check.log, in the logs the run keeps when it fails."; exit 1; }
done
"$telltale" receipt --mutants "$out/mutants.json" --fail-before "$out/fail-before.json" --out-dir "$out/receipt" > "$out/logs/receipt.log" 2>&1 \
  || { echo "The receipt could not be made. Its log is receipt.log, in the logs the run keeps when it fails."; exit 1; }
echo "The receipt is made."
