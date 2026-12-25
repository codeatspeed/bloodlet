# bloodlet

See what your AI coding agents are burning, live, and catch the one that is stuck in a loop.

⚠️ Built in pre-alpha Blood. Experimental, zero-proxy, read-only.

![The demo: OpenCode bleeding $1.85 a minute in a REPEAT_FAIL loop](assets/demo.png)

Bloodlet follows the logs that Claude Code, OpenCode, Codex CLI and Google Antigravity already write.
It never sits between an agent and its provider, never writes to an agent's files, and makes no
network requests.

```sh
bloodlet --demo      # 15 seconds of a simulated runaway loop; reads none of your logs
bloodlet             # the real thing, in dollars
bloodlet --plan max  # the same as a share of a subscription
```

## Install

```sh
npm install -g bloodlet
```

Not published yet, and only the Linux x86-64 binary has been built and run so far. To build it from source with [Blood](https://github.com/anomalyco/blood) 0.0.20:

```sh
BLOOD_CPU=generic blood build --release -o bloodlet
```

## Options

| Option | What it does |
| --- | --- |
| `--plan pro\|max\|ultra` | Shows a subscription's 5-hour and 7-day quota instead of dollars |
| `--json` | Prints a JSON snapshot every 500 ms, one per line |
| `--once` | Prints one JSON snapshot and exits |
| `--demo` | Plays the simulated loop; works with `--json` too |
| `--no-gore` | Starts in monochrome, without the blood |
| `--silent` | Never rings the bell |
| `--tui` | Always draws in cells, even inside [Tern](https://docs.stencil.so/tern) |
| `--wsl-win` | Also reads the logs of Windows users under `/mnt/c/Users` |

Keys: `↑` `↓` select a session, `s` sort, `p` plan, `a` alerts, `b` blood, `q` quit.

## What it reads

| Agent | Where |
| --- | --- |
| Claude Code | `~/.claude/projects/**/*.jsonl`, subagents included |
| OpenCode | `~/.local/share/opencode/opencode.db`, opened read-only |
| Codex CLI | `~/.codex/sessions/**/rollout-*.jsonl` |
| Antigravity | `~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript.jsonl` |

Agents you don't have are skipped. Only sessions touched in the last 24 hours are read, or 7 days with `--plan`,
which needs them for the weekly quota.

## Alerts

| Alert | Status | Raised when |
| --- | --- | --- |
| `REPEAT_FAIL` | `LOOP!` | The same tool call fails 3 times within 5 turns |
| `THRASH` | `THRASH!` | The agent edits one file and hits the same error 3 times over, within 10 turns |
| `CACHE_BLEED` | `CACHE BLEED!` | At least 3 turns cost over $0.50 in 2 minutes with under 20% of the prompt cached |

Each alert shows what the loop has cost since it began, and rings the terminal bell once.

## How far to trust the numbers

- **Dollars** are list prices times the tokens in the logs. Claude Code doesn't log its compaction and
  background requests, so its real bill is higher: about 5% in the one session compared.
- **`*` before a cost** means some of it used a model with no known price, which counts as $0.
- **`~` before a cost** means the model is newer than the price table, so its family's price was used. In
  plan mode every cost reads `~$14.82 eq`: API-equivalent dollars, not money you were charged.
- **Quotas are estimates.** Providers don't publish their limits in tokens. When an agent has saved its
  provider's own percentage on this machine, Bloodlet uses that instead.
- **Tool Bloat**, the share of the prompt that came from tool output, is estimated from text length.

## Prices

To change a price or a plan's allowance, write `~/.config/bloodlet/pricing.json`. Model prices are in
dollars per million tokens, and a name also covers every model that starts with it.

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

## Development

```sh
blood check && blood test
scripts/build-npm.sh linux-x64   # a static binary in npm/linux-x64/bin
```

The engine in `src/` knows nothing about drawing. The adapters in `src/adapters/` turn logs into one event
type, and `src/ui/` draws the result in cells or as Tern's native tables and cards.
