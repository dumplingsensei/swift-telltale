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

- A sub-agent commits its task on the task's branch, on this machine,
  and stops there. The review, the push, the pull request and anything
  else on GitHub stay with the main session.
- No two sub-agents that build run at once.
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
is fixed or needs no change. This file takes that to cover the commit
on the task's branch too, since the review reads a commit; nothing is
committed to the default branch that way. Everything else that
`AGENTS.md` leaves to the owner still waits for the owner's word, and
so do merging and anything sent to another project.

## Memory and private notes

What the owner has said about how to work, and where a private thing is
kept, goes in Claude Code's memory for this project, on this machine,
and not in a committed file. `CLAUDE.local.md`, if there is one, is not
committed either.
