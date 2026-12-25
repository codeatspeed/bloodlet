<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
  <img src="assets/logo.svg" alt="bloodlet" width="376">
</picture>

*⚠️ Built in pre-alpha Blood. Experimental, zero-proxy, read-only.*

**htop for AI coding agents.** See what each one is burning, live, and catch the one that is stuck in a loop.

Bloodlet follows the logs that Claude Code, OpenCode, Codex CLI and Google Antigravity already write.
There is nothing to set up: it finds the agents on your machine, and whether each runs on a subscription or
an API key. It never sits between an agent and its provider, and it cannot write to an agent's files.

![The demo: a meter for each agent, and OpenCode burning $1.85 a minute failing the same test again and again](assets/demo.png)

**[Website](https://codeatspeed.github.io/bloodlet/)** · **[Guide](docs/guide.md)** · **[How it works](docs/how-it-works.md)**

## Install

```sh
npm install -g bloodlet
```

Or without Node.js:

```sh
curl -fsSL https://codeatspeed.github.io/bloodlet/install.sh | sh
```

On Windows, in PowerShell:

```powershell
irm https://codeatspeed.github.io/bloodlet/install.ps1 | iex
```

For Linux (x64 and arm64), macOS 15 or later (Apple silicon and Intel), and 64-bit Windows 10 or later. The script
([sh](site/public/install.sh), [PowerShell](site/public/install.ps1)) downloads one file from the
[latest release](https://github.com/codeatspeed/bloodlet/releases/latest), compares its checksum, and puts it in
`~/.local/bin`, or `%LOCALAPPDATA%\Programs\bloodlet` on Windows.

```sh
bloodlet --demo  # 15 seconds of a simulated runaway loop; reads none of your logs
bloodlet         # your own agents
```

At the top is a meter per agent, like htop's for processors. On a subscription it shows how much of the 5-hour
and 7-day limits is used, as a share of [your own plan](docs/guide.md#which-plan-and-how-full), on an API key today's dollars. A `~` before an amount means nobody bills you for it: it is
what the tokens would have cost at API prices. The two are never added up.

## Alerts

| Alert | Status | Raised when |
| --- | --- | --- |
| `REPEAT_FAIL` | `LOOP!` | The same tool call fails 3 times within 5 turns |
| `THRASH` | `THRASH!` | The agent edits one file and hits the same error, 3 times over, within 10 turns |
| `CACHE_BLEED` | `CACHE BLEED!` | At least 3 turns cost over $0.50 in 2 minutes with under 20% of the prompt cached |

Each alert says what the loop has cost since it began, and rings the terminal bell once. Bloodlet only tells
you: stopping the agent is up to you.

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

The [guide](docs/guide.md) has the keys, custom prices, and how far to trust the numbers.

## Layout

| | |
|---|---|
| `src/adapters/` | one file per agent, turning its logs into one kind of event |
| `src/tail.blood` | finds the logs and follows them |
| `src/engine.blood`, `src/detector.blood` | sessions, spend over time, and the three alerts |
| `src/readonly.blood` | the layer that refuses every write |
| `src/account.blood`, `src/quota.blood` | who pays for each agent, and how much of a plan is used |
| `src/pricing.blood`, `src/prices.blood` | prices checked by hand, and the list from [models.dev](https://models.dev) |
| `src/ui/` | the terminal view, the blood, and native views inside Tern |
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
cd site && npm ci && npm run dev                       # the website
```

### Releasing

Set the version in `package.blood`, `src/main.blood`, `src/ui/tsp.blood` and `npm/package.json`; a test compares them.
Then push a tag:

```sh
git push origin main:try-release                       # a rehearsal: builds and tests all of it, publishes nothing
git tag v0.2.0 && git push origin main v0.2.0
```

[release.yml](.github/workflows/release.yml) builds all five binaries, installs the npm package on each platform and
tests it, makes the GitHub release, and puts the version on the website. Then it waits twice: for a yes on GitHub to
hand the package to npm, and for approval on npmjs.com. No npm token is stored anywhere.

## License

[MIT](LICENSE)
