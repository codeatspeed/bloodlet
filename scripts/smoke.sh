#!/bin/sh
# Runs a bloodlet binary for real: the demo's figures, a log of its own, and the screen.
#
#   scripts/smoke.sh <bloodlet binary>
set -eu
bin=${1:?usage: smoke.sh <bloodlet binary>}
home=$(mktemp -d)
trap 'rm -rf "$home"' EXIT
native=$home; py=python3
# In Git Bash on Windows, with `pip install pywinpty` for the screen.
case "$(uname -s)" in MINGW* | MSYS*) native=$(cygpath -m "$home"); py=python ;; esac
fail() { echo "FAILED: $*" >&2; exit 1; }

"$bin" --version

# Fifteen seconds of demo: one line every half second, and the loop caught at second five.
"$bin" --demo --json >"$home/demo"
[ "$(wc -l <"$home/demo")" -eq 31 ] || fail "the demo printed $(wc -l <"$home/demo") lines, not 31"
sed -n 10p "$home/demo" | grep -q REPEAT_FAIL && fail "the alert came too early"
sed -n 11p "$home/demo" | grep -q REPEAT_FAIL || fail "no alert at second five"
echo "demo: ok"

# A Claude Code log with the same command failing three times.
log="$home/.claude/projects/-srv-shop"
mkdir -p "$log"
now=$(date -u +%Y-%m-%dT%H:%M:%S.000Z)
for i in 1 2 3; do
  echo '{"type":"assistant","timestamp":"'"$now"'","sessionId":"s1","cwd":"/srv/shop","message":{"id":"m'$i'","role":"assistant","model":"claude-opus-5-6","content":[{"type":"tool_use","id":"t'$i'","name":"Bash","input":{"command":"npm test"}}],"usage":{"input_tokens":1000,"output_tokens":1000}}}'
  echo '{"type":"user","timestamp":"'"$now"'","sessionId":"s1","cwd":"/srv/shop","message":{"role":"user","content":[{"type":"tool_result","tool_use_id":"t'$i'","is_error":true,"content":"1 failed"}]}}'
done >"$log/s1.jsonl"
# Then an OpenCode database that SQLite itself has open, with its rows in the write-ahead log only.
# What bloodlet reads must be right, and no file may change.
$py - "$bin" "$native" <<'PY'
import hashlib, json, os, sqlite3, subprocess, sys, threading, time
bin, home = sys.argv[1:]
env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "OPENCODE_DB", "ANTIGRAVITY_HOME")}
env |= {"HOME": home, "USERPROFILE": home}
once = lambda: json.loads(subprocess.run([bin, "--once"], env=env, capture_output=True, check=True).stdout)
claude, = once()["sessions"]
assert "REPEAT_FAIL" in str(claude["alerts"]), claude
assert abs(claude["total_usd"] - 0.072) < 1e-9, claude
print("log: ok")

# Who pays, and how full the plan is: a Max plan with a weekly limit on one model that is fuller than
# the one on everything, and Codex, whose settings say it is a plan and whose log says which.
def say(path, *lines):
    path = os.path.join(home, *path.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f: f.write("".join(json.dumps(l) + "\n" for l in lines))
at = lambda t: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(t))
t = time.time()
say(".claude.json", {"oauthAccount": {"organizationType": "claude_max", "organizationRateLimitTier": "default_claude_max_20x", "userRateLimitTier": None},
    "cachedUsageUtilization": {"fetchedAtMs": int(t * 1000), "utilization": {"five_hour": {"utilization": 22, "resets_at": at(t + 7000)},
        "seven_day": {"utilization": 41, "resets_at": at(t + 300000)}, "limits": [{"kind": "weekly_scoped", "percent": 83, "resets_at": at(t + 300000)}]}}})
say(".codex/auth.json", {"auth_mode": "chatgpt"})
say(".codex/sessions/2026/01/01/rollout-1.jsonl", {"timestamp": at(t), "type": "session_meta", "payload": {"id": "c1", "cwd": "/srv/api"}},
    {"timestamp": at(t), "type": "event_msg", "payload": {"type": "token_count", "info": None, "rate_limits": {"limit_id": "codex", "plan_type": "pro",
        "primary": {"used_percent": 12, "window_minutes": 300, "resets_at": int(t + 3000)}, "secondary": {"used_percent": 40, "window_minutes": 10080, "resets_at": int(t + 90000)}}}})
def plan(name):
    a, = [a for a in once()["agents"] if a["agent"] == name]
    q = a["quota"] or {}
    return a["billing"], a["plan"], *(round((q.get(k) or {}).get("used_pct", -1)) for k in ("five_hour", "seven_day", "seven_day_model"))
assert plan("claude") == ("subscription", "max 20x", 22, 41, 83), plan("claude")
assert plan("codex") == ("subscription", "pro 200", 12, 40, -1), plan("codex")
print("plans: ok")

now = int(time.time() * 1000)
path = os.path.join(home, ".local", "share", "opencode", "opencode.db")
os.makedirs(os.path.dirname(path))
db = sqlite3.connect(path, isolation_level=None)
db.execute("pragma journal_mode=wal")
db.execute("create table session (id text primary key, parent_id text, directory text not null, time_updated integer not null)")
for t in ("message (id text primary key", "part (id text primary key, message_id text not null"):
    db.execute(f"create table {t}, session_id text not null, time_created integer not null, time_updated integer not null, data text not null)")
db.execute("insert into session values ('o1', null, '/srv/web', ?)", (now,))
def turn(n):
    data = {"role": "assistant", "modelID": "claude-opus-5-6", "providerID": "anthropic", "cost": 0.25, "time": {"created": now, "completed": now},
            "tokens": {"input": 100, "output": 20, "reasoning": 0, "cache": {"read": 0, "write": 0}}}
    db.execute("insert into message values (?, 'o1', ?, ?, ?)", (f"m{n}", now, now, json.dumps(data)))
def files():
    out = {}
    for end in ("", "-wal"):
        with open(path + end, "rb") as f: out[end] = hashlib.sha256(f.read()).hexdigest()
    return out, sorted(os.listdir(os.path.dirname(path)))
for turns in (1, 2):
    turn(turns)
    before = files()
    found = [s for s in once()["sessions"] if s["agent"] == "opencode"]
    assert len(found) == 1 and found[0]["turns"] == turns and found[0]["total_usd"] == 0.25 * turns, found
    assert files() == before, "the database changed"
db.execute("begin immediate"); turn(3)
assert [s["turns"] for s in once()["sessions"] if s["agent"] == "opencode"] == [2], "saw what was not committed"
db.execute("commit")

# The same while bloodlet keeps watching. The log starts over, so its size stays as it was, and the
# times are put back, as on a system where they lag.
watch = subprocess.Popen([bin, "--json"], env=env, stdout=subprocess.PIPE)
threading.Timer(20, watch.kill).start()
def until(turns):
    for line in watch.stdout:
        if [s["turns"] for s in json.loads(line)["sessions"] if s["agent"] == "opencode"] == [turns]: return
    sys.exit(f"FAILED: turn {turns} was never seen")
until(3)
for turns in (4, 5):
    if turns == 4: assert db.execute("pragma wal_checkpoint(restart)").fetchone()[0] == 0
    times = {f: os.stat(f) for f in (path, path + "-wal")}
    turn(turns)
    for f, t in times.items():
        assert os.stat(f).st_size == t.st_size, "the log grew, so this proves nothing"
        os.utime(f, ns=(t.st_atime_ns, t.st_mtime_ns))
    until(turns)
watch.kill(); db.close()
print("database: ok")
PY

# The screen, in a pseudo terminal: draws, answers `q`, and exits cleanly.
$py - "$bin" <<'PY'
import os, sys, time
seen, start, asked = "", time.time(), False
if os.name == "nt":
    import winpty
    p = winpty.PtyProcess.spawn([sys.argv[1], "--demo", "--tui"], dimensions=(36, 120))
    # Reading blocks, so the key is sent from beside it.
    import threading
    threading.Timer(2, lambda: p.write("q")).start()
    threading.Timer(12, lambda: p.isalive() and p.terminate(force=True)).start()
    try:
        while True: seen += p.read(65536)
    except EOFError: pass
    status = p.wait()
else:
    import fcntl, pty, select, struct, termios
    pid, fd = pty.fork()
    if pid == 0:
        os.environ["TERM"] = "xterm-256color"
        os.execvp(sys.argv[1], [sys.argv[1], "--demo", "--tui"])
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 36, 120, 0, 0))
    while time.time() - start < 10:
        if select.select([fd], [], [], 0.1)[0]:
            try: got = os.read(fd, 65536)
            except OSError: break
            if not got: break
            seen += got.decode("utf8", "replace")
        if not asked and time.time() - start > 2: asked = True; os.write(fd, b"q")
    status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
if os.environ.get("SCREEN"): open(os.environ["SCREEN"], "w", encoding="utf8", newline="").write(seen)
assert "payments-api" in seen and status == 0, (status, seen[-300:])
assert time.time() - start < 9, "q was not answered"
PY
echo "screen: ok"
