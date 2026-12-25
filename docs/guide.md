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

## The meters

Each agent on the machine gets a line at the top. Bloodlet works out who pays for it:

| Agent | On a subscription | On an API key |
| --- | --- | --- |
| Claude Code | `~/.claude.json` names a plan | an approved `ANTHROPIC_API_KEY`, a key helper, or a cloud provider in its settings |
| Codex CLI | `~/.codex/auth.json` says `chatgpt` | it says `apikey` |
| OpenCode | the provider signed in with `oauth` | it signed in with `api`, or its key is in the environment |
| Antigravity | never known | never known |

- **On a subscription** the bars show how much of the 5-hour and 7-day limits is used, as the provider last
  reported it to the agent. Between two reports Bloodlet moves the figure along by what was spent. With no
  report at all it says `quota unknown`.
- **On an API key** you see today's dollars and the burn per minute.
- **`unknown`** means the files don't say. Bloodlet doesn't guess.

`$1.20` is money billed to a key. `~$1.20` is covered by a subscription, or nobody says: it is what the tokens would
have cost at API prices. Only the first kind counts in `billed today`.

From the sign-in files it takes the plan and the type of sign-in. They also hold tokens and keys, which it
never keeps, shows or sends.

## Keys

| Key | What it does |
| --- | --- |
| `↑` `↓`, `j` `k` or the wheel | Select a session; `g` goes to the top |
| `/` or `F4` | Filter by agent, project, model or id; `Enter` keeps it, `Esc` clears it |
| `t` or `F5` | Tree: show the subagents under each session |
| `s` or `F6` | Sort by burn, total, cache, turns or latest |
| `a` | Show past alerts |
| `b` | Blood on or off |
| `?` or `F1` | Help |
| `q` or `F10` | Quit |

There is no key to kill an agent. Bloodlet only looks.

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
- **`*`** means some of the cost used a model with no known price, which counts as $0.
- **`?`** means the model is newer than the price list, so its family's price was used.
- **Quotas** are the provider's own percentages, as Claude Code and Codex save them on this machine. What was
  spent since the last one is an estimate, because providers do not publish their limits in tokens.
- **Tool Bloat**, the share of the prompt that came from tool output, is estimated from text length.
- **Usage elsewhere** is invisible. Bloodlet sees this machine, not your account.

## Prices

A price list is built in, so nothing is fetched when Bloodlet starts. It comes from
[models.dev](https://models.dev), the list OpenCode uses, cut down to what the makers of the models charge
themselves. A job renews it every week, and each release carries the latest.

For a price that is newer than your release:

```sh
bloodlet --update-prices
```

This runs `curl` once and saves the list in `~/.config/bloodlet/prices.txt`. It is the only thing here that uses the
network or writes a file.

To set prices yourself, write `~/.config/bloodlet/pricing.json`. Prices are in dollars per million tokens, and a name also covers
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

`agents` has the meters: `billing` is `subscription`, `api_key` or `unknown`, `amounts` says whether its dollars are
`billed` or `at_api_prices`, and `quota` is `null` when no provider reported one. `sessions` have their tokens,
cost, status, live alerts and subagents. `loading` is `true` until the first read of your logs is done.

`schema` is 2 since version 0.2. `totals.billed_today_usd` replaced the old total, which added up money and
subscriptions.

## Inside Tern

In the [Tern](https://docs.stencil.so/tern) terminal, Bloodlet draws native tables, cards and buttons instead
of characters. It asks the terminal once at the start and waits at most 50 ms for an answer, or a second when
the terminal says it is Tern. Terminals it knows are not asked, and `--tui` skips the question.
