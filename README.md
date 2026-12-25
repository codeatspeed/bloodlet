<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo.svg" alt="bloodlet" width="420">
  </picture>
</p>

<p align="center"><b>htop for AI coding agents.</b> See what each one is burning, live, and which is stuck in a loop.</p>

<p align="center"><a href="https://codeatspeed.github.io/bloodlet/">Website</a> · <a href="docs/guide.md">Guide</a> · <a href="docs/how-it-works.md">How it works</a> · <a href="https://www.npmjs.com/package/bloodlet">npm</a></p>

![OpenCode fails the same test again and again, and its session turns red as it burns $1.85 a minute](docs/demo.gif)

Bloodlet follows the logs that Claude Code, OpenCode, Codex CLI and Google Antigravity already write. There is nothing
to set up. It never sits between an agent and its provider, and it cannot write to an agent's files.

> [!WARNING]
> ⚠️ Built in pre-alpha Blood. Experimental, zero-proxy, read-only. Expect rough edges.

## Install

```sh
npm install -g bloodlet
```

For Linux, macOS 15 or later, and 64-bit Windows 10 or later. [Without Node.js](#without-nodejs), one script does it too.

```sh
bloodlet --demo  # a simulated runaway loop; reads none of your logs
bloodlet         # your own agents
```

## What it does

**Catches loops.** The same command failing three times, an edit and an error going round in circles, or a prompt cache
that stopped working. The session turns red, the terminal rings once, and you see what the loop has cost so far. The picture
above shows one. [The exact rules](#alerts)

**Knows how you pay.** It finds out for each agent whether you are on a subscription or an API key. A subscription shows how
much of its limits is used, by your provider's own figures. A key shows dollars.

![Meters for a Claude Max plan and a Codex plan, with the 5-hour and weekly limits as bars](docs/plans.png)

**Shows what is open now.** A new turn appears a moment after it is logged. Close a session and it
leaves the list; press `c` to see it again.

![A Claude Code session is closed and leaves the list, and c brings it back as closed](docs/close.gif)

**Shows subagents.** `t` puts them under the session that started them, each with its own cost.

![Pressing t lists the subagents of a session, and moving through them](docs/tree.gif)

**Marks its tab.** In terminals that know the open [status protocol](https://www.superlogical.com/rex/docs/build/program-status),
such as Rex and Tern, an alert also shows on Bloodlet's tab or pane, so you notice it from another one.

**Finds a session.** `/` filters by agent, project or model as you type.

![Filtering the list by typing part of a project's name](docs/filter.gif)

**Feeds your scripts.** `--once` prints everything as JSON, and `--json` keeps printing.

```sh
bloodlet --once | jq '.totals.billed_today_usd'
```

## Which agents

| | Tokens and cost | Plan and limits | Notices a closed session |
|---|---|---|---|
| Claude Code | yes | Pro, Max 5x and 20x, Team, Enterprise | yes |
| Codex CLI | yes | Plus and the Pro sizes | yes |
| OpenCode | yes | that it is a subscription, not which | yes |
| Antigravity | yes | no | yes |

## Keys

| Key | |
|---|---|
| `j` `k` | move through the sessions |
| `t` | tree: subagents under their session |
| `/` | filter |
| `s` | sort by burn, total, cache, turns or latest |
| `c` | show sessions that have closed |
| `a` | past alerts |
| `b` | the blood, on or off |
| `?` | all keys |
| `q` | quit |

The [guide](docs/guide.md) has the rest: every limit it shows, your own prices, and the JSON format.

## Alerts

| Alert | Status | Raised when |
| --- | --- | --- |
| `REPEAT_FAIL` | `LOOP!` | The same tool call fails 3 times within 5 turns |
| `THRASH` | `THRASH!` | The agent edits one file and hits the same error, 3 times over, within 10 turns |
| `CACHE_BLEED` | `CACHE BLEED!` | At least 3 turns cost over $0.50 in 2 minutes with under 20% of the prompt cached |

## Options

| Option | What it does |
| --- | --- |
| `--json` | Prints a JSON snapshot every 500 ms, one per line |
| `--once` | Prints one JSON snapshot and exits |
| `--demo` | Plays the simulated loop; works with `--json` too |
| `--no-gore` | Starts in monochrome, without the blood |
| `--silent` | Never rings the bell |
| `--tui` | Always draws in cells, even inside [Tern](https://docs.stencil.so/tern) |
| `--update-prices` | Fetches today's model prices with `curl` and exits. Nothing else uses the network |
| `--wsl-win` | Also reads the logs of Windows users under `/mnt/c/Users` |

## Next to other tools

Other tools read the same logs. Most of them answer "what did I spend?"; Bloodlet is for watching the agents that run now.

| | Report | Its memory | Live screen's memory | CPU at rest | Shows a new turn after |
| --- | --- | --- | --- | --- | --- |
| **bloodlet** | 150 ms | **10 MB** | **11 MB** | 2.1% | **0.2 s** |
| ccusage 20.1.4 | **48 ms** | 18 MB | no live screen | | |
| tokscale 4.27.2 | 95 ms | 44 MB | 46 MB | 2.0% | when you press `r` |
| splitrail 3.13.3 | 908 ms | 120 MB | 69 MB | **0.2%** | 1.4 s |
| claude-monitor 4.0.2 | 1.5 s | 46 MB | 207 MB | 12.1% | 3.2 s |
| toktrack 2.23.0 | 2.4 s | 22 MB | 22 MB | 1.4% | when you press `r` |
| codeburn 0.9.29 | 2.5 s | 313 MB | 341 MB | 18.8% | 60 s |

Measured on 2026-12-25 over 100 MB of generated logs, on a 6-CPU Linux server. The report is the best of five after a
first one, since some tools save what they have read. They don't all do the same work: Bloodlet reads the last 24 hours,
the others all of the history, and claude-monitor reads only Claude Code. For totals by day or month, use one of them: ccusage and
tokscale are faster at a report, and Bloodlet keeps no history. [How it was measured](https://github.com/codeatspeed/bloodlet/tree/main/bench).

## How far to trust it

- **Dollars are list prices times the tokens in the logs.** `~` marks what a subscription covers: it is what the tokens
  would cost by API, not a bill. Claude Code doesn't log every request, so its real bill was about 5% higher in the one
  session we compared.
- **Limits are as fresh as the provider's last report.** Between reports Bloodlet estimates, and says so with a `~`.
- **It sees this computer**, not your usage elsewhere.
- **It only looks.** It never pauses or kills an agent. A layer inside refuses every write, whichever library asks.
  Nothing is sent anywhere; only `--update-prices` uses the network, to fetch the price list from
  [models.dev](https://models.dev).

## Without Node.js

On Linux or macOS:

```sh
curl -fsSL https://codeatspeed.github.io/bloodlet/install.sh | sh
```

On Windows, in PowerShell:

```powershell
irm https://codeatspeed.github.io/bloodlet/install.ps1 | iex
```

The script ([sh](site/public/install.sh), [PowerShell](site/public/install.ps1)) downloads one file from the
[latest release](https://github.com/codeatspeed/bloodlet/releases/latest), compares its checksum, and puts it in
`~/.local/bin`, or `%LOCALAPPDATA%\Programs\bloodlet` on Windows. Agents that run inside WSL need the Linux version, in there.

## Layout

| | |
|---|---|
| `src/adapters/` | one file per agent, turning its logs into one kind of event |
| `src/tail.blood` | finds the logs and follows them |
| `src/open.blood`, `src/processes.blood` | tell a closed session from a quiet one |
| `src/engine.blood`, `src/detector.blood` | sessions, spend over time, and the three alerts |
| `src/readonly.blood` | the layer that refuses every write |
| `src/account.blood`, `src/quota.blood` | who pays for each agent, and how much of a plan is used |
| `src/pricing.blood`, `src/prices.blood` | prices checked by hand, and the list from [models.dev](https://models.dev) |
| `src/ui/` | the terminal view, the blood, status reports, and native views inside Tern |
| `src/snapshot.blood`, `src/demo.blood` | the JSON output, and the simulated loop |

## Development

Needs [Blood](https://github.com/anomalyco/blood) 0.0.22 and clang on `PATH`.

```sh
git clone https://github.com/codeatspeed/bloodlet && cd bloodlet
blood pkg fetch                                        # once, for the libraries it uses
blood check && blood test
BLOOD_CPU=generic blood build --release -o bloodlet
node --test npm/test.mjs                               # the npm launcher
scripts/prices.sh ./bloodlet                           # before a release: fresh prices
bench/bench.py ./bloodlet                              # speed and memory, against targets
scripts/gifs.py ./bloodlet                             # the pictures in this file
cd site && npm ci && npm run dev                       # the website
```

### Releasing

Set the version in `package.blood`, `src/main.blood`, `src/ui/tsp.blood` and `npm/package.json`; a test compares them.
Then push a tag:

```sh
git push origin main:try-release                       # a rehearsal: builds and tests all of it, publishes nothing
git tag v0.3.0 && git push origin main v0.3.0
```

[release.yml](.github/workflows/release.yml) builds all five binaries, installs the npm package on each platform and
tests it, makes the GitHub release, and puts the version on the website. Then it waits twice: for a yes on GitHub to
hand the package to npm, and for approval on npmjs.com. No npm token is stored anywhere.

## License

[MIT](LICENSE)
