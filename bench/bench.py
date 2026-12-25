#!/usr/bin/env python3
"""Measures bloodlet: start-up, reading, memory, idle cost and size.

    bench/bench.py path/to/bloodlet [another/bloodlet ...] [--runs N] [--json out.json] [--check]

The logs are generated from a fixed seed into a temporary home, so no real ones are read and every
binary sees the same bytes. Give two binaries to compare them: their runs alternate, so a busy
moment on the machine hits both. Times are the best of the runs. `--check` fails when the first binary misses a target.
Linux only: it reads /proc.
"""
import argparse, fcntl, json, os, pty, random, re, select, shutil, sqlite3, statistics, struct, subprocess, sys, tempfile, termios, time

# What to hold bloodlet to: (metric, target, unit, what it is). Lower is better for all of them.
TARGETS = [
    ("paint_empty", 5.0, "ms", "first paint, no agent on the machine"),
    ("paint_logs", 5.0, "ms", "first paint, 100 MB of logs waiting"),
    ("once_wall", 100.0, "ms", "`--once` over 100 MB of logs"),
    ("once_rss", 8.0, "MB", "peak memory of `--once` over the same"),
    ("live_rss", 10.0, "MB", "peak memory of the dashboard, logs read"),
    ("empty_rss", 6.0, "MB", "peak memory of the dashboard, no logs"),
    ("idle_blood", 3.0, "% CPU", "dashboard at rest, blood on"),
    ("idle_calm", 1.0, "% CPU", "dashboard at rest, `--no-gore`"),
    ("size", 5.0, "MB", "the binary"),
]

WORDS = "the cart route total discount error expected received module import const return await function test file line build cache token index value string number object array".split()


def text(rng, size):
    out, n = [], 0
    while n < size:
        w = rng.choice(WORDS)
        out.append(w if rng.random() > 0.12 else w + "\n")
        n += len(w) + 1
    return " ".join(out)


def stamp(ms):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ms / 1000)) + ".%03dZ" % (ms % 1000)


def claude_file(rng, path, session, cwd, start_ms, size, blobs):
    """A Claude Code transcript: calls and answers, usage repeated per block, and a lot nobody bills for."""
    with open(path, "w") as f:
        ms, n, turn = start_ms, 0, 0
        while n < size:
            turn += 1
            ms += rng.randint(4000, 20000)
            # The order of the fields is the real one: it decides how much of a line has to be read.
            before = {"parentUuid": "%032x" % rng.getrandbits(128), "isSidechain": False}
            after = {"userType": "external", "entrypoint": "cli", "cwd": cwd, "sessionId": session, "version": "2.1.0", "gitBranch": "main"}
            mid, call = "msg_%024x" % rng.getrandbits(96), "toolu_%024x" % rng.getrandbits(96)
            usage = {"input_tokens": rng.randint(1, 900), "cache_creation_input_tokens": rng.randint(200, 9000), "cache_read_input_tokens": rng.randint(20000, 180000), "output_tokens": rng.randint(50, 2500), "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 0}, "service_tier": "standard"}
            name, arg = rng.choice([("Read", {"file_path": "/w/src/a%d.ts" % rng.randint(0, 40)}), ("Bash", {"command": "npm test -- cart%d" % rng.randint(0, 9)}), ("Edit", {"file_path": "/w/src/a%d.ts" % rng.randint(0, 40), "old_string": rng.choice(blobs)[:400], "new_string": rng.choice(blobs)[:500]})])
            blocks = [{"type": "thinking", "thinking": "", "signature": rng.choice(blobs)[:900]}, {"type": "text", "text": rng.choice(blobs)[:300]}, {"type": "tool_use", "id": call, "name": name, "input": arg}]
            lines = [{**before, "message": {"model": "claude-opus-5-6", "id": mid, "type": "message", "role": "assistant", "content": [b], "stop_reason": "tool_use", "usage": usage}, "requestId": "req_1", "type": "assistant", "uuid": "%032x" % rng.getrandbits(128), "timestamp": stamp(ms + i), **after} for i, b in enumerate(blocks)]
            body = rng.choice(blobs)[: rng.choice([300, 1500, 6000, 24000])]
            failed = rng.random() < 0.08
            lines.append({**before, "type": "user", "message": {"role": "user", "content": [{"tool_use_id": call, "type": "tool_result", "content": body, "is_error": failed}]}, "uuid": "%032x" % rng.getrandbits(128), "timestamp": stamp(ms + 900), "toolUseResult": {"stdout": body, "stderr": "", "interrupted": False}, **after})
            if turn % 3 == 0:
                lines.append({**before, "attachment": {"type": "file", "content": rng.choice(blobs)[:12000]}, "type": "attachment", "timestamp": stamp(ms + 950), **after})
            for l in lines:
                s = json.dumps(l, separators=(",", ":")) + "\n"
                f.write(s)
                n += len(s)


def codex_file(rng, path, session, cwd, start_ms, size, blobs):
    with open(path, "w") as f:
        ms, n, total = start_ms, 0, 0
        def put(kind, payload):
            nonlocal n
            s = json.dumps({"timestamp": stamp(ms), "type": kind, "payload": payload}, separators=(",", ":")) + "\n"
            f.write(s)
            n += len(s)
        put("session_meta", {"id": session, "cwd": cwd, "originator": "codex_cli", "base_instructions": {"text": rng.choice(blobs)}})
        put("turn_context", {"cwd": cwd, "model": "gpt-6.3-astra", "effort": "medium"})
        while n < size:
            ms += rng.randint(4000, 20000)
            call = "call_%016x" % rng.getrandbits(64)
            put("response_item", {"type": "reasoning", "summary": [], "encrypted_content": rng.choice(blobs)[:3000]})
            put("response_item", {"type": "function_call", "name": "exec_command", "arguments": json.dumps({"cmd": "cargo test r%d" % rng.randint(0, 9)}), "call_id": call})
            put("response_item", {"type": "function_call_output", "call_id": call, "output": rng.choice(blobs)[: rng.choice([400, 4000, 16000])]})
            use = {"input_tokens": rng.randint(20000, 150000), "output_tokens": rng.randint(50, 2000)}
            use["cached_input_tokens"] = use["input_tokens"] * 9 // 10
            total += use["input_tokens"] + use["output_tokens"]
            put("event_msg", {"type": "token_count", "info": {"total_token_usage": {"input_tokens": total, "output_tokens": 0}, "last_token_usage": use}, "rate_limits": {"primary": {"used_percent": 12.0, "window_minutes": 300, "resets_at": ms // 1000 + 9000}, "secondary": {"used_percent": 4.0, "window_minutes": 10080, "resets_at": ms // 1000 + 400000}, "plan_type": "plus"}})


def opencode_db(rng, path, now_ms, blobs):
    db = sqlite3.connect(path)
    db.executescript("""create table session (id text primary key, parent_id text, directory text not null, time_updated integer not null);
        create table message (id text primary key, session_id text not null, time_created integer not null, time_updated integer not null, data text not null);
        create table part (id text primary key, message_id text not null, session_id text not null, time_created integer not null, time_updated integer not null, data text not null);
        create index m_s on message(session_id, time_created, id); create index p_s on part(session_id); create index p_m on part(message_id, id);""")
    for s in range(12):
        # Most of a real database is old sessions.
        at = now_ms - 3_600_000 * (s if s < 3 else s * 24)
        db.execute("insert into session values (?,?,?,?)", ("ses%d" % s, None, "/w/api%d" % s, at))
        for m in range(150):
            mid, t = "m%03d_%04d" % (s, m), at - (150 - m) * 15000
            db.execute("insert into message values (?,?,?,?,?)", (mid, "ses%d" % s, t, t, json.dumps({"role": "assistant", "modelID": "claude-sonnet-5-6", "providerID": "anthropic", "cost": 0.01, "tokens": {"input": 200, "output": 300, "reasoning": 0, "cache": {"read": 40000, "write": 900}}, "time": {"created": t, "completed": t + 9000}})))
            db.execute("insert into part values (?,?,?,?,?,?)", ("p" + mid, mid, "ses%d" % s, t, t, json.dumps({"type": "tool", "tool": "bash", "callID": "c", "state": {"status": "completed", "input": {"command": "make t%d" % (m % 7)}, "output": rng.choice(blobs)[:3000], "metadata": {"exit": 0}, "time": {"start": t, "end": t + 500}}})))
    db.commit()
    db.close()


def build_home(root, megabytes):
    rng = random.Random(20261225)
    blobs = [text(rng, 24000) for _ in range(24)]
    now = int(time.time() * 1000)
    home = os.path.join(root, "home")
    sizes = [0.30, 0.18, 0.12, 0.08, 0.05, 0.03, 0.02, 0.02]
    for i, share in enumerate(sizes):
        d = "%s/.claude/projects/-w-shop%d" % (home, i % 4)
        os.makedirs(d, exist_ok=True)
        claude_file(rng, "%s/%08d-0000-4000-8000-000000000000.jsonl" % (d, i), "%08d-0000-4000-8000-000000000000" % i, "/w/shop%d" % (i % 4), now - 40_000_000, share * megabytes * 1e6, blobs)
    # What a year of use leaves behind: files too old to read, which every scan still walks past.
    for i in range(1500):
        d = "%s/.claude/projects/-w-old%d" % (home, i % 60)
        os.makedirs(d, exist_ok=True)
        p = "%s/old%d.jsonl" % (d, i)
        open(p, "w").write('{"type":"summary","summary":"old","leafUuid":"0"}\n')
        os.utime(p, (now / 1000 - 40 * 86400,) * 2)
    d = home + "/.codex/sessions/2026/12/25"
    os.makedirs(d)
    for i in range(5):
        codex_file(rng, "%s/rollout-%d.jsonl" % (d, i), "cx%d" % i, "/w/router", now - 30_000_000, 0.04 * megabytes * 1e6, blobs)
    d = home + "/.local/share/opencode"
    os.makedirs(d)
    opencode_db(rng, d + "/opencode.db", now, blobs)
    empty = os.path.join(root, "empty")
    os.makedirs(empty)
    return home, empty


def env_for(home):
    # VTE is what most Linux terminals are, and says that the terminal is not Tern.
    return {"HOME": home, "PATH": "/usr/bin:/bin", "TERM": "xterm-256color", "COLORTERM": "truecolor", "VTE_VERSION": "7600", "TZ": "UTC"}


def peak_mb(pid):
    """The process's own high-water mark. `ru_maxrss` won't do: it carries over what Python held before exec."""
    return int(re.search(r"VmHWM:\s+(\d+)", open("/proc/%d/status" % pid).read())[1]) / 1024


def once(binary, home):
    t = time.perf_counter()
    p = subprocess.Popen([binary, "--once"], env=env_for(home), stdout=subprocess.PIPE, cwd=home, bufsize=0)
    # The pipe holds less than one snapshot, so the program is still there, all work done, when we look.
    fcntl.fcntl(p.stdout, 1031, 4096)  # F_SETPIPE_SZ
    select.select([p.stdout], [], [])
    peak = peak_mb(p.pid)
    out = b"".join(iter(lambda: p.stdout.read(1 << 16), b""))
    _, status, use = os.wait4(p.pid, 0)
    wall = (time.perf_counter() - t) * 1000
    p.returncode = status
    if status or not json.loads(out)["sessions"]:
        sys.exit("%s --once failed" % binary)
    return {"once_wall": wall, "once_cpu": (use.ru_utime + use.ru_stime) * 1000, "once_rss": peak}


def cpu_s(pid):
    """Time on a processor, to the nanosecond; `stat` counts in hundredths of a second."""
    return int(open("/proc/%d/schedstat" % pid).read().split()[0]) / 1e9


def screen(binary, home, args=(), settle=0.0, watch=0.0):
    """Runs the dashboard in a pty. Times its first paint, then its CPU over `watch` seconds."""
    pid, fd = pty.fork()
    if pid == 0:
        # Wait for the size, so the first frame is the right one.
        os.read(0, 1)
        os.chdir(home)
        os.execve(binary, [binary, *args], env_for(home))
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 140, 0, 0))
    time.sleep(0.02)  # Python's own child has to get as far as waiting, or its start counts too.
    os.write(fd, b"\n")
    t0, seen, first = time.perf_counter(), b"", None
    marks = [(t0 + settle, "from"), (t0 + settle + watch, "to")]
    at = {}
    while marks:
        r, _, _ = select.select([fd], [], [], max(0, min(marks[0][0] - time.perf_counter(), 0.5)))
        if r:
            d = os.read(fd, 1 << 16)
            if first is None:
                seen += d
                # Any terminal answers a DA1 request at once.
                if b"\x1b[c" in seen:
                    os.write(fd, b"\x1b[?62;22c")
                    seen = seen.replace(b"\x1b[c", b"")
                if "PROJECT".encode() in seen:
                    first = (time.perf_counter() - t0) * 1000
        if time.perf_counter() >= marks[0][0] and first is not None:
            at[marks.pop(0)[1]] = (cpu_s(pid), time.perf_counter())
        if time.perf_counter() - t0 > settle + watch + 10:
            sys.exit("%s never painted" % binary)
    peak = peak_mb(pid)
    os.write(fd, b"q")
    while True:
        try:
            if not os.read(fd, 1 << 16):
                break
        except OSError:
            break
    os.waitpid(pid, 0)
    os.close(fd)
    span = at["to"][1] - at["from"][1]
    return {"paint": first, "cpu": (at["to"][0] - at["from"][0]) / span * 100 if watch else 0.0, "rss": peak}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("binary", nargs="+")
    ap.add_argument("--runs", type=int, default=25)
    ap.add_argument("--megabytes", type=int, default=100)
    ap.add_argument("--json")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--keep", help="build the logs in this directory and leave them there")
    ap.add_argument("--quick", action="store_true", help="skip the two idle measurements")
    a = ap.parse_args()
    binaries = [os.path.abspath(b) for b in a.binary]
    root = a.keep or tempfile.mkdtemp(prefix="bloodlet-bench-")
    try:
        home, empty = build_home(root, a.megabytes)
        got = [{} for _ in binaries]
        def note(i, **kw):
            for k, v in kw.items():
                got[i].setdefault(k, []).append(v)
        once(binaries[0], home)  # warms the page cache
        for _ in range(a.runs):
            for i, b in enumerate(binaries):
                note(i, **once(b, home))
                r = screen(b, empty)
                note(i, paint_empty=r["paint"], empty_rss=r["rss"])
                note(i, paint_logs=screen(b, home)["paint"])
        for i, b in enumerate(binaries):
            note(i, size=os.path.getsize(b) / 1e6)
            note(i, live_rss=screen(b, home, settle=2.0)["rss"])
        # Where the blood falls is left to chance, so one look says little.
        for _ in range(0 if a.quick else 5):
            for i, b in enumerate(binaries):
                note(i, idle_blood=screen(b, home, settle=2.0, watch=4.0)["cpu"])
                note(i, idle_calm=screen(b, home, ["--no-gore"], settle=2.0, watch=4.0)["cpu"])
    finally:
        if not a.keep:
            shutil.rmtree(root)
    # Other work on the machine only ever adds time, so the best run is the program's own; it is also
    # what repeats from one day to the next. Memory and idle cost have no such lean.
    timed = ("paint_empty", "paint_logs", "once_wall", "once_cpu")
    result = [{k: (min if k in timed else statistics.median)(v) for k, v in g.items()} for g in got]
    print("%-46s %9s  %s" % ("", "target", "  ".join("%12s" % os.path.basename(b)[-12:] for b in binaries)))
    missed = 0
    for key, target, unit, what in TARGETS:
        if key not in result[0]:
            continue
        missed += result[0][key] > target
        print("%-46s %9g  %s  %s" % (what.replace("`", ""), target, "  ".join("%11.2f%s" % (r[key], " " if r[key] <= target else "!") for r in result), unit))
    print("%-46s %9s  %s  ms" % ("CPU time of --once", "", "  ".join("%11.2f " % r["once_cpu"] for r in result)))
    if a.json:
        json.dump(dict(zip(a.binary, result)), open(a.json, "w"), indent=1)
    if a.check and missed:
        sys.exit("%d target(s) missed" % missed)


if __name__ == "__main__":
    main()
