#!/bin/bash
# Posts a receipt's summary as a comment on a pull request, or changes the comment an earlier run left.
#
#   comment.sh <owner/repository> <pull request number> <receipt.md> <head commit> <commit the tool was built from>
#
# It needs `gh` and a token that can write to the pull request, in GH_TOKEN. A comment of an earlier run
# is known by its first line and by who wrote it: the account a workflow's token writes as, or the one
# named in TELLTALE_COMMENT_AUTHOR, for a run by hand. If earlier runs left more than one, the first is
# changed and the others are removed, so that one is left.
set -euo pipefail
repository=$1 number=$2 summary=$3 head=$4 tool=$5
author=${TELLTALE_COMMENT_AUTHOR:-github-actions[bot]}
marker='<!-- telltale-receipt -->'
body=$(mktemp)
{
  echo "$marker"
  cat "$summary"
  echo
  echo "<sub>Made by telltale for commit ${head:0:9}, with the tool as it is at ${tool:0:9} of the base branch. Each run changes this comment.</sub>"
} > "$body"

# Every comment of the pull request, as "id login" and whether it starts with the marker. Chosen here and
# not in the query, so that no name is put into the query's text.
listing=$(gh api "repos/$repository/issues/$number/comments" --paginate \
  --jq '.[] | "\(.id) \(.user.login) \(.body | startswith("<!-- telltale-receipt -->"))"')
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
rm -f "$body"
