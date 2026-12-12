@AGENTS.md

# Claude Code in this repository

The line above takes in `AGENTS.md`, which holds the rules, the layout
and the commands for every agent. This file adds only how Claude Code's
own features are used here. A rule that another agent is to keep too
goes in `AGENTS.md`.

## Sub-agents: one session decides, others do

The main session orchestrates. It reads what is asked, splits it into
tasks, writes each task's brief, makes the decisions about design, and
checks what comes back. It writes no code and runs no test suite itself.

Each task goes to its own sub-agent: the `Agent` tool with
`model: "opus"`, in the foreground. The brief names the files to read,
what is to be built, what decides that it is done, and where to stop.

- A sub-agent stops at a commit on this machine. The review, the push,
  the pull request and anything else on GitHub stay with the main
  session.
- Sub-agents that build run one after another, since only one build
  runs at a time (`AGENTS.md`).
- What a sub-agent reports is checked against the files and the
  commands' output before it is passed on to the owner.

## Review before a pull request

A change gets one review by Codex, at high reasoning effort, in its own
worktree of the committed branch, before it is pushed.

- The brief gives what the change is for, what decides that it is right,
  and the range of commits. It does not give this session's reasons for
  thinking the change is right.
- The reviewer fixes nothing, commits nothing and pushes nothing, and
  leaves its worktree as it found it.
- Afterwards: see that its worktree is clean and on the reviewed commit
  and that this checkout and the remote are as they were, remove the
  worktree and its branch, and check each finding against the code
  before acting on it.

`AGENTS.md` says to commit and push only when the owner asks. The owner
has since said that a branch may be pushed and its pull request opened
without asking, once at least one such review has run and each finding
is fixed or needs no change. Merging, changing a repository's settings
or visibility, and anything sent to another project still wait for the
owner's word.

## Memory and private notes

What the owner has said about how to work, and where a private thing is
kept, goes in Claude Code's memory for this project, on this machine,
and not in a committed file. `CLAUDE.local.md`, if there is one, is not
committed either.
