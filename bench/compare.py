#!/usr/bin/env python3
"""Runs bloodlet and other tools that read agents' logs over the same generated logs.

    bench/compare.sh <directory>                      # installs the others there, at pinned versions
    <directory>/py/bin/python bench/compare.py <directory> path/to/bloodlet [--only NAME ...]

Every tool gets a home of its own with the same bytes in it, a proxy that leads nowhere and no telemetry,
so it works from those logs alone. It measures a report and the live screen:

    first   the first report; some tools save what they read for the next one, and some look for prices online
    again   the best of five later reports, the tools taking turns
    memory  the most a process held: for the report, and for the live screen
    idle    processor use of the live screen over ten quiet seconds
    shows   how long after a turn is logged the live screen shows it, the median of three

Linux only: it reads /proc.
"""
import argparse, fcntl, json, os, pty, re, select, shutil, signal, statistics, struct, subprocess, sys, tempfile, termios, time
import pyte
from bench import build_home, stamp

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("tools")
ap.add_argument("bloodlet")
ap.add_argument("--only", nargs="*")
ap.add_argument("--json")
a = ap.parse_args()
T, N = os.path.abspath(a.tools), os.path.abspath(a.tools) + "/node_modules"
NODE = os.path.realpath(shutil.which("node"))
# The programs themselves, not the Node.js scripts that start some of them. Report, live screen, and how long to wait for
# a turn; a text says what the tool's own documentation does instead of following the logs.
TOOLS = {
    "bloodlet": ([os.path.abspath(a.bloodlet)], ["--once"], [], 20),
    "ccusage": ([N + "/@ccusage/ccusage-linux-x64/bin/ccusage"], ["daily", "--json", "--offline"], None, 0),
    "tokscale": ([N + "/@tokscale/cli-linux-x64-gnu/bin/tokscale"], ["models", "--json", "--offline"], ["tui", "--offline"], "when you press r"),
    "codeburn": ([NODE, N + "/codeburn/dist/cli.js"], ["report", "--format", "json", "--period", "all"], ["report"], "every 60 s"),
    "claude-monitor": ([T + "/py/bin/claude-monitor"], ["--once", "--output", "json", "--view", "daily"], ["--view", "realtime"], 75),
    "splitrail": ([T + "/splitrail"], ["stats"], [], 75),
    "toktrack": ([N + "/toktrack/bin/toktrack-linux-x64"], ["daily", "--json", "--local-only"], ["tui", "--local-only"], "when you press r"),
}


def env(home):
    dead = "http://127.0.0.1:9"
    return {"HOME": home, "PATH": os.path.dirname(NODE) + ":/usr/bin:/bin", "TERM": "xterm-256color", "COLORTERM": "truecolor", "VTE_VERSION": "7600", "TZ": "UTC", "LANG": "C.UTF-8",
            "DO_NOT_TRACK": "1", "HTTP_PROXY": dead, "HTTPS_PROXY": dead, "ALL_PROXY": dead, "http_proxy": dead, "https_proxy": dead}


def tree(pid):
    """A process and everything it started."""
    out = [pid]
    for p in out:
        try:
            for t in os.listdir("/proc/%d/task" % p):
                out += [int(c) for c in open("/proc/%d/task/%s/children" % (p, t)).read().split()]
        except OSError:
            pass
    return out


def total(pid, file, pattern):
    n = 0
    for p in tree(pid):
        try:
            for t in os.listdir("/proc/%d/task" % p) if file == "schedstat" else [None]:
                n += int(re.search(pattern, open("/proc/%d/%s%s" % (p, "task/%s/" % t if t else "", file)).read())[1])
        except (OSError, TypeError):
            pass
    return n


def report(name, home):
    cmd = TOOLS[name][0] + TOOLS[name][1]
    # `time` starts from a small process, so the peak is the tool's own.
    with tempfile.NamedTemporaryFile("r") as f:
        t = time.perf_counter()
        r = subprocess.run(["/usr/bin/time", "-f", "%M", "-o", f.name, *cmd], env=env(home), cwd=home, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90)
        ms = (time.perf_counter() - t) * 1000
        peak = int(f.read().split()[-1]) / 1024
    # Every tool has to have read the logs: the output tokens of the Claude Code sessions, together or one by one.
    if r.returncode or len(r.stdout) < 500:
        sys.exit("%s failed: %s" % (name, r.stdout[:300]))
    return ms, peak


def live(name, home, idle):
    """Opens the live screen, watches it rest, logs a turn and waits for its model's name to appear."""
    cmd, _, args, wait = TOOLS[name]
    pid, fd = pty.fork()
    if pid == 0:
        os.read(0, 1)
        os.chdir(home)
        os.execve(cmd[0], cmd + args, env(home))
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 45, 160, 0, 0))
    os.write(fd, b"\n")
    screen = pyte.Screen(160, 45)
    stream = pyte.ByteStream(screen)

    def watch(seconds, until=None):
        end = time.perf_counter() + seconds
        while (left := end - time.perf_counter()) > 0:
            if select.select([fd], [], [], min(left, 0.05))[0]:
                d = os.read(fd, 1 << 16)
                for ask, answer in ((b"\x1b[6n", b"\x1b[1;1R"), (b"\x1b[c", b"\x1b[?62;22c")):
                    if ask in d:
                        os.write(fd, answer)
                stream.feed(d)
                if until and until in "\n".join(screen.display).lower():
                    return True
        return False

    log = home + "/.claude/projects/-w-shop0/00000000-0000-4000-8000-000000000000.jsonl"
    try:
        watch(12)
        got = {}
        if idle:
            c, t = total(pid, "schedstat", r"^(\d+)"), time.perf_counter()
            watch(10)
            got["idle"] = (total(pid, "schedstat", r"^(\d+)") - c) / 1e7 / (time.perf_counter() - t)
        got["live_mb"] = total(pid, "status", r"VmHWM:\s+(\d+)") / 1024
        if isinstance(wait, str):
            return got
        if "haiku" in "\n".join(screen.display).lower():
            sys.exit(name + " shows the turn before it is logged")
        now = time.time()
        turn = {"parentUuid": None, "isSidechain": False, "message": {"model": "claude-haiku-5-5", "id": "msg_%d" % (now * 1000), "type": "message", "role": "assistant", "content": [{"type": "text", "text": "x"}], "usage": {"input_tokens": 1000, "output_tokens": 2000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}}, "requestId": "req_%d" % (now * 1000), "type": "assistant", "uuid": "%d" % (now * 1000), "timestamp": stamp(int(now * 1000)), "cwd": "/w/shop0", "sessionId": "00000000-0000-4000-8000-000000000000", "version": "2.1.0"}
        with open(log, "a") as f:
            f.write(json.dumps(turn, separators=(",", ":")) + "\n")
        t = time.perf_counter()
        got["shows"] = time.perf_counter() - t if watch(wait, "haiku") else None
        got["screen"] = "\n".join(l.rstrip() for l in screen.display)
    finally:
        for p in reversed(tree(pid)):
            try:
                os.kill(p, signal.SIGKILL)
            except OSError:
                pass
        os.waitpid(pid, 0)
        os.close(fd)
    return got


names = [n for n in TOOLS if not a.only or n in a.only]
root = tempfile.mkdtemp(prefix="bloodlet-compare-")
rows = {n: {} for n in names}
try:
    home, _ = build_home(root, 100)
    for n in names:
        shutil.copytree(home, "%s/%s" % (root, n))
        rows[n]["first"], rows[n]["report_mb"] = report(n, "%s/%s" % (root, n))
    again = {n: [] for n in names}
    for _ in range(5):
        for n in names:
            again[n].append(report(n, "%s/%s" % (root, n)))
    for n in names:
        rows[n]["again"] = min(ms for ms, _ in again[n])
        rows[n]["report_mb"] = max(rows[n]["report_mb"], *(mb for _, mb in again[n]))
        if TOOLS[n][2] is None:
            continue
        got = []
        for i in range(3):
            # A home of its own again, with what the reports saved: some tools remember a turn that is gone.
            shutil.copytree("%s/%s" % (root, n), root + "/live", symlinks=True)
            got.append(live(n, root + "/live", i == 0))
            shutil.rmtree(root + "/live")
            if isinstance(TOOLS[n][3], str):
                break
        rows[n] |= got[0]
        shown = [g.get("shows") for g in got]
        rows[n]["shows"] = TOOLS[n][3] if isinstance(TOOLS[n][3], str) else "never" if None in shown else "%.1f s" % statistics.median(shown)
        print(n, {k: v for k, v in rows[n].items() if k != "screen"}, file=sys.stderr, flush=True)
finally:
    shutil.rmtree(root)
print("%-15s %9s %9s %9s %9s %7s  %s" % ("", "first", "again", "memory", "live", "idle", "shows a new turn"))
for n, r in rows.items():
    print("%-15s %6.0f ms %6.0f ms %6.0f MB" % (n, r["first"], r["again"], r["report_mb"]) + ("  no live screen" if "live_mb" not in r else " %6.0f MB %5.1f %%  %s" % (r["live_mb"], r["idle"], r["shows"])))
if a.json:
    json.dump(rows, open(a.json, "w"), indent=1)
