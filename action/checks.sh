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
# TELLTALE_DEADLINE, in the environment, is the time by which the checks are to have ended, in whole seconds
# since 1970. fail-before runs first, since the time of the other grows with the change, and each check is
# given as its time limit what is left when it starts. Without it no check has a limit.
#
# It writes fail-before.json, fail-before-times.json and mutants.json for the checks that run, and the
# receipt, made of their outputs, in receipt/.
#
# It ends with status 0 whatever the checks find, and where one ran out of time or had none left, which the
# receipt then says. It ends with 1 if the checks could not be run: a check was used wrongly or wrote no
# output, the receipt could not be made, the configuration could not be read or names the checks wrongly,
# TELLTALE_DEADLINE is no such number, or an earlier run's results are in the way. It says which.
#
# What the checks print goes to files in <out folder>/logs, and not to standard output: a runner would take
# a line of it for a command. However it ends, it copies there what the checks wrote in the work folder of
# their commands: in logs/fail-before, each run of the tests and the test runner's reports of it, in which
# the tests that failed are named; in logs/mutants, the run of the unchanged project's tests, and for each
# attempt the mutation tool's list and its run, with the log of each change it tried in changes/. Of those it
# keeps 500 files at most, the last 5 MB of each and 100 MB in all, and says so where that is not all of them.
set -u
telltale=$1 mutator=$2 project=$3 base=$4 configuration=$5 out=$6 work=$7

# A result that is there already would be taken for this run's if a check then wrote none.
for earlier in "$out/mutants.json" "$out/fail-before.json" "$out/fail-before-times.json" "$out/receipt"; do
  if [ -e "$earlier" ] || [ -L "$earlier" ]; then echo "$earlier is there already, from an earlier run. Give a folder without it."; exit 1; fi
done
mkdir -p "$out/logs" "$work" || { echo "The folders for the results and the work could not be made."; exit 1; }

# The most that is kept of the logs in the work folder: how many files, how many bytes of the end of each, and how
# many bytes in all. The three numbers are a choice, and follow from nothing measured.
most_files=500
most_of_a_file=5000000
most_in_all=100000000
# How many files there are, how many of them were to be kept, how many are whole and cut, and their bytes.
found=0 taken=0 whole=0 cut=0 bytes=0

# Copies the files given into a folder: those that are there and are files, and no link. A name can hold what
# an upload of artifacts does not take, as a file of the project's has it, and that is written as "_". A name
# that is taken gets a number, so that no file is written over another. A file that is left out is counted and
# starts no process, since there can be any number of them: so the last files are left out as soon as less is
# left of the bytes than one of them may take, and their sizes are not looked at.
keep() {
  local folder=$1 file name to number size
  shift
  for file in "$@"; do
    { [ -f "$file" ] && [ ! -L "$file" ]; } || continue
    found=$((found + 1))
    { [ "$taken" -lt "$most_files" ] && [ $((bytes + most_of_a_file)) -le "$most_in_all" ]; } || continue
    taken=$((taken + 1))
    [ -d "$folder" ] || mkdir -p "$folder" || continue
    name=${file##*/}
    name=${name//[\":<>|*?$'\r\n'\\]/_}
    to=$folder/$name
    number=2
    while [ -e "$to" ]; do
      to=$folder/$number-$name
      number=$((number + 1))
    done
    if ! { size=$(wc -c < "$file") && tail -c "$most_of_a_file" < "$file" > "$to"; }; then
      rm -f "$to"
      continue
    fi
    if [ "$size" -gt "$most_of_a_file" ]; then
      cut=$((cut + 1)) size=$most_of_a_file
    else
      whole=$((whole + 1))
    fi
    bytes=$((bytes + size))
  done
}
# The logs the checks left in the work folder, each by its place there: beside them are the clones and the
# builds, which are not kept, and a clone can hold files of the same names.
copy_logs() {
  local name attempt left
  keep "$out/logs/fail-before" "$work/fail-before"/*.log "$work/fail-before"/*.err "$work/fail-before"/*.xml
  keep "$out/logs/mutants" "$work/mutants"/*.log "$work/mutants"/*.err
  # The mutation tool keeps its logs in a folder named after the clone's, which has the project's name.
  name=$(basename "$(cd "$project" 2> /dev/null && pwd -P)")
  for attempt in "$work/mutants"/attempt-* "$work/mutants/list-of-other-lines"; do
    # An attempt's folder has a number behind the word, and no other is one.
    case ${attempt##*/} in attempt- | attempt-*[!0123456789]*) continue ;; esac
    keep "$out/logs/mutants/${attempt##*/}" "$attempt/plan.log" "$attempt/run.log"
    keep "$out/logs/mutants/${attempt##*/}/changes" "$attempt/${name}_muter_logs"/*/*
  done
  left=$((found - whole - cut))
  [ $((cut + left)) -gt 0 ] || return 0
  echo "Not all logs are kept: of the $found $([ "$found" -eq 1 ] && echo file || echo files), $whole $(are "$whole") whole," \
    "$cut $(are "$cut") cut to $([ "$cut" -eq 1 ] && echo its || echo their) last $((most_of_a_file / 1000000)) MB and" \
    "$left $(are "$left") left out."
}
are() { [ "$1" -eq 1 ] && echo is || echo are; }
# What the copying has to say of a file can name it, and a name can hold anything, so it goes to a file and is not
# printed. It is of the files that were to be kept alone, so it has an end. However the copying goes, in a shell of
# its own, the status stays what it was.
keep_logs() {
  local status=$? said=$out/logs/copying.log
  (copy_logs) 2> "$said"
  [ -s "$said" ] || rm -f "$said"
  exit "$status"
}
trap keep_logs EXIT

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
# The two run in the order they have below, whatever order the configuration names them in.
runs() { case " ${checks[*]} " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }
if runs mutants && [ -z "$mutator" ]; then
  echo "mutants is among the checks, and no path of the mutation tool was given."
  exit 1
fi

if [ -n "${TELLTALE_DEADLINE+set}" ] && ! [[ $TELLTALE_DEADLINE =~ ^[0-9]{1,12}$ ]]; then
  echo "TELLTALE_DEADLINE is not a whole number of seconds since 1970."
  exit 1
fi
# Sets `limit` to the arguments that give the check named the time that is left, and says what it is given.
limit=()
give_time() {
  [ -n "${TELLTALE_DEADLINE+set}" ] || { echo "telltale $1 is given no time limit."; return; }
  # In base ten, whatever noughts it begins with.
  local left=$((10#$TELLTALE_DEADLINE - $(date +%s)))
  [ "$left" -ge 0 ] || left=0
  limit=(--time-limit "$left")
  echo "telltale $1 is given a time limit of $left s, which is what is left until the deadline."
}

# A check ends with status 0 if it gave a result and with 1 if it judged nothing, as when its time ran out:
# both leave an output. Any other status is a check that could not be run.
mutants=0 failBefore=0
if runs fail-before; then
  give_time fail-before
  "$telltale" fail-before --base "$base" --project "$project" --work "$work/fail-before" --out "$out/fail-before.json" \
    --times "$out/fail-before-times.json" ${limit[@]+"${limit[@]}"} ${arguments[@]+-- "${arguments[@]}"} \
    > "$out/logs/fail-before.log" 2>&1
  failBefore=$?
  echo "telltale fail-before ended with status $failBefore"
  # The receipt does not rest on the times, so the run goes on without them. It says so here, where it is
  # seen: the log says why.
  [ -s "$out/fail-before-times.json" ] || echo "telltale fail-before wrote no times: fail-before-times.json is not there or is empty. The receipt does not rest on them."
else
  echo "telltale fail-before was not run: the configuration does not name it among the checks."
fi
if runs mutants; then
  give_time mutants
  "$telltale" mutants --base "$base" --tool "$mutator" --project "$project" --work "$work/mutants" --out "$out/mutants.json" \
    ${limit[@]+"${limit[@]}"} ${arguments[@]+-- "${arguments[@]}"} > "$out/logs/mutants.log" 2>&1
  mutants=$?
  echo "telltale mutants ended with status $mutants"
else
  echo "telltale mutants was not run: the configuration does not name it among the checks."
fi

kept="in the logs the run keeps"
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
