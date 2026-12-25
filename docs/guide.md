# Guide

## Install

```sh
curl -fsSL https://codeatspeed.github.io/bloodlet/install.sh | sh
```

This puts one file in `~/.local/bin`. To uninstall, delete it. Set `BLOODLET_DIR` to put it elsewhere, or
`BLOODLET_VERSION` to choose a release.

To build it yourself you need [Blood](https://github.com/anomalyco/blood) 0.0.20 and clang:

```sh
git clone https://github.com/codeatspeed/bloodlet && cd bloodlet
blood pkg fetch
BLOOD_CPU=generic blood build --release -o bloodlet
```

Without `BLOOD_CPU=generic` the binary needs a processor with AVX2.

## First run

Start with `bloodlet --demo`. It plays a simulated loop and reads none of your logs. Then run `bloodlet`
next to your agents, in a terminal of its own.

It shows sessions touched in the last 24 hours. A session's status is `running` while it is busy and `idle`
after two quiet minutes, until an alert replaces it.

## Keys

| Key | What it does |
| --- | --- |
| `↑` `↓` or `j` `k` | Select a session |
| `s` | Sort by burn, total, cache, turns or most recent |
| `a` | Show past alerts |
| `p` | Switch between dollars and the three plans |
| `b` | Blood on or off |
| `q` | Quit |

## Plan mode

On a subscription, dollars are not what runs out. `bloodlet --plan max` shows how much of the 5-hour window
and the 7-day quota is gone. Use `pro`, `max` or `ultra`.

Costs then read `~$14.82 eq`: what the tokens would have cost at API prices, not money you were charged.
This mode reads 7 days of logs, so it takes a moment longer to start.

## Which agents

| Agent | Where it looks |
| --- | --- |
| Claude Code | `~/.claude/projects`, subagents included, or `$CLAUDE_CONFIG_DIR/projects` |
| OpenCode | `~/.local/share/opencode/opencode.db`, or `$OPENCODE_DB` |
| Codex CLI | `~/.codex/sessions`, or `$CODEX_HOME/sessions` |
| Antigravity | `~/.gemini/antigravity-cli` and three other usual places, or `$ANTIGRAVITY_HOME` |

Agents you don't have are skipped. In WSL, `--wsl-win` adds the same places for every Windows user.

## How far to trust the numbers

- **Dollars** are list prices times the tokens in the logs. Claude Code does not log its compaction and
  background requests, so its real bill is higher: about 5% in the one session we compared.
- **`*` before a cost** means some of it used a model with no known price, which counts as $0.
- **`~` before a cost** means the model is newer than the price table, so its family's price was used.
- **Quotas are estimates.** Providers do not publish their limits in tokens. When Claude Code or Codex has
  saved its provider's own percentage on this machine, Bloodlet uses that instead.
- **Tool Bloat**, the share of the prompt that came from tool output, is estimated from text length.
- **Usage elsewhere** is invisible. Bloodlet sees this machine, not your account.

## Your own prices

Write `~/.config/bloodlet/pricing.json`. Prices are in dollars per million tokens, and a name also covers
every model that starts with it. Give at least `input` and `output`: without them that part counts as free.
Cache prices you leave out follow from `input`. Models and plans you don't name keep their built-in values.

```json
{
  "models": {
    "claude-opus-5-6": { "input": 4, "output": 20, "cache_read": 0.2, "cache_write": 5 }
  },
  "plans": {
    "max": { "five_hour_usd": 50, "week_usd": 400 }
  }
}
```

## Scripts

`bloodlet --json` prints a snapshot every 500 ms, one per line, and `--once` prints one and exits. This lists
the sessions stuck in a loop right now:

```sh
bloodlet --once | jq -r '.sessions[] | select(.alerts != []) | "\(.agent) \(.project) $\(.alerts[0].wasted_usd)"'
```

`totals` has the figures of the top bar, `quota` is `null` unless you pass `--plan`, and each session has its
tokens, cost, status and live alerts. `loading` is `true` until the first read of your logs is done.

## Inside Tern

In the [Tern](https://docs.stencil.so/tern) terminal, Bloodlet draws native tables, cards and buttons instead
of characters. It asks the terminal once at the start and waits at most 50 ms for an answer, or a second when
the terminal says it is Tern. `--tui` skips the question.
