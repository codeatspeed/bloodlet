# How it works

Bloodlet is about 5,000 lines of [Blood](https://github.com/anomalyco/blood). It turns four kinds of log into one
kind of event, adds them up, and draws the result.

## No proxy

Some cost trackers put themselves between an agent and its provider and count what passes. That means
trusting them with your keys and your code, and when they stop, so does your agent.

Coding agents already write down every turn: the model, the tokens, each tool call and how it went. Bloodlet
reads that. If it crashes, your agents don't notice.

## Following the logs

At the start it lists the log files changed in the last 24 hours and reads them in small pieces, drawing as it
goes. From then on it remembers how far it got in each file and reads only what was added. Half a line
waits for its other half.

OpenCode keeps a SQLite database instead, with other tables since version 2; Bloodlet reads both kinds. Bloodlet looks at the count of commits that SQLite keeps beside it, opens
the database read-only when that moves, reads the new rows and closes it again. The files' sizes and times alone are no proof: the
log is reused without growing, and a time can lag while a file is open.

Claude Code and Codex also keep a small file for each open session and remove it at the end: `~/.claude/sessions` and
`~/.codex/thread-writer-locks`. Bloodlet looks there once a second to tell a closed session from a quiet one. It
reads Claude Code's `.json` files, for the session's id and process, and only the names of Codex's files.
On Linux it also checks that the process is still there, in case Claude Code crashed. A Codex file counts only while
some Codex is running, since a crash leaves its file behind.

OpenCode and Antigravity keep no such file, and newer versions of Codex have a background server that holds on to its
files after you quit. For these Bloodlet asks the system which programs are running: through
`/proc` on Linux, and through system calls on macOS and Windows. It takes the name, arguments, folder and start time of
programs called `opencode`, `codex` or `agy`, and of no others more than the name. A process is matched with the last
session used in its folder since it started. The background servers that OpenCode 2, Codex and Antigravity leave running
after you quit are not counted. No process is started, signalled or attached to.

## Read-only, enforced

Everything runs on top of a layer that refuses to create, change, rename, remove or lock a file, no matter which
library asks. Only `--update-prices` runs without it, to save its own list.

SQLite's readers normally take locks and note their place in a shared index next to the database. That is a write,
so Bloodlet does without: it reads the database and its write-ahead log directly. In return it has to check that OpenCode
did not tidy up in the meantime. If it did, Bloodlet reads again, and messages it has already counted don't
count twice.

Version 0.1.0 did not have this layer. When OpenCode was not running, the SQLite library could rebuild that shared
index, the `-shm` file. SQLite rebuilds it by itself whenever it needs to, and the data was never touched.

## Counting once

Claude Code writes one line per block of an answer, and repeats the whole answer's token count on each.
It also copies old lines into resumed sessions. Adding up the lines would bill you several times, so each message
id is counted once, with its latest figures.

Codex can report the same turn twice, so a report whose running total has not moved is skipped. Subagents belong to the session that started them,
but each is watched for loops on its own.

## Three rules

No model judges your agent. An alert is arithmetic over the last few turns.

- **Repeat fail.** The same tool with the same input fails three times within five turns. It clears when the call
  succeeds, or when five turns pass without another failure.
- **Thrash.** An edit to one file, then a command that fails with the same error, three times over. Error
  messages are compared without their numbers. Reading other files in between does not break the
  pattern. Editing a different file or getting a different error does.
- **Cache bleed.** More than $0.50 in two minutes while under 20% of the prompt came from the cache. It needs
  three turns, because a new session has nothing cached yet.

The cost of a loop is the cost of every turn since its first failure.

## The blood

The blood is drawn only in empty cells, with a cell of space around every word. It may darken the ground
behind text but never touches a letter, and a test checks that at four screen sizes. More burn means more
blood. `b` turns it off.
