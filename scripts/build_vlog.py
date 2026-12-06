"""Build the 3-minute sprint vlog: TTS narration + cards + real screen recordings."""
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parent.parent
VLOG = BASE / "output" / "vlog"
RAW = VLOG / "raw"
SEG = VLOG / "seg"
SEG.mkdir(parents=True, exist_ok=True)

FFMPEG = Path(
    r"C:\Users\11459\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python"
    r"\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"
)
W, H = 1920, 1080
FPS = 25

INK = (36, 55, 47)
GREEN = (49, 91, 70)
DARK = (30, 44, 36)
LIME = (215, 235, 154)
PAPER = (244, 243, 236)
MUTED = (120, 130, 119)
WHITE = (255, 254, 250)


def serif(size):
    for name in (r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\STSONG.TTF"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def sans(size):
    for name in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap(draw, text, font, width):
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=font) > width:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def card(path, kicker, title, lines, dark=False, image=None):
    bg = DARK if dark else PAPER
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    fg = WHITE if dark else INK
    if image:
        d.rectangle([0, 0, 12, H], fill=LIME if dark else GREEN)
        d.text((110, 64), kicker, font=sans(26), fill=LIME if dark else MUTED)
        d.text((110, 106), title, font=serif(52), fill=fg)
        d.rectangle([112, 182, 232, 187], fill=LIME if dark else GREEN)
        if lines:
            d.text((110, 206), lines[0], font=sans(28), fill=(206, 219, 196) if dark else (74, 87, 69))
        avail_h = H - 300 - 60
        pic = Image.open(image).convert("RGB")
        pic.thumbnail((W - 220, avail_h))
        x0 = (W - pic.width) // 2
        img.paste(pic, (x0, 300))
        d.rectangle([x0 - 2, 298, x0 + pic.width + 1, 300 + pic.height + 1],
                    outline=(150, 160, 145), width=2)
        img.save(path)
        return path
    d.rectangle([0, 0, 14, H], fill=LIME if dark else GREEN)
    d.text((120, 96), kicker, font=sans(30), fill=LIME if dark else MUTED)
    y = 160
    for line in wrap(d, title, serif(64), W - 300):
        d.text((120, y), line, font=serif(64), fill=fg)
        y += 84
    d.rectangle([122, y + 6, 122 + 130, y + 12], fill=LIME if dark else GREEN)
    y += 56
    for line in lines:
        for piece in wrap(d, line, sans(34), W - 340):
            d.text((120, y), piece, font=sans(34), fill=(216, 226, 205) if dark else (74, 87, 69))
            y += 54
    img.save(path)
    return path


# ---------- narration + slides ----------
SLIDES = [
    dict(id="s1", kicker="课序 · ALPHA 冲刺", title="两周，把一个想法跑成能演示的东西",
         lines=["卓均浩　3124004227", "软件工程 · 计科24级78班　2026-12-06"],
         narration="这是课序，一个校园作业管家。这次 alpha 冲刺，我把它从一行命令跑到了能演示的样子。",
         dark=True),
    dict(id="s2", kicker="01 问题", title="记下来之后，问题才刚开始",
         lines=["通知散在课程群、课程平台、学委转发的截图里。",
                "备忘录能记，但改期要翻回去找，改完就忘了原定哪天。",
                "让模型直接写数据库，它最容易听岔日期，出了错也查不到。"],
         narration="起因很小。作业通知散在课程群和课程平台里，我记在备忘录上，就再也没回头看过。所以我只想做一件事：把作业收进一张能查、能改、改得有据可查的清单。"),
    dict(id="s3", kicker="02 冲刺计划", title="十四天，四个阶段",
         lines=["D1-D4　业务工具与确认单，25 项单元测试",
                "D5-D8　工作台、导出、原型返工",
                "D9-D12　DeepSeek 工具闭环、MCP 接入",
                "D13-D14　文档、PPT 和这个视频"],
         narration="冲刺定在十一月二十三号到十二月六号，十四天。前四天做业务工具和确认单，中间四天做工作台和原型，后面四天接模型和 MCP，最后两天写文档、剪这个视频。"),
    dict(id="s4", kicker="03 演示 · 只读查询", title="问它一句，它只查不改",
         lines=["左侧清单，右侧助手。", "只读工具与写入工具分开，回答后明确说明本次没有改动。"],
         narration="先看工作台。左边是清单，右边是助手。我问它这周还有哪些没做完，它调的是只读工具，回答完还专门说了一句：本次没有改动任何任务。",
         video="demo.webm"),
    dict(id="s5", kicker="04 演示 · 确认后落库", title="所有改动都要过一次确认单",
         lines=["确认单十分钟有效、只能使用一次。", "任务与审计日志在同一个事务里写入。"],
         narration="改动用确认单。我说完成任务三，它先给出确认单，我核对编号和标题再点确认，任务和审计日志在同一个事务里写进去。取消的话，一条记录都不会多。",
         video="demo2.webm", trim=15.0),
    dict(id="s6", kicker="05 原型", title="七屏，一屏一个主要动作",
         lines=["工作台 / 新增 / 确认单 / 助手对话 / 详情 / 操作记录 / 概览导出",
                "确认单是唯一的写入口。"],
         narration="原型我一共画了七屏：工作台、新增、确认单、助手对话、详情、操作记录、概览导出。原则是一屏一个主要动作，确认单是唯一的写入口。",
         image=BASE / "prototype" / "shots" / "01-workbench.png"),
    dict(id="s7", kicker="06 燃尽", title="两次落后，靠砍功能补回来",
         lines=["D5 原型确认单弹层重画；D9 模型联调卡在权限与余额。",
                "砍掉移动端适配、提醒推送和公网部署。"],
         narration="燃尽图上能看到两次落后。第五天原型返工，第九天模型联调卡在权限和余额上，各多花一天，都靠砍功能补回来。",
         image=BASE / "docs" / "figures" / "burndown.png"),
    dict(id="s8", kicker="07 验证", title="能跑的才算做过",
         lines=["25 项单元测试全部通过。", "HTTP 子进程检查、官方 MCP stdio 检查通过。",
                "真实 DeepSeek 查询与确认闭环通过，脱敏记录留档。"],
         narration="测试二十五项单元测试全过，另有 HTTP 子进程检查和 MCP 的 stdio 检查。真实 DeepSeek 的工具闭环也跑通了，脱敏记录留在仓库里。"),
    dict(id="s9", kicker="08 不足", title="没做完的部分也说清楚",
         lines=["没有多用户与登录，没有提醒推送，没有公网部署。",
                "原型是手写可点击版，不是墨刀或 Axure 的交付格式。",
                "下一步：先补鉴权与部署，再谈提醒。"],
         narration="没做完的也说清楚：没有多用户，没有提醒推送，没有上线，原型也不是墨刀或 Axure 的交付格式。下一步先补鉴权，再谈提醒。"),
    dict(id="s10", kicker="课序 · COURSE / ORDER", title="仓库在 GitHub，代码和过程都在里面",
         lines=["github.com/Cody-7oo/course-order", "谢谢老师，谢谢助教。"],
         narration="仓库在 github 上，课设做到这里。谢谢老师，谢谢助教。",
         dark=True),
]


def make_wav(text, path):
    ps = (
        "Add-Type -AssemblyName System.Speech;"
        "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$s.SelectVoice('Microsoft Huihui Desktop');"
        "$s.Rate=-1;"
        f"$s.SetOutputToWaveFile('{path}');"
        f"$s.Speak('{text}');"
        "$s.Dispose();"
    )
    shell = shutil.which("pwsh") or shutil.which("powershell") or r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    subprocess.run([shell, "-NoProfile", "-Command", ps], check=True)


def wav_duration(path):
    with wave.open(str(path), "rb") as f:
        return f.getnframes() / f.getframerate()


def run(args):
    r = subprocess.run([str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error", *args],
                       capture_output=True, text=True)
    if r.returncode:
        print("FFMPEG ERROR", r.stderr[-800:])
        raise SystemExit(1)


segments = []
for i, s in enumerate(SLIDES, 1):
    wav = VLOG / f"{i:02d}.wav"
    make_wav(s["narration"], wav)
    dur = max(wav_duration(wav) + 0.6, 4.0)
    s["dur"] = dur
    s["wav"] = wav
    segments.append(s)
    print(f"{s['id']}: {dur:.2f}s")

total = sum(s["dur"] for s in segments)
print(f"total {total:.1f}s")

# ---------- build each segment ----------
files = []
for i, s in enumerate(SLIDES, 1):
    out = SEG / f"{i:02d}.mp4"
    if "video" in s:
        src = RAW / s["video"]
        probe = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(src)],
                               capture_output=True, text=True).stderr
        clip = 0.0
        for line in probe.splitlines():
            if "Duration:" in line:
                hh, mm, ss = line.split("Duration:")[1].split(",")[0].strip().split(":")
                clip = int(hh) * 3600 + int(mm) * 60 + float(ss)
        speed = clip / s["dur"] if s["dur"] else 1.0
        trim = s.get("trim")
        if trim:
            clip = min(clip, trim)
            speed = clip / s["dur"] if s["dur"] else 1.0
        vf = (f"setpts=PTS/{speed:.6f},scale={W}:{H}:force_original_aspect_ratio=decrease,"
              f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x1e2c24,fps={FPS}")
        trim = s.get("trim")
        src_args = (["-t", f"{trim:.3f}", "-i", str(src)] if trim else ["-i", str(src)])
        run([*src_args, "-i", str(s["wav"]),
             "-filter_complex", f"[0:v]{vf}[v]",
             "-map", "[v]", "-map", "1:a",
             "-t", f"{s['dur']:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-ar", "44100", "-ac", "2", "-shortest", str(out)])
    else:
        png = SEG / f"{i:02d}.png"
        if "image" in s and s["image"].exists():
            card(png, s["kicker"], s["title"], s["lines"], dark=s.get("dark", False), image=s["image"])
        else:
            card(png, s["kicker"], s["title"], s["lines"], dark=s.get("dark", False))
        run(["-loop", "1", "-i", str(png), "-i", str(s["wav"]),
             "-vf", f"scale={W}:{H},fps={FPS}",
             "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-ar", "44100", "-ac", "2",
             "-t", f"{s['dur']:.3f}", str(out)])
    files.append(out)
    print("built", out.name)

# ---------- concat ----------
lst = SEG / "list.txt"
lst.write_text("".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8")
joined = VLOG / "joined.mp4"
run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
print("joined", joined)

# ---------- subtitles ----------
def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


lines = []
t = 0.0
for s in SLIDES:
    lines.append(f"{ts(t)} --> {ts(t + s['dur'] - 0.2)}")
    lines.append(s["narration"])
    lines.append("")
    t += s["dur"]
(VLOG / "课序_冲刺vlog.srt").write_text("\n".join(lines), encoding="utf-8")

final = VLOG / "课序_冲刺vlog.mp4"
run(["-i", str(joined), "-c", "copy", str(final)])
print("final", final)

