#!/bin/bash
# Posts a receipt's summary as a comment on a pull request, or changes the comment an earlier run left.
#
#   comment.sh <owner/repository> <pull request number> <receipt.md> <head commit> <commit the tool was built from>
#
# It needs `gh` and a token that can write to the pull request, in GH_TOKEN. The comment of an earlier
# run is known by its first line and by who wrote it.
set -eu
repository=$1 number=$2 summary=$3 head=$4 tool=$5
marker='<!-- telltale-receipt -->'
body=$(mktemp)
{
  echo "$marker"
  cat "$summary"
  echo
  echo "<sub>Made by telltale for commit ${head:0:9}, with the tool as it is at ${tool:0:9} of the base branch. Each run changes this comment.</sub>"
} > "$body"

author=$(gh api user --jq .login 2>/dev/null || echo 'github-actions[bot]')
earlier=$(gh api "repos/$repository/issues/$number/comments" --paginate \
  --jq ".[] | select(.user.login == \"$author\" and (.body | startswith(\"$marker\"))) | .id" | head -1)
if [ -n "$earlier" ]; then
  gh api --method PATCH "repos/$repository/issues/comments/$earlier" -F body=@"$body" --jq '"Changed comment \(.id)"'
else
  gh api --method POST "repos/$repository/issues/$number/comments" -F body=@"$body" --jq '"Made comment \(.id)"'
fi
rm -f "$body"
