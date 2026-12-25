# Guide

## Install

With Node.js, on Linux, macOS or Windows:

```sh
npm install -g bloodlet
```

The binaries are inside the package, and it has no install script and no dependencies. To uninstall, run
`npm uninstall -g bloodlet`.

Without Node.js, on Linux or macOS:

```sh
curl -fsSL https://codeatspeed.github.io/bloodlet/install.sh | sh
```

This puts one file in `~/.local/bin`. To uninstall, delete it. Set `BLOODLET_DIR` to put it elsewhere, or
`BLOODLET_VERSION` to choose a release.

Without Node.js, on Windows, in PowerShell:

```powershell
irm https://codeatspeed.github.io/bloodlet/install.ps1 | iex
```

This puts one file in `%LOCALAPPDATA%\Programs\bloodlet`, and prints the command that adds it to your `PATH`.
In this guide `~` is your user folder, such as `C:\Users\you`. If your agents run inside WSL, use the Linux
version there.

To build it yourself you need [Blood](https://github.com/anomalyco/blood) 0.0.22 and clang:

```sh
git clone https://github.com/codeatspeed/bloodlet && cd bloodlet
blood pkg fetch
BLOOD_CPU=generic blood build --release -o bloodlet
```

On Windows it also needs the Visual Studio C++ build tools. Without `BLOOD_CPU=generic` the binary needs a processor with AVX2.

## First run

Start with `bloodlet --demo`. It plays a simulated loop and reads none of your logs. Then run `bloodlet`
next to your agents, in a terminal of its own.

It shows sessions touched in the last 24 hours. A session's status is `running` while it is busy and `idle`
after two quiet minutes, until an alert replaces it.

Close a session and it leaves the list one to three seconds later. `c` brings closed ones back, and what they spent
stays in the meters. Claude Code notes which sessions are open. For the others Bloodlet matches sessions with
the `opencode`, `codex` and `agy` processes in the same folder. That leaves some cases it can't tell:

- An old session you reopen from inside one of these shows up again with its next message.
- After you switch to another session in the same window, the previous one leaves when it has been quiet for two minutes.
- While a desktop app, or a server you started yourself (`opencode serve`), runs, any session may be open in it, so
  quiet ones stay and say `idle`.
- Windows doesn't say which folder a program runs in. With several windows open, the sessions used last count as open.
- With `--wsl-win`, OpenCode and Antigravity sessions stay listed: programs on the Windows side can't be seen from WSL.

## The meters

Each agent on the machine gets a line at the top. Bloodlet works out who pays for it:

| Agent | On a subscription | On an API key |
| --- | --- | --- |
| Claude Code | `~/.claude.json` names a plan | an approved `ANTHROPIC_API_KEY`, a key helper, or a cloud provider in its settings |
| Codex CLI | `~/.codex/auth.json` says `chatgpt` | it says `apikey` |
| OpenCode | the provider signed in with `oauth` | it signed in with a key, or its key is in the environment |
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

### Which plan, and how full

The percentage is the provider's own, and it is already a share of **your** plan: 40% is 40% whether you pay
$20 or $200 a month. Bloodlet doesn't need to know the size of a plan to show it. The size is a label, read from
the same local files:

| Agent | What it says there | Shown as |
| --- | --- | --- |
| Claude Code | Pro | `pro` |
| | Max, with its multiple | `max 5x`, `max 20x` |
| | Team or Enterprise, with the multiple of your seat if it has one | `team`, `team 5x`, `enterprise` |
| Codex CLI | `plus` | `plus` |
| | `prolite`, `pro`, `promax` | `pro 100`, `pro 200`, `pro 500`, as Codex itself names them |
| | anything else, such as `free`, `go` or `business` | the same word |

A plan newer than your release keeps the name its provider gave it, and its percentages are still right.

- **Between two reports** the figure is an estimate. Once a report says at least 5%, Bloodlet divides what you
  spent by it to learn what a percent costs on your plan. Before that it starts from a guess for the plan's
  size, which you can [set yourself](#prices).
- **`as of 3h ago`** means the last report is over an hour old. A new one comes when you
  use the agent. Bloodlet never asks the provider itself.
- **`one model 82%`** means a weekly limit on a single model is fuller than your overall one, and will run
  out first.
- **Usage elsewhere**, on another computer or in the browser, is missing until the next report counts it.
- **OpenCode** saves that you signed in with a subscription, but not which one or how full it is, so it says
  `quota unknown`. Antigravity saves neither.

## Keys

| Key | What it does |
| --- | --- |
| `↑` `↓`, `j` `k` or the wheel | Select a session; `g` goes to the top |
| `/` or `F4` | Filter by agent, project, model or id; `Enter` keeps it, `Esc` clears it |
| `t` or `F5` | Tree: show the subagents under each session |
| `s` or `F6` | Sort by burn, total, cache, turns or latest |
| `c` | Show or hide sessions that have closed |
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
`billed` or `at_api_prices`, and `quota` is `null` when no provider reported one. In it, `seven_day_model` is the
fullest weekly limit on a single model, if there is one, and `reported_at_ms` is when the provider last spoke. `sessions` have their tokens,
cost, status (`running`, `idle`, `closed` or an alert), live alerts and subagents. Closed ones are included. `loading` is `true` until the first read of your logs is done.

`schema` is 2 since version 0.2. `totals.billed_today_usd` replaced the old total, which added up money and
subscriptions.

## In your terminal's tabs

While a session has an alert, Bloodlet tells the terminal so, and says when it is over. Terminals that know the
open [Program Status Protocol](https://www.superlogical.com/rex/docs/build/program-status) (OSC 7501) can then mark
the tab or pane Bloodlet is in, so you see it from another one. Rex and Tern do; others ignore it. There is nothing to
set up. The report names the alert, the agent and the project, and stays in your terminal. `--silent` only turns off
the bell. Inside tmux, screen or Zellij the report may not get through.

## Inside Tern

In the [Tern](https://docs.stencil.so/tern) terminal, Bloodlet draws native tables, cards and buttons instead
of characters. It asks the terminal once at the start and waits at most 50 ms for an answer, or a second when
the terminal says it is Tern. Terminals it knows are not asked, and `--tui` skips the question.
