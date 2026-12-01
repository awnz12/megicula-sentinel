"""Render demo/demo.mp4 from title slides + the real recorded session log."""
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(ROOT, "demo", "frames")
os.makedirs(FRAMES, exist_ok=True)
W, H = 1280, 720
BG = (10, 12, 20)
FG = (210, 220, 235)
DIM = (130, 140, 160)
GREEN = (80, 220, 130)
RED = (255, 90, 90)
CYAN = (90, 200, 255)
GOLD = (255, 200, 80)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(size, bold=False):
    p = FONT_BOLD if bold and os.path.exists(FONT_BOLD) else FONT_PATH
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def slide(lines, name):
    """lines: list of (text, size, color, bold)"""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    total = sum(s * 1.5 for _, s, _, _ in lines)
    y = (H - total) / 2
    for text, size, color, bold in lines:
        f = font(size, bold)
        w = d.textlength(text, font=f)
        d.text(((W - w) / 2, y), text, font=f, fill=color)
        y += size * 1.5
    img.save(os.path.join(FRAMES, name))


def terminal(lines, name):
    """lines: list of (text, color) rendered top-down, terminal style."""
    img = Image.new("RGB", (W, H), (6, 8, 14))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 34], fill=(30, 34, 48))
    d.text((14, 8), "megicula@hsk-testnet: ~/megicula-sentinel — agent session (real recorded run)", font=font(15), fill=DIM)
    y = 52
    f = font(16)
    for text, color in lines:
        d.text((18, y), text, font=f, fill=color)
        y += 25
    img.save(os.path.join(FRAMES, name))


plan = []  # (frame_name, seconds)

slide([("MEGICULA SENTINEL", 52, GOLD, True),
       ("A risk-caged AI trading agent on HSK Chain", 26, FG, False),
       ("HSK Chain Horizon Hackathon · Seoul — Track 1: AI Agent Trading", 20, DIM, False)], "f00.png")
plan.append(("f00.png", 4))

slide([("The problem", 40, CYAN, True),
       ("AI trading agents hold the keys — and police themselves.", 24, FG, False),
       ("One bug or one bad prompt, and the funds are gone.", 24, FG, False),
       ("", 20, FG, False),
       ("Our fix: put the risk limits ON-CHAIN, in a vault contract", 24, GREEN, False),
       ("the agent cannot edit, pause, or talk its way around.", 24, GREEN, False)], "f01.png")
plan.append(("f01.png", 6))

slide([("Architecture", 40, CYAN, True),
       ("MiniAMM — the market (constant-product pool, mHSK/mUSD)", 22, FG, False),
       ("AgentVault — custody + risk cage (only the agent may trade)", 22, FG, False),
       ("Python agent — EMA mean-reversion + conversational control", 22, FG, False),
       ("", 20, FG, False),
       ("Vault rules:  max 200 mUSD per trade · 1,000 mUSD per day", 22, GOLD, False),
       ("stop-loss halt at -10% equity · owner can pause/withdraw", 22, GOLD, False)], "f02.png")
plan.append(("f02.png", 6))

log_lines = [
    ("[agent] starting | vault funded: 500 mHSK + 2,000 mUSD | equity 3,000.00 mUSD", FG),
    ("[market] external flow pushes price down: spot 1.9281 (EMA 1.9820)", DIM),
    ("SIGNAL buy: spot is 2.80% below EMA -> buyA 177.84 mUSD", CYAN),
    ("TRADE buy confirmed 0xb3996d92...548a", GREEN),
    ("[operator] status", GOLD),
    ("STATUS equity 3,003.43 mUSD | PnL +0.11% | trades 1", FG),
    ("SIGNAL sell: spot is 1.57% above EMA -> sellA 89.91 mHSK", CYAN),
    ("TRADE sell confirmed 0x2fe85ae0...f4ae", GREEN),
    ("SIGNAL buy again on the next dip -> TRADE buy confirmed 0xf70b3ac5...", GREEN),
]
for i in range(3, len(log_lines) + 1):
    terminal(log_lines[:i], f"f1{i}.png")
    plan.append((f"f1{i}.png", 2.2))

cap_lines = log_lines[:8] + [
    ("[operator] set size 8   (raise trade size to 8% of equity)", GOLD),
    ("SIGNAL buy -> buyA 235.49 mUSD", CYAN),
    ("BLOCKED by AgentVault: 'trade exceeds per-trade cap' — no trade placed", RED),
    ("SIGNAL sell -> sellA 120.74 mHSK (242 mUSD)", CYAN),
    ("BLOCKED by AgentVault: 'trade exceeds per-trade cap' — no trade placed", RED),
    ("The chain overruled the agent AND its operator.", GOLD),
]
terminal(cap_lines, "f20.png")
plan.append(("f20.png", 7))

slide([("Run 1 (same code): 6 trades, equity +1.4% peak —", 24, FG, False),
       ("then the DAILY CAP rejected trade #7 on-chain.", 24, FG, False),
       ("", 20, FG, False),
       ("The agent proposes. The vault disposes.", 34, GOLD, True),
       ("Megicula Sentinel — built on HSK Chain", 22, DIM, False)], "f21.png")
plan.append(("f21.png", 6))

with open(os.path.join(FRAMES, "concat.txt"), "w") as f:
    for name, secs in plan:
        f.write(f"file '{name}'\nduration {secs}\n")
    f.write(f"file '{plan[-1][0]}'\n")

out = os.path.join(ROOT, "demo", "demo.mp4")
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i",
                os.path.join(FRAMES, "concat.txt"), "-vf", "fps=30,format=yuv420p",
                "-movflags", "+faststart", out], check=True, capture_output=True)
print("wrote", out, os.path.getsize(out), "bytes")
