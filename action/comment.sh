#!/bin/bash
# Posts a receipt's summary as a comment on a pull request, or changes the comment an earlier run left.
#
#   comment.sh <owner/repository> <pull request number> <receipt.md> <head commit> <commit the tool was built from> [<where that commit is> [<note>]]
#
# <where that commit is> ends the comment's last line after the tool's commit, as "of owner/repository"
# for a repository that calls telltale's workflow. It is "of the base branch" if not given.
# <note> is a file whose text is put right after the comment's first line, with a blank line after it:
# what a comment made for a pull request from a fork says of where it is from. Without it the comment is
# what it was before there was a note.
# It needs `gh` and a token that can write to the pull request, in GH_TOKEN. A comment of an earlier run
# is known by its first line and by who wrote it: the account a workflow's token writes as, or the one
# named in TELLTALE_COMMENT_AUTHOR, for a run by hand. If earlier runs left more than one, the first is
# changed and the others are removed, so that one is left. A summary that is longer than GitHub takes
# for a comment is cut, and says so.
set -euo pipefail
repository=$1 number=$2 summary=$3 head=$4 tool=$5 where=${6:-of the base branch} note=${7:-}
author=${TELLTALE_COMMENT_AUTHOR:-github-actions[bot]}
marker='<!-- telltale-receipt -->'
body=$(mktemp)
trap 'rm -f "$body"' EXIT
# GitHub takes 65536 characters for a comment. A summary over what is left for it is cut at the end of a
# line: 60000 bytes, less the note's, leaves room for the first line, the last and the note.
limit=60000
if [ -n "$note" ]; then
  limit=$((60000 - $(wc -c < "$note")))
  [ "$limit" -gt 0 ] || { echo "The note leaves no room for the summary: $note"; exit 1; }
fi
{
  echo "$marker"
  if [ -n "$note" ]; then
    printf '%s\n\n' "$(cat "$note")"
  fi
  if [ "$(wc -c < "$summary")" -gt "$limit" ]; then
    awk -v limit="$limit" '{ size += length($0) + 1; if (size > limit) exit; print }' "$summary"
    printf '\n(The summary is cut here. The whole of it is in the artifact of the run.)\n'
  else
    cat "$summary"
  fi
  echo
  echo "<sub>Made by telltale for commit ${head:0:9}, with the tool as it is at ${tool:0:9} $where. Each run changes this comment.</sub>"
} > "$body"

# Every comment of the pull request, as "id login" and whether it starts with the marker. Chosen here and
# not in the query, so that no name is put into the query's text.
listing=$(gh api "repos/$repository/issues/$number/comments" --paginate \
  --jq '.[] | "\(.id) \(.user.login) \(.body | startswith("<!-- telltale-receipt -->\n"))"')
earlier=()
while read -r id login marked; do
  if [ "$login" = "$author" ] && [ "$marked" = "true" ]; then earlier+=("$id"); fi
done <<< "$listing"

if [ "${#earlier[@]}" -eq 0 ]; then
  gh api --method POST "repos/$repository/issues/$number/comments" -F body=@"$body" --jq '"Made comment \(.id)"'
else
  gh api --method PATCH "repos/$repository/issues/comments/${earlier[0]}" -F body=@"$body" --jq '"Changed comment \(.id)"'
  for extra in "${earlier[@]:1}"; do
    gh api --method DELETE "repos/$repository/issues/comments/$extra"
    echo "Removed comment $extra, which an earlier run should not have made"
  done
fi
