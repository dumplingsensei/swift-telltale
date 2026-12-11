#!/bin/bash
# Posts a receipt's summary as a comment on a pull request, or changes the comment an earlier run left.
#
#   comment.sh <owner/repository> <pull request number> <receipt.md> <head commit> <commit the tool was built from> [<where that commit is>]
#
# <where that commit is> ends the comment's last line after the tool's commit, as "of owner/repository"
# for a repository that calls telltale's workflow. It is "of the base branch" if not given.
# It needs `gh` and a token that can write to the pull request, in GH_TOKEN. A comment of an earlier run
# is known by its first line and by who wrote it: the account a workflow's token writes as, or the one
# named in TELLTALE_COMMENT_AUTHOR, for a run by hand. If earlier runs left more than one, the first is
# changed and the others are removed, so that one is left. A summary that is longer than GitHub takes
# for a comment is cut, and says so.
set -euo pipefail
repository=$1 number=$2 summary=$3 head=$4 tool=$5 where=${6:-of the base branch}
author=${TELLTALE_COMMENT_AUTHOR:-github-actions[bot]}
marker='<!-- telltale-receipt -->'
body=$(mktemp)
trap 'rm -f "$body"' EXIT
{
  echo "$marker"
  # GitHub takes 65536 characters for a comment. A summary over that is cut at the end of a line.
  if [ "$(wc -c < "$summary")" -gt 60000 ]; then
    awk '{ size += length($0) + 1; if (size > 60000) exit; print }' "$summary"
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
