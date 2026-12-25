# Benchmarks

`bench.py` runs a bloodlet binary against 100 MB of generated logs: Claude Code transcripts, 1,500 old
files, Codex sessions and an OpenCode database, the same bytes every time. It takes about a minute.

```sh
bench/bench.py ./bloodlet                 # against the targets
bench/bench.py ./bloodlet-old ./bloodlet  # two builds, taking turns
bench/bench.py ./bloodlet --check         # fails if a target is missed
```

Measured on 2026-12-25 with the static Linux x64 builds, on a shared 6-CPU server. Times are the best of 15
runs, because other work on the machine only ever adds to them.

| | Target | 0.1.0 | 0.2.0 |
| --- | --- | --- | --- |
| First paint, no agent on the machine | 5 ms | 5.3 ms | 4.6 ms |
| First paint, 100 MB of logs waiting | 5 ms | 6.2 ms | 4.6 ms |
| `--once` over 100 MB of logs | 100 ms | 322 ms | **148 ms, missed** |
| Peak memory of `--once` | 8 MB | 15.4 MB | **10.0 MB, missed** |
| Peak memory of the dashboard | 10 MB | 15.7 MB | **10.4 MB, missed** |
| The same without logs | 6 MB | 3.8 MB | 5.1 MB |
| CPU at rest, blood on | 3% | 2.5% | 1.3% |
| CPU at rest, `--no-gore` | 1% | 0.7% | 0.7% |
| Size of the binary | 5 MB | 4.6 MB | **7.1 MB, missed** |

- **First paint** is mostly the system starting a process: `/bin/true` takes 1.2 ms here. The benchmark
  answers bloodlet's question about the terminal at once. In a terminal that never answers, 0.1.0 waited and
  painted after 55 ms; 0.2.0 does not ask terminals it knows, and paints after 4.
- **Memory and size** met their targets, with 8.0, 8.3 and 4.8 MB, until the move from Blood 0.0.20 to 0.0.22. Its SQLite
  library learned much more SQL and grew from 2.0 to 3.8 MB of code, all of which is linked in. Bloodlet asks it
  only a handful of simple questions. The same source built with both compilers prints the same figures, and is about
  7% faster at `--once` with 0.0.22. The targets stay as they are.
- **`--once`** still misses. Copying the files out of the page cache takes 19 ms of it; the rest is spread
  thinly over reading JSON. The dashboard doesn't wait for this: it draws first and reads in slices.
