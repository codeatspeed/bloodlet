#!/bin/sh
# Runs a bloodlet binary for real: the demo's figures, a log of its own, and the screen.
#
#   scripts/smoke.sh <bloodlet binary>
set -eu
bin=${1:?usage: smoke.sh <bloodlet binary>}
home=$(mktemp -d)
trap 'rm -rf "$home"' EXIT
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
env -u CLAUDE_CONFIG_DIR -u CODEX_HOME -u OPENCODE_DB -u ANTIGRAVITY_HOME HOME="$home" "$bin" --once >"$home/once"
grep -q REPEAT_FAIL "$home/once" || fail "the loop in the log was missed: $(cat "$home/once")"
grep -q '"total_usd":0.072' "$home/once" || fail "wrong cost: $(cat "$home/once")"
echo "log: ok"

# The screen, in a pseudo terminal: draws, answers `q`, and exits cleanly.
python3 - "$bin" <<'PY'
import fcntl, os, pty, select, struct, sys, termios, time
pid, fd = pty.fork()
if pid == 0:
    os.environ["TERM"] = "xterm-256color"
    os.execvp(sys.argv[1], [sys.argv[1], "--demo", "--tui"])
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 36, 120, 0, 0))
seen, start, asked = b"", time.time(), False
while time.time() - start < 10:
    if select.select([fd], [], [], 0.1)[0]:
        try: got = os.read(fd, 65536)
        except OSError: break
        if not got: break
        seen += got
    if not asked and time.time() - start > 2: asked = True; os.write(fd, b"q")
status = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
assert b"payments-api" in seen and status == 0, (status, seen[-300:])
PY
echo "screen: ok"
