#!/bin/bash
# Runs the checks the configuration names on a pull request's head commit and makes the receipt.
#
#   checks.sh <telltale> <swift-mutator> <project> <base commit> <configuration> <out folder> <work folder>
#
# <project> is a clean checkout of the head commit with the base commit in its history. <configuration> is
# a JSON file, or a path at which nothing is. It may hold "testArguments", a list of what follows
# `swift test`, and "checks", a list of the checks to run: "mutants", "fail-before" or both. Without
# "checks", both run. <swift-mutator> is the path of the mutation tool; it may be empty, or name nothing,
# when "mutants" is not among the checks. <out folder> must not hold results of an earlier run.
#
# It writes mutants.json, fail-before.json and fail-before-times.json for the checks that run, and the
# receipt, made of their outputs, in receipt/.
#
# It ends with status 0 whatever the checks find. It ends with 1 if the checks could not be run: a check
# was used wrongly or wrote no output, the receipt could not be made, the configuration could not be
# read or names the checks wrongly, or an earlier run's results are in the way. It says which. What the
# checks print goes to files in <out folder>/logs, and not to standard output: a runner would take a line
# of it for a command.
set -u
telltale=$1 mutator=$2 project=$3 base=$4 configuration=$5 out=$6 work=$7

# A result that is there already would be taken for this run's if a check then wrote none.
for earlier in "$out/mutants.json" "$out/fail-before.json" "$out/fail-before-times.json" "$out/receipt"; do
  if [ -e "$earlier" ] || [ -L "$earlier" ]; then echo "$earlier is there already, from an earlier run. Give a folder without it."; exit 1; fi
done
mkdir -p "$out/logs" "$work" || { echo "The folders for the results and the work could not be made."; exit 1; }

arguments=()
checks=(mutants fail-before)
if [ -e "$configuration" ] || [ -L "$configuration" ]; then
  [ -f "$configuration" ] || { echo "The configuration is not a file: $configuration"; exit 1; }
  # One argument to a line end of its own kind: an argument can have any character in it but that one.
  # The checks, one to a line, go to a file of their own. Each rule is a test that ends Python with 1 and
  # says which, and not an assert, which Python leaves out when PYTHONOPTIMIZE is set; and -I keeps the
  # user's environment, site and the folder this is started in from what Python imports.
  python3 -I -c 'import json, sys
configuration = json.load(open(sys.argv[1]))
if not isinstance(configuration, dict):
    sys.exit("the configuration is not a JSON object")
given = configuration.get("testArguments", [])
if not (isinstance(given, list) and all(isinstance(one, str) and "\0" not in one for one in given)):
    sys.exit("testArguments is not a list of strings")
checks = configuration.get("checks", ["mutants", "fail-before"])
if not isinstance(checks, list):
    sys.exit("checks is not a list: name mutants, fail-before or both in a list, or leave checks out for both")
if not checks:
    sys.exit("checks is an empty list: name mutants, fail-before or both, or leave checks out for both")
for one in checks:
    if one not in ("mutants", "fail-before"):
        sys.exit("checks names %s, which is not a check: the checks are mutants and fail-before" % json.dumps(one))
    if checks.count(one) != 1:
        sys.exit("checks names %s twice" % one)
open(sys.argv[2], "w").write("".join(one + "\n" for one in checks))
sys.stdout.write("".join(one + "\0" for one in given))' "$configuration" "$work/checks" > "$work/arguments" 2> "$out/logs/configuration.log" \
    || { echo "The configuration could not be read: $(tail -1 "$out/logs/configuration.log")"; exit 1; }
  while IFS= read -r -d '' argument; do arguments+=("$argument"); done < "$work/arguments"
  checks=()
  while IFS= read -r check; do checks+=("$check"); done < "$work/checks"
fi
# The two run in this order, whatever order the configuration names them in.
runs() { case " ${checks[*]} " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }
if runs mutants && [ -z "$mutator" ]; then
  echo "mutants is among the checks, and no path of the mutation tool was given."
  exit 1
fi

# A check ends with status 0 if it gave a result and with 1 if it judged nothing: both leave an output.
# Any other status is a check that could not be run.
mutants=0 failBefore=0
if runs mutants; then
  "$telltale" mutants --base "$base" --tool "$mutator" --project "$project" --work "$work/mutants" --out "$out/mutants.json" \
    ${arguments[@]+-- "${arguments[@]}"} > "$out/logs/mutants.log" 2>&1
  mutants=$?
  echo "telltale mutants ended with status $mutants"
else
  echo "telltale mutants was not run: the configuration does not name it among the checks."
fi
if runs fail-before; then
  "$telltale" fail-before --base "$base" --project "$project" --work "$work/fail-before" --out "$out/fail-before.json" \
    --times "$out/fail-before-times.json" ${arguments[@]+-- "${arguments[@]}"} > "$out/logs/fail-before.log" 2>&1
  failBefore=$?
  echo "telltale fail-before ended with status $failBefore"
  # The receipt does not rest on the times, so the run goes on without them. It says so here, where it is
  # seen: the log that says why is kept only when the run fails.
  [ -s "$out/fail-before-times.json" ] || echo "telltale fail-before wrote no times: fail-before-times.json is not there or is empty. The receipt does not rest on them."
else
  echo "telltale fail-before was not run: the configuration does not name it among the checks."
fi

kept="in the logs the run keeps when it fails"
[ "$mutants" -le 1 ] || { echo "telltale mutants could not be run. Its log is mutants.log, $kept."; exit 1; }
[ "$failBefore" -le 1 ] || { echo "telltale fail-before could not be run. Its log is fail-before.log, $kept."; exit 1; }
outputs=()
for check in mutants fail-before; do
  runs "$check" || continue
  [ -s "$out/$check.json" ] || { echo "telltale $check wrote no output. Its log is $check.log, $kept."; exit 1; }
  outputs+=("--$check" "$out/$check.json")
done
"$telltale" receipt "${outputs[@]}" --out-dir "$out/receipt" > "$out/logs/receipt.log" 2>&1 \
  || { echo "The receipt could not be made. Its log is receipt.log, $kept."; exit 1; }
echo "The receipt is made."
