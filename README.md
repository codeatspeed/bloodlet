<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
  <img src="assets/logo.svg" alt="bloodlet" width="420">
</picture>

*⚠️ Built in pre-alpha Blood. Experimental, zero-proxy, read-only.*

See what your AI coding agents are burning, live, and catch the one that is stuck in a loop.

Bloodlet follows the logs that Claude Code, OpenCode, Codex CLI and Google Antigravity already write.
It never sits between an agent and its provider, never writes to an agent's files, and makes no
network connections.

![The demo: OpenCode burns $1.85 a minute failing the same test again and again](assets/demo.png)

**[Website](https://codeatspeed.github.io/bloodlet/)** · **[Guide](docs/guide.md)** · **[How it works](docs/how-it-works.md)**

## Install

```sh
curl -fsSL https://codeatspeed.github.io/bloodlet/install.sh | sh
```

For Linux (x64 and arm64) and macOS 15 or later. [The script](site/public/install.sh) downloads one file from the
[latest release](https://github.com/codeatspeed/bloodlet/releases/latest), compares its checksum, and puts it in
`~/.local/bin`. It is not on npm yet. The macOS binaries are cross-compiled and have not been tried on a Mac.

```sh
bloodlet --demo      # 15 seconds of a simulated runaway loop; reads none of your logs
bloodlet             # your own sessions, in dollars
bloodlet --plan max  # the same as a share of a subscription
```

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
| `--plan pro\|max\|ultra` | Shows a subscription's 5-hour and 7-day quota instead of dollars |
| `--json` | Prints a JSON snapshot every 500 ms, one per line |
| `--once` | Prints one JSON snapshot and exits |
| `--demo` | Plays the simulated loop; works with `--json` too |
| `--no-gore` | Starts in monochrome, without the blood |
| `--silent` | Never rings the bell |
| `--tui` | Always draws in cells, even inside [Tern](https://docs.stencil.so/tern) |
| `--wsl-win` | Also reads the logs of Windows users under `/mnt/c/Users` |

The [guide](docs/guide.md) has the keys, custom prices, and how far to trust the numbers.

## Layout

| | |
|---|---|
| `src/adapters/` | one file per agent, turning its logs into one kind of event |
| `src/tail.blood` | finds the logs and follows them |
| `src/engine.blood`, `src/detector.blood` | sessions, spend over time, and the three alerts |
| `src/pricing.blood`, `src/quota.blood` | list prices and subscription arithmetic |
| `src/ui/` | the terminal view, the blood, and native views inside Tern |
| `src/snapshot.blood`, `src/demo.blood` | the JSON output, and the simulated loop |

## Development

Needs [Blood](https://github.com/anomalyco/blood) 0.0.20 and clang on `PATH`.

```sh
git clone https://github.com/codeatspeed/bloodlet && cd bloodlet
blood pkg fetch                                        # once, for the libraries it uses
blood check && blood test
BLOOD_CPU=generic blood build --release -o bloodlet
scripts/build-release.sh                               # the binaries for all four platforms
scripts/package-release.sh dist                        # the archives and checksums of a release
node --test npm/shim.test.mjs
cd site && npm ci && npm run dev                       # the website
```

## License

[MIT](LICENSE)
