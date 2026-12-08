#!/usr/bin/env python3
"""Render The Chrome Oracle, an original 45-second vertical space-magic pilot.

All imagery and sound are synthesized by this program. It writes video.mp4
(H.264 + AAC, 720x1280) beside itself using Pillow, NumPy and ffmpeg.
"""
import math
import os
import random
import struct
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 24
DURATION = 45
ROOT = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(731904)
STARS = [(rng.random() * W, rng.random() * H, rng.random()) for _ in range(420)]
NEBULAE = [(rng.random() * W, rng.random() * H, rng.uniform(90, 260), rng.randrange(4)) for _ in range(34)]


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def background(t):
    # Vertical indigo-to-violet gradient, warming near the finale.
    top = mix((5, 4, 38), (24, 5, 58), t)
    mid = mix((35, 8, 88), (92, 18, 112), t)
    bot = mix((8, 18, 66), (42, 12, 74), t)
    y = np.linspace(0, 1, H)[:, None]
    arr = np.empty((H, W, 3), dtype=np.float32)
    for c in range(3):
        upper = top[c] + (mid[c] - top[c]) * np.clip(y * 2, 0, 1)
        lower = mid[c] + (bot[c] - mid[c]) * np.clip((y - 0.5) * 2, 0, 1)
        arr[:, :, c] = np.where(y < 0.5, upper, lower)
    img = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    palette = [(255, 45, 190), (0, 220, 255), (124, 58, 255), (255, 166, 0)]
    for i, (x, yy, r, ci) in enumerate(NEBULAE):
        drift = math.sin(t * 6 + i) * 18
        col = palette[ci] + (28,)
        gd.ellipse((x - r + drift, yy - r * 0.55, x + r + drift, yy + r * 0.55), fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(55))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img, "RGBA")
    for x, yy, s in STARS:
        tw = 0.55 + 0.45 * math.sin(t * 18 + s * 40)
        r = 0.7 + s * 1.8
        a = int(120 + 120 * tw)
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 255, 255, a))
        if s > 0.94:
            d.line((x - 8, yy, x + 8, yy), fill=(180, 240, 255, 110), width=1)
            d.line((x, yy - 8, x, yy + 8), fill=(180, 240, 255, 110), width=1)
    return img


def draw_planet_gate(d, t):
    cx, cy = W // 2, int(lerp(430, 500, t))
    r = lerp(150, 245, t)
    # Ringed planet behind the gate.
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(42, 20, 110, 255), outline=(150, 235, 255, 255), width=5)
    for i in range(7):
        yy = cy - r + (i + 0.5) * (2 * r / 7)
        half = math.sqrt(max(0, r * r - (yy - cy) ** 2))
        col = [(255, 80, 205), (0, 225, 255), (170, 90, 255), (255, 190, 70)][i % 4]
        d.line((cx - half, yy, cx + half, yy + math.sin(i) * 8), fill=col + (105,), width=9)
    # Chrome ring, drawn as offset arcs for a metallic edge.
    ring_w = r * 1.55
    ring_h = r * 0.42
    for off, col, wid in [(7, (45, 55, 95, 255), 15), (0, (225, 245, 255, 255), 8), (-5, (255, 80, 205, 210), 3)]:
        d.ellipse((cx - ring_w, cy - ring_h + off, cx + ring_w, cy + ring_h + off), outline=col, width=wid)
    # Triangular chrome gate.
    gw, gh = lerp(210, 330, t), lerp(360, 560, t)
    top = (cx, cy - gh // 2)
    left = (cx - gw // 2, cy + gh // 2)
    right = (cx + gw // 2, cy + gh // 2)
    inner = [(cx, cy - gh // 2 + 42), (cx - gw // 2 + 48, cy + gh // 2 - 8), (cx + gw // 2 - 48, cy + gh // 2 - 8)]
    d.polygon(inner, fill=(255, 215, 120, int(28 + 105 * t)))
    for off, col, wid in [(8, (50, 60, 105, 255), 17), (0, (235, 250, 255, 255), 9), (-6, (0, 230, 255, 220), 3)]:
        pts = [(top[0], top[1] + off), (left[0], left[1] + off), (right[0], right[1] + off), (top[0], top[1] + off)]
        d.line(pts, fill=col, width=wid, joint="curve")
    # Radiant core.
    pulse = 1 + 0.08 * math.sin(t * 25)
    cr = (24 + 34 * t) * pulse
    d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=(255, 244, 190, 235), outline=(255, 170, 0, 255), width=4)


def draw_bridge_and_sigils(d, t, frame):
    horizon = 760
    # Chrome bridge in perspective.
    d.polygon([(105, H), (315, horizon), (405, horizon), (615, H)], fill=(24, 28, 72, 255))
    d.line((105, H, 315, horizon), fill=(225, 245, 255, 255), width=7)
    d.line((615, H, 405, horizon), fill=(225, 245, 255, 255), width=7)
    d.line((360, H, 360, horizon), fill=(0, 225, 255, 190), width=4)
    for i in range(9):
        p = i / 8
        yy = lerp(H, horizon, p ** 1.55)
        half = lerp(255, 45, p)
        d.line((360 - half, yy, 360 + half, yy), fill=(150, 220, 255, 145), width=3)
    # Floating chrome shards.
    for i in range(14):
        x = 55 + (i * 97) % 620
        yy = 180 + (i * 173 + int(frame * (0.25 + (i % 3) * 0.12))) % 850
        s = 12 + (i % 4) * 7
        d.polygon([(x, yy - s), (x + s, yy + s), (x - s, yy + s)], outline=(210, 240, 255, 180), width=3)
    # Seven sigils light in sequence along the bridge.
    lit = min(7, int(t * 8.2))
    for i in range(7):
        p = i / 6
        yy = lerp(1160, 800, p)
        x = 360 + (1 if i % 2 else -1) * lerp(205, 72, p)
        r = lerp(34, 19, p)
        on = i < lit
        col = (255, 205, 70, 255) if on else (95, 110, 170, 170)
        d.ellipse((x - r, yy - r, x + r, yy + r), outline=col, width=5)
        d.polygon([(x, yy - r * 0.72), (x + r * 0.62, yy + r * 0.5), (x - r * 0.62, yy + r * 0.5)], outline=col, width=4)
        d.ellipse((x - 5, yy - 5, x + 5, yy + 5), fill=col)


def draw_traveller(d, t, frame):
    # Starts large in the opening, then walks up the bridge toward the gate.
    scale = lerp(1.18, 0.52, t)
    cx = 360 + math.sin(frame / FPS * 2.2) * 7
    base = lerp(1215, 900, t) + abs(math.sin(frame / FPS * 4.4)) * -7
    h = 470 * scale
    w = 235 * scale
    top = base - h
    # Shadow and aura.
    d.ellipse((cx - w * 0.62, base - 18, cx + w * 0.62, base + 18), fill=(0, 0, 20, 150))
    d.ellipse((cx - w * 0.78, top - 25, cx + w * 0.78, base), outline=(255, 80, 205, 80), width=5)
    # Cloak.
    cloak = [(cx, top), (cx - w * 0.52, base), (cx - w * 0.18, base - h * 0.08),
             (cx, base), (cx + w * 0.18, base - h * 0.08), (cx + w * 0.52, base)]
    d.polygon(cloak, fill=(74, 24, 145, 255), outline=(225, 245, 255, 255), width=max(3, int(6 * scale)))
    d.polygon([(cx, top + h * 0.16), (cx - w * 0.34, base), (cx + w * 0.34, base)], fill=(112, 38, 190, 255))
    # Chrome trim and belt sigil.
    d.line((cx, top + h * 0.2, cx, base), fill=(0, 230, 255, 230), width=max(3, int(6 * scale)))
    by = top + h * 0.62
    d.line((cx - w * 0.3, by, cx + w * 0.3, by), fill=(255, 205, 70, 255), width=max(3, int(7 * scale)))
    d.ellipse((cx - 13 * scale, by - 13 * scale, cx + 13 * scale, by + 13 * scale), fill=(255, 235, 160, 255))
    # Hood and star-void face.
    hr = w * 0.34
    hy = top + h * 0.2
    d.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), fill=(48, 12, 105, 255), outline=(240, 250, 255, 255), width=max(3, int(7 * scale)))
    d.ellipse((cx - hr * 0.68, hy - hr * 0.62, cx + hr * 0.68, hy + hr * 0.72), fill=(3, 2, 24, 255))
    for i in range(9):
        sx = cx + math.sin(i * 2.7) * hr * 0.42
        sy = hy + math.cos(i * 1.9) * hr * 0.36
        d.ellipse((sx - 2.5, sy - 2.5, sx + 2.5, sy + 2.5), fill=(255, 255, 255, 235))
    eye_y = hy + hr * 0.05
    for ex in (-hr * 0.3, hr * 0.3):
        d.ellipse((cx + ex - 7 * scale, eye_y - 5 * scale, cx + ex + 7 * scale, eye_y + 5 * scale), fill=(0, 240, 255, 255))
    # Staff with orbiting orb, raised as the gate opens.
    hand_x, hand_y = cx + w * 0.42, top + h * 0.55
    staff_top = top + h * lerp(0.22, 0.02, t)
    d.line((hand_x, base, hand_x + 18 * scale, staff_top), fill=(225, 245, 255, 255), width=max(3, int(7 * scale)))
    orb_r = (24 + 13 * t) * scale
    ox, oy = hand_x + 18 * scale, staff_top
    d.ellipse((ox - orb_r, oy - orb_r, ox + orb_r, oy + orb_r), fill=(255, 220, 110, 255), outline=(255, 140, 0, 255), width=4)
    for i in range(3):
        a = frame / FPS * 2.4 + i * 2.094
        px, py = ox + math.cos(a) * orb_r * 1.55, oy + math.sin(a) * orb_r * 0.72
        d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=(0, 235, 255, 255))
    # Sleeve/arm to staff.
    d.line((cx + w * 0.18, top + h * 0.48, hand_x, hand_y), fill=(92, 30, 170, 255), width=max(8, int(24 * scale)))


def draw_title(d, t):
    if t > 0.24:
        return
    alpha = int(255 * min(1, t / 0.035) * max(0, 1 - max(0, t - 0.17) / 0.07))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25)
    except OSError:
        font = small = ImageFont.load_default()
    d.text((W // 2, 92), "THE CHROME", font=font, anchor="mm", fill=(255, 255, 255, alpha), stroke_width=2, stroke_fill=(80, 0, 120, alpha))
    d.text((W // 2, 152), "ORACLE", font=font, anchor="mm", fill=(255, 215, 90, alpha), stroke_width=2, stroke_fill=(80, 0, 120, alpha))
    d.text((W // 2, 198), "A STAR-MAGIC PILOT", font=small, anchor="mm", fill=(170, 240, 255, alpha))


def render_frame(frame):
    t = frame / (FPS * DURATION - 1)
    img = background(t)
    d = ImageDraw.Draw(img, "RGBA")
    draw_planet_gate(d, t)
    draw_bridge_and_sigils(d, t, frame)
    draw_traveller(d, t, frame)
    draw_title(d, t)
    # Gentle vignette.
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse((-W * 0.45, -H * 0.25, W * 1.45, H * 1.25), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120))
    black = Image.new("RGBA", (W, H), (0, 0, 12, 255))
    img = Image.composite(img, black, vig)
    return img.convert("RGB")


def write_audio(path):
    sr = 44100
    n = sr * DURATION
    audio = np.zeros(n, dtype=np.float64)
    chords = [(110.0, 164.81, 220.0, 261.63), (87.31, 130.81, 174.61, 220.0),
              (98.0, 146.83, 196.0, 246.94), (110.0, 164.81, 220.0, 329.63)]
    tt = np.arange(n) / sr
    for i, chord in enumerate(chords * 3):
        start = int(i * (DURATION / 12) * sr)
        end = min(n, int((i + 1) * (DURATION / 12) * sr))
        seg = tt[start:end] - tt[start]
        env = np.minimum(1, seg / 1.2) * np.minimum(1, (seg[-1] - seg) / 1.2 + 0.15)
        for f in chord:
            audio[start:end] += 0.055 * env * (np.sin(2 * np.pi * f * seg) + 0.35 * np.sin(2 * np.pi * f * 2 * seg))
    notes = [440, 523.25, 659.25, 783.99, 659.25, 523.25, 587.33, 880]
    for i in range(72):
        start = int((0.7 + i * 0.58) * sr)
        length = int(0.9 * sr)
        if start + length > n:
            break
        seg = np.arange(length) / sr
        env = np.exp(-seg * 4.5)
        f = notes[i % len(notes)] * (2 if i > 54 else 1)
        audio[start:start + length] += 0.075 * env * np.sin(2 * np.pi * f * seg)
    for sec in (7.5, 15, 22.5, 30, 37.5, 43.5):
        start = int(sec * sr)
        length = min(int(2.2 * sr), n - start)
        seg = np.arange(length) / sr
        audio[start:start + length] += 0.09 * np.exp(-seg * 2.2) * np.sin(2 * np.pi * 1046.5 * seg)
    audio *= np.minimum(1, tt / 1.5) * np.minimum(1, (DURATION - tt) / 2.5 + 0.1)
    audio = np.clip(audio, -0.92, 0.92)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(struct.pack("<h", int(x * 32767)) for x in audio))


def main():
    wav = os.path.join(ROOT, ".oracle-audio.wav")
    out = os.path.join(ROOT, "video.mp4")
    write_audio(wav)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for frame in range(FPS * DURATION):
            proc.stdin.write(render_frame(frame).tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
        if os.path.exists(wav):
            os.remove(wav)
    if proc.returncode:
        raise SystemExit(f"ffmpeg failed with {proc.returncode}")
    print(out)


if __name__ == "__main__":
    main()
