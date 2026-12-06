"""Draw the sprint burndown chart (PIL only, no matplotlib in this runtime)."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

INK = (36, 55, 47)
GREEN = (49, 91, 70)
MUTED = (120, 130, 119)
LINE = (220, 223, 211)
PAPER = (250, 249, 243)
RED = (163, 71, 49)

W, H = 1600, 900
img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)


def font(size):
    for name in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def serif(size):
    for name in (r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\STSONG.TTF"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return font(size)


f_title = serif(46)
f_sub = font(22)
f_axis = font(20)
f_tick = font(18)
f_leg = font(20)

labels = ["11-23", "11-24", "11-25", "11-26", "11-27", "11-28", "11-29",
          "11-30", "12-01", "12-02", "12-03", "12-04", "12-05", "12-06"]
planned = [14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 0]
actual = [14, 14, 13, 12, 11, 11, 10, 9, 8, 6, 5, 4, 2, 1]
ymax = 14

L, R, T, B = 190, W - 110, 210, H - 170
plot_w, plot_h = R - L, B - T


def x(i):
    return L + plot_w * i / (len(labels) - 1)


def y(v):
    return B - plot_h * v / ymax


d.text((90, 62), "课序 · Alpha 冲刺燃尽图", font=f_title, fill=INK)
d.text((92, 128),
       "任务口径：14 项可交付工作项（含文档、原型、测试）；D14 结束时剩 1 项未关闭（公网部署评估）",
       font=f_sub, fill=MUTED)

for v in range(0, ymax + 1, 2):
    d.line([(L, y(v)), (R, y(v))], fill=LINE, width=1)
    d.text((L - 46, y(v) - 11), str(v), font=f_tick, fill=MUTED)
for i in range(len(labels)):
    d.line([(x(i), T), (x(i), B)], fill=(238, 240, 231), width=1)
    d.text((x(i) - 24, B + 16), labels[i], font=f_tick, fill=MUTED)

d.line([(L, T), (L, B)], fill=INK, width=2)
d.line([(L, B), (R, B)], fill=INK, width=2)
d.text((L - 60, T - 44), "剩余任务数", font=f_axis, fill=INK)
d.text((R - 210, B + 58), "冲刺日期（2026）", font=f_axis, fill=INK)

# planned line, dashed
for i in range(len(labels) - 1):
    sx, sy, ex, ey = x(i), y(planned[i]), x(i + 1), y(planned[i + 1])
    steps = 18
    for s in range(steps):
        if s % 2:
            continue
        t0, t1 = s / steps, (s + 1) / steps
        d.line([(sx + (ex - sx) * t0, sy + (ey - sy) * t0),
                (sx + (ex - sx) * t1, sy + (ey - sy) * t1)], fill=MUTED, width=2)

pts = [(x(i), y(actual[i])) for i in range(len(labels))]
d.line(pts, fill=GREEN, width=4, joint="curve")
for px, py in pts:
    d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=PAPER, outline=GREEN, width=3)


def note(i, text, dy):
    px, py = x(i), y(actual[i])
    d.line([(px, py + (34 if dy > 0 else -10)), (px, py + (-10 if dy > 0 else 10))], fill=RED, width=1)
    tw = d.textlength(text, font=f_tick)
    tx = min(max(px - tw / 2, L), R - tw)
    d.text((tx, py + dy), text, font=f_tick, fill=RED)


note(5, "原型返工：确认单弹层重画", -70)
note(9, "模型联调占用两天", 46)
note(13, "仅剩部署评估", -66)

lx, ly = R - 470, T + 26
d.line([(lx, ly), (lx + 46, ly)], fill=GREEN, width=4)
d.text((lx + 58, ly - 13), "实际剩余", font=f_leg, fill=INK)
for s in range(0, 46, 8):
    d.line([(lx + 150 + s, ly), (lx + 154 + s, ly)], fill=MUTED, width=2)
d.text((lx + 208, ly - 13), "计划（线性）", font=f_leg, fill=INK)

img.save(OUT / "burndown.png")
print("saved", OUT / "burndown.png")
