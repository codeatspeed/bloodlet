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

| | Target | 0.1.0 | 0.2.0 | After 0.2.0 |
| --- | --- | --- | --- | --- |
| First paint, no agent on the machine | 5 ms | 5.3 ms | 5.1 ms | 4.1 ms |
| First paint, 100 MB of logs waiting | 5 ms | 6.2 ms | 4.4 ms | 4.8 ms |
| `--once` over 100 MB of logs | 100 ms | 322 ms | 142 ms | **141 ms, missed** |
| Peak memory of `--once` | 8 MB | 15.4 MB | 9.9 MB | **10.1 MB, missed** |
| Peak memory of the dashboard | 10 MB | 15.7 MB | 10.3 MB | **10.5 MB, missed** |
| The same without logs | 6 MB | 3.8 MB | 5.0 MB | 5.4 MB |
| CPU at rest, blood on | 3% | 2.5% | 1.4% | 1.6% |
| CPU at rest, `--no-gore` | 1% | 0.7% | 0.8% | 0.8% |
| Size of the binary | 5 MB | 4.6 MB | 7.1 MB | **7.2 MB, missed** |

The last two were measured together, taking turns; 0.1.0 earlier the same day. CPU at rest is the median of five
samples and still moves by about half a point between runs. First paint moves by about half a millisecond.

- **First paint** is mostly the system starting a process: `/bin/true` takes 1.2 ms here. The benchmark
  answers bloodlet's question about the terminal at once. In a terminal that never answers, 0.1.0 waited and
  painted after 55 ms; 0.2.0 does not ask terminals it knows, and paints after 4.
- **Memory and size** met their targets, with 8.0, 8.3 and 4.8 MB, until the move from Blood 0.0.20 to 0.0.22. Its SQLite
  library learned much more SQL and grew from 2.0 to 3.8 MB of code, all of which is linked in. Bloodlet asks it
  only a handful of simple questions. The same source built with both compilers prints the same figures, and is about
  7% faster at `--once` with 0.0.22. The targets stay as they are.
- **`--once`** still misses. Copying the files out of the page cache takes 19 ms of it; the rest is spread
  thinly over reading JSON. The dashboard doesn't wait for this: it draws first and reads in slices.

## Next to other tools

`compare.py` runs Bloodlet and six other tools over those same logs, each in a home of its own. It takes about five
minutes, and wants a machine that does nothing else. The results are in the [README](../README.md#next-to-other-tools).

```sh
mkdir /tmp/tools && bench/compare.sh /tmp/tools                      # installs them, at fixed versions
/tmp/tools/py/bin/python bench/compare.py /tmp/tools ./bloodlet
```
