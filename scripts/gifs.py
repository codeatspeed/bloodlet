#!/usr/bin/env python3
"""Records the pictures of the README into docs/: scripts/gifs.py path/to/bloodlet [name ...]

Runs the program in tmux, reads the screen ten times a second and draws it. Needs tmux, ffmpeg, Pillow, and
the website's font (`npm ci` in site/). What it shows is the demo, or made-up logs in a home of their own.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN, ONLY = os.path.abspath(sys.argv[1]), sys.argv[2:]
W, H, PAD, FPS = 9, 19, 12, 10
FONT = {b: ImageFont.truetype(f"{ROOT}/site/node_modules/@fontsource/commit-mono/files/commit-mono-latin-{b}-normal.woff", 15) for b in (400, 700)}
BACK, TEXT = (10, 10, 12), (217, 213, 214)
# Name: columns, rows, seconds to skip, seconds to keep, and the keys to press at which second.
SCENES = {
    "demo": (112, 30, 1.5, 11.5, {}),
    "tree": (112, 24, 0.5, 8, {1.5: "t", 3: "j", 4: "j", 5: "j"}),
    "filter": (112, 24, 0.5, 8, {1.5: "/", 2.2: "p", 2.5: "a", 2.8: "y", 4: "Enter", 6: "Escape"}),
    # The names of a made-up home's marks, removed as Claude Code does when a session ends.
    "close": (112, 22, 1, 9, {3: "close checkout", 6: "c"}),
    "plans": (130, 22, 2, 0.1, {}),
}


def draw(ansi, cols, rows):
    im = Image.new("RGB", (cols * W + 2 * PAD, rows * H + 2 * PAD), BACK)
    d = ImageDraw.Draw(im)
    fg, bg, bold = TEXT, BACK, False
    for y, line in enumerate(ansi.split("\n")[:rows]):
        x = 0
        for codes, c in re.findall(r"\x1b\[([\d;:]*)m|([^\x1b])", line):
            if not c:
                n = [int(v or 0) for v in re.split("[;:]", codes)]
                while n:
                    v = n.pop(0)
                    if v == 0: fg, bg, bold = TEXT, BACK, False
                    elif v == 1: bold = True
                    elif v == 22: bold = False
                    elif v == 39: fg = TEXT
                    elif v == 49: bg = BACK
                    elif v in (38, 48) and n[:1] == [2]:
                        rgb = tuple(n[1:4]); n = n[4:]
                        if v == 38: fg = rgb
                        else: bg = rgb
                continue
            X, Y, u = PAD + x * W, PAD + y * H, ord(c)
            box = lambda l, t, r, b, col=fg: d.rectangle([X + round(l * W), Y + round(t * H), X + round(r * W) - 1, Y + round(b * H) - 1], fill=col)
            box(0, 0, 1, 1, bg)
            if u == 0x2580: box(0, 0, 1, .5)
            elif 0x2581 <= u <= 0x2588: box(0, 1 - (u - 0x2580) / 8, 1, 1)
            elif 0x2589 <= u <= 0x258F: box(0, 0, (0x2590 - u) / 8, 1)
            elif 0x2591 <= u <= 0x2593: box(0, 0, 1, 1, tuple(round(b + (f - b) * (u - 0x2590) / 4) for f, b in zip(fg, bg)))
            elif u == 0x2500: d.line([X, Y + H // 2, X + W - 1, Y + H // 2], fill=fg)
            elif 0x2800 <= u <= 0x28FF:
                for i, (cx, cy) in enumerate([(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3)]):
                    if u - 0x2800 >> i & 1: d.ellipse([X + 1 + cx * 4, Y + 1 + cy * 4.6, X + 4 + cx * 4, Y + 4 + cy * 4.6], fill=fg)
            elif c != " ": d.text((X, Y + H * .74), c, font=FONT[700 if bold else 400], fill=fg, anchor="ls")
            x += 1
    return im


def made_up_home(home):
    """A Max plan with a weekly limit on one model, Codex on a plan, and OpenCode with a key."""
    now = time.time()
    at = lambda s: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(now + s))
    def say(path, *lines):
        os.makedirs(os.path.dirname(f"{home}/{path}"), exist_ok=True)
        open(f"{home}/{path}", "w").write("".join(json.dumps(l) + "\n" for l in lines))
    say(".claude.json", {"oauthAccount": {"organizationType": "claude_max", "organizationRateLimitTier": "default_claude_max_20x"},
        "cachedUsageUtilization": {"fetchedAtMs": int(now * 1000), "utilization": {"five_hour": {"utilization": 22, "resets_at": at(7000)}, "seven_day": {"utilization": 41, "resets_at": at(300000)}, "limits": [{"kind": "weekly_scoped", "percent": 83, "resets_at": at(300000)}]}}})
    for n, (cwd, model, turns, size) in enumerate([("checkout", "claude-opus-5-6", 90, 1500), ("docs", "claude-sonnet-5-6", 40, 900)]):
        say(f".claude/projects/-w-{cwd}/s{n}.jsonl", *({"type": "assistant", "timestamp": at(-(turns - i) * 20), "sessionId": f"s{n}", "cwd": f"/w/{cwd}", "message": {"id": f"m{n}{i}", "role": "assistant", "model": model, "content": [{"type": "tool_use", "id": f"t{n}{i}", "name": "Edit", "input": {"file_path": f"src/part{i % 7}.ts"}}], "usage": {"input_tokens": 300, "output_tokens": size, "cache_read_input_tokens": 90000, "cache_creation_input_tokens": 2000}}} for i in range(turns)))
    for n, name in enumerate(["checkout", "docs"]): say(f".claude/sessions/{name}.json", {"sessionId": f"s{n}"})
    say(".codex/auth.json", {"auth_mode": "chatgpt"})
    say(".codex/sessions/2026/01/01/rollout-1.jsonl", {"timestamp": at(-900), "type": "session_meta", "payload": {"id": "c1", "cwd": "/w/api"}}, {"timestamp": at(-900), "type": "turn_context", "payload": {"cwd": "/w/api", "model": "gpt-6.3-astra"}},
        *({"timestamp": at(-900 + i * 25), "type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 60000 * (i + 1), "output_tokens": 700 * (i + 1)}, "last_token_usage": {"input_tokens": 60000, "cached_input_tokens": 55000, "output_tokens": 700}}, "rate_limits": {"limit_id": "codex", "plan_type": "pro", "primary": {"used_percent": 12, "window_minutes": 300, "resets_at": int(now + 9000)}, "secondary": {"used_percent": 40, "window_minutes": 10080, "resets_at": int(now + 90000)}}}} for i in range(35)))


def record(name, tmp):
    cols, rows, skip, keep, keys = SCENES[name]
    home = f"{tmp}/{name}-home"
    os.makedirs(home)
    own = name in ("plans", "close")
    if own: made_up_home(home)
    tmux = lambda *a: subprocess.run(["tmux", "-L", f"gif-{name}", "-f", "/dev/null", *a], check=True, capture_output=True, text=True).stdout
    tmux("new-session", "-d", "-s", "d", "-x", str(cols), "-y", str(rows), f"env -i HOME={home} PATH=/usr/bin:/bin TERM=$TERM COLORTERM=truecolor TZ=UTC {BIN} {'' if own else '--demo'} --silent --tui")
    start, screens, todo = time.perf_counter(), [], sorted(keys.items())
    for i in range(round((skip + keep) * FPS)):
        time.sleep(max(0, start + i / FPS - time.perf_counter()))
        while todo and todo[0][0] <= i / FPS:
            key = todo.pop(0)[1]
            if key.startswith("close "): os.remove(f"{home}/.claude/sessions/{key[6:]}.json")
            else: tmux("send-keys", "-t", "d", key)
        if i / FPS >= skip: screens.append(tmux("capture-pane", "-e", "-p", "-t", "d"))
    tmux("kill-server")
    if len(screens) == 1:
        draw(screens[0], cols, rows).save(f"{ROOT}/docs/{name}.png", optimize=True)
        return
    os.makedirs(f"{tmp}/{name}")
    for i, s in enumerate(screens): draw(s, cols, rows).save(f"{tmp}/{name}/{i:04}.png", compress_level=1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{tmp}/{name}/%04d.png", "-vf", "split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", f"{ROOT}/docs/{name}.gif"], check=True)


tmp = tempfile.mkdtemp(prefix="bloodlet-gifs-")
try:
    for name in ONLY or SCENES:
        record(name, tmp)
        for ext in ("gif", "png"):
            if os.path.exists(p := f"{ROOT}/docs/{name}.{ext}"): print(f"{name}.{ext}: {os.path.getsize(p) // 1024} KB")
finally:
    shutil.rmtree(tmp)
