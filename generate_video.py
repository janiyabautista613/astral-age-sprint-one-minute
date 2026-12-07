# generate_video.py — builds video.mp4 for "Astral Age Sprint: One Minute of Star Magic"
# Everything is original and procedural: Pillow/numpy-drawn scenes, ffmpeg motion,
# and a synthesized synth-pad soundtrack. Run on the builder's own machine.
# Output: video.mp4 (1080x1920, ~60.5s, H.264 + AAC).
import math, os, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
OUT = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.join(OUT, "scenes")
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def vgrad(colors, w=W, h=H):
    """Vertical gradient through the given RGB stops."""
    ys = np.linspace(0, 1, h)
    stops = np.linspace(0, 1, len(colors))
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        vals = [col[c] for col in colors]
        arr[:, :, c] = np.interp(ys, stops, vals)[:, None]
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def glow_layer(size, blobs):
    """blobs: (cx, cy, radius, color, alpha). Returns an RGBA glow image."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for cx, cy, r, col, a in blobs:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (a,))
    return layer.filter(ImageFilter.GaussianBlur(90))


def add_stars(img, n, seed, ymax=None, bright=1.0):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    ymax = ymax or H
    for _ in range(n):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, ymax)
        r = rnd.uniform(0.6, 2.2)
        b = int(rnd.uniform(120, 255) * bright)
        col = (b, b, min(255, b + 20), 255)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        if r > 1.7 and rnd.random() < 0.4:  # sparkle cross
            L = r * 4
            d.line([x - L, y, x + L, y], fill=col, width=1)
            d.line([x, y - L, x, y + L], fill=col, width=1)
    return img


def ridge(img, base_y, amp, color, seed, glow=None):
    rnd = random.Random(seed)
    pts = []
    x = -20
    while x <= W + 20:
        pts.append((x, base_y + rnd.uniform(-amp, amp)))
        x += rnd.uniform(60, 140)
    pts += [(W + 20, H + 20), (-20, H + 20)]
    if glow:
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(gl).polygon(pts, fill=glow)
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts, fill=color)
    return img


def planet(img, cx, cy, r, c1, c2, ring=True, ring_col=(255, 190, 120, 220)):
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    for i in range(r, 0, -1):  # shaded sphere
        t = i / r
        col = tuple(int(c1[k] * (1 - t * 0.55) + c2[k] * t * 0.55) for k in range(3))
        d.ellipse([cx - i, cy - i, cx + i, cy + i], fill=col + (255,))
    if ring:
        ring_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring_img)
        rd.ellipse([cx - r * 2.1, cy - r * 0.42, cx + r * 2.1, cy + r * 0.42],
                   outline=ring_col, width=14)
        rd.ellipse([cx - r * 1.7, cy - r * 0.34, cx + r * 1.7, cy + r * 0.34],
                   outline=(255, 220, 160, 140), width=6)
        base.alpha_composite(ring_img)
        # hide the back half of the ring behind the planet: redraw planet top
        d2 = ImageDraw.Draw(base)
        d2.ellipse([cx - r, cy - r, cx + r, cy + r], fill=None)
    img.alpha_composite(base)
    return img


def crystal(img, x, y, s, col, glow_col):
    """A faceted floating crystal pointing up."""
    pts_top = [(x, y - s), (x + s * 0.34, y - s * 0.28), (x + s * 0.30, y + s * 0.55),
               (x, y + s * 0.95), (x - s * 0.30, y + s * 0.55), (x - s * 0.34, y - s * 0.28)]
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon(pts_top, fill=glow_col + (170,))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img, "RGBA")
    light = tuple(min(255, c + 90) for c in col)
    dark = tuple(max(0, c - 70) for c in col)
    d.polygon([(x, y - s), (x + s * 0.34, y - s * 0.28), (x, y + s * 0.95)], fill=light + (255,))
    d.polygon([(x, y - s), (x, y + s * 0.95), (x - s * 0.34, y - s * 0.28)], fill=col + (255,))
    d.polygon([(x - s * 0.34, y - s * 0.28), (x, y + s * 0.95), (x - s * 0.30, y + s * 0.55)],
              fill=dark + (255,))
    d.polygon([(x + s * 0.34, y - s * 0.28), (x + s * 0.30, y + s * 0.55), (x, y + s * 0.95)],
              fill=dark + (255,))
    d.line([(x, y - s), (x, y + s * 0.95)], fill=(255, 255, 255, 200), width=3)
    return img


def sigil(img, cx, cy, r, col=(120, 240, 255), alpha=255):
    """Glowing magic circle: concentric rings, ticks, inner star."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for rr, wdt in ((r, 7), (int(r * 0.82), 3), (int(r * 0.55), 4)):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col + (alpha,), width=wdt)
    for k in range(24):
        a = k * math.pi / 12
        x1 = cx + int(math.cos(a) * r * 0.86)
        y1 = cy + int(math.sin(a) * r * 0.86)
        x2 = cx + int(math.cos(a) * r * 0.98)
        y2 = cy + int(math.sin(a) * r * 0.98)
        d.line([x1, y1, x2, y2], fill=col + (alpha,), width=4)
    # 8-point star
    pts = []
    for k in range(16):
        rr = r * 0.55 if k % 2 == 0 else r * 0.22
        a = k * math.pi / 8 - math.pi / 2
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, outline=col + (alpha,), width=4)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=col + (alpha,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2)))
    img.alpha_composite(layer)
    return img


def traveller(img, x, base_y, s, rim=(80, 230, 255), flip=False):
    """Hooded traveller silhouette, height ~s, standing at (x, base_y)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    u = s / 100.0
    # rim-light copy, slightly offset toward the light
    def shape(dx, dy, col):
        dd = ImageDraw.Draw(layer)
        hood_cx, hood_cy = x + dx, base_y - 88 * u + dy
        dd.ellipse([hood_cx - 13 * u, hood_cy - 15 * u, hood_cx + 13 * u, hood_cy + 13 * u],
                   fill=col)
        dd.polygon([(hood_cx - 14 * u, hood_cy - 4 * u), (hood_cx + 2 * u, hood_cy - 26 * u),
                    (hood_cx + 15 * u, hood_cy - 2 * u)], fill=col)
        dd.polygon([(hood_cx - 15 * u, hood_cy + 6 * u), (hood_cx + 15 * u, hood_cy + 6 * u),
                    (hood_cx + 24 * u, base_y + dy), (hood_cx - 24 * u, base_y + dy)], fill=col)
        dd.line([hood_cx + 26 * u, hood_cy + 10 * u, hood_cx + 30 * u, base_y - 6 * u],
                fill=col, width=int(4 * u))
    shape(3, 0, rim + (255,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(6)))
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shape(0, 0, (8, 4, 18, 255))
    img.alpha_composite(body)
    # staff orb glow
    orb_x, orb_y = x + 30 * u, base_y - 96 * u
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse([orb_x - 26, orb_y - 26, orb_x + 26, orb_y + 26],
                               fill=(140, 240, 255, 200))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([orb_x - 9, orb_y - 9, orb_x + 9, orb_y + 9], fill=(200, 250, 255, 255))
    return img


def text_center(img, y, txt, size, col=(255, 255, 255), font=FONT_BOLD, shadow=True):
    f = ImageFont.truetype(font, size)
    d = ImageDraw.Draw(img, "RGBA")
    bb = d.textbbox((0, 0), txt, font=f)
    w = bb[2] - bb[0]
    if shadow:
        d.text(((W - w) / 2 + 3, y + 4), txt, font=f, fill=(0, 0, 10, 200))
    d.text(((W - w) / 2, y), txt, font=f, fill=col + (255,))
    return img


def finish(img, seed):
    """Nebula glow + stars + gentle vignette, returns RGB."""
    img = img.convert("RGB")
    return img


# ---------------------------------------------------------------- scenes
def scene1():
    img = vgrad([(10, 4, 32), (46, 10, 80), (96, 20, 110), (20, 6, 44)]).convert("RGBA")
    img.alpha_composite(glow_layer((W, H), [
        (760, 420, 420, (255, 60, 200), 120), (240, 700, 380, (60, 120, 255), 110),
        (540, 200, 300, (140, 60, 255), 90)]))
    img = add_stars(img, 420, 11, ymax=1500)
    planet(img, 800, 330, 150, (255, 170, 90), (120, 40, 140))
    ridge(img, 1560, 60, (16, 6, 36, 255), 21, glow=(90, 40, 160, 90))
    traveller(img, 540, 1560, 640)
    text_center(img, 300, "ASTRAL AGE", 118, (255, 240, 200))
    text_center(img, 440, "A  O N E - M I N U T E  P I L O T", 34, (170, 230, 255))
    return finish(img, 1)


def scene2():
    img = vgrad([(6, 4, 30), (30, 8, 70), (90, 16, 120), (8, 4, 30)]).convert("RGBA")
    img.alpha_composite(glow_layer((W, H), [
        (300, 500, 460, (255, 80, 190), 130), (820, 900, 420, (40, 200, 255), 110),
        (540, 1500, 380, (150, 60, 255), 90)]))
    img = add_stars(img, 520, 22)
    # chrome tetrahedron
    cx, cy, s = 540, 900, 330
    d = ImageDraw.Draw(img, "RGBA")
    top = (cx, cy - s)
    bl = (cx - s * 0.95, cy + s * 0.62)
    br = (cx + s * 0.95, cy + s * 0.62)
    mid = (cx, cy + s * 0.1)
    d.polygon([top, bl, mid], fill=(200, 220, 255, 255))
    d.polygon([top, mid, br], fill=(120, 140, 200, 255))
    d.polygon([bl, br, mid], fill=(60, 70, 130, 255))
    d.line([top, bl], fill=(255, 255, 255, 220), width=4)
    d.line([top, br], fill=(255, 255, 255, 220), width=4)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon([top, bl, br], fill=(120, 180, 255, 120))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(40)))
    text_center(img, 250, "THE SKY REMEMBERS", 44, (220, 240, 255))
    return finish(img, 2)


def scene3():
    img = vgrad([(12, 4, 34), (60, 12, 90), (110, 30, 110), (24, 8, 46)]).convert("RGBA")
    img.alpha_composite(glow_layer((W, H), [
        (540, 900, 500, (255, 90, 200), 130), (180, 300, 320, (70, 140, 255), 100)]))
    img = add_stars(img, 380, 33, ymax=1400)
    sigil(img, 540, 830, 300, col=(255, 120, 220))
    ridge(img, 1620, 50, (18, 6, 38, 255), 31)
    traveller(img, 540, 1620, 620, rim=(255, 120, 220))
    crystal(img, 540, 1150, 150, (255, 120, 220), (255, 90, 210))
    text_center(img, 250, "THE CRYSTAL WAKES", 44, (255, 210, 240))
    return finish(img, 3)


def scene4():
    img = vgrad([(4, 4, 26), (24, 10, 66), (70, 20, 110), (10, 4, 30)]).convert("RGBA")
    img.alpha_composite(glow_layer((W, H), [
        (540, 800, 520, (60, 220, 255), 140), (200, 1500, 380, (255, 80, 190), 90)]))
    img = add_stars(img, 460, 44, ymax=1300)
    # portal ring
    cx, cy, r = 540, 820, 330
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse([cx - r - 40, cy - r - 40, cx + r + 40, cy + r + 40],
                               fill=(60, 220, 255, 160))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 30, 70, 255))
    d.ellipse([cx - r + 26, cy - r + 26, cx + r - 26, cy + r - 26], fill=(120, 40, 190, 255))
    for k in range(3):
        rr = r - 60 - k * 46
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  outline=(140, 240, 255, 220), width=5)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(190, 245, 255, 255), width=10)
    sigil(img, cx, cy, 150, col=(140, 240, 255), alpha=220)
    ridge(img, 1600, 55, (14, 6, 34, 255), 41)
    traveller(img, 540, 1600, 420, rim=(90, 220, 255))
    text_center(img, 250, "THE GATE OPENS", 46, (200, 245, 255))
    return finish(img, 4)


def scene5():
    img = vgrad([(10, 4, 34), (50, 10, 84), (16, 8, 44), (8, 4, 26)]).convert("RGBA")
    img.alpha_composite(glow_layer((W, H), [
        (300, 600, 420, (255, 60, 200), 120), (800, 1100, 420, (50, 220, 255), 120),
        (540, 300, 300, (160, 70, 255), 90)]))
    img = add_stars(img, 300, 55, ymax=900)
    crystal(img, 300, 700, 260, (255, 90, 210), (255, 60, 200))
    crystal(img, 800, 900, 330, (70, 220, 255), (50, 200, 255))
    crystal(img, 560, 1300, 380, (190, 120, 255), (150, 70, 255))
    crystal(img, 150, 1400, 190, (255, 170, 90), (255, 150, 60))
    crystal(img, 930, 1500, 170, (90, 255, 200), (60, 255, 190))
    ridge(img, 1760, 40, (12, 5, 30, 255), 51)
    text_center(img, 240, "CAVERN OF LIGHT", 44, (230, 220, 255))
    return finish(img, 5)


def scene6():
    img = vgrad([(8, 4, 32), (70, 14, 100), (130, 40, 120), (20, 6, 42)]).convert("RGBA")
    img.alpha_composite(glow_layer((W, H), [
        (540, 700, 520, (255, 200, 90), 130), (200, 400, 340, (255, 80, 200), 100),
        (880, 1400, 360, (70, 200, 255), 90)]))
    img = add_stars(img, 420, 66, ymax=1300)
    sigil(img, 540, 620, 330, col=(255, 210, 120))
    ridge(img, 1580, 55, (16, 6, 36, 255), 61)
    traveller(img, 540, 1580, 660, rim=(255, 210, 120))
    text_center(img, 250, "THE SPELL IS CAST", 44, (255, 230, 170))
    return finish(img, 6)


def scene7():
    img = vgrad([(6, 4, 30), (28, 10, 72), (80, 24, 110), (10, 4, 30)]).convert("RGBA")
    img.alpha_composite(glow_layer((W, H), [
        (540, 500, 460, (255, 90, 190), 120), (180, 1300, 380, (60, 200, 255), 100)]))
    img = add_stars(img, 500, 77, ymax=1400)
    # twin moons
    d = ImageDraw.Draw(img, "RGBA")
    for cx, cy, r, col in ((300, 320, 90, (255, 240, 200)), (820, 260, 60, (200, 230, 255))):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse([cx - r - 20, cy - r - 20, cx + r + 20, cy + r + 20],
                                   fill=col + (120,))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(30)))
    # chrome pyramid temple
    cx, base = 540, 1650
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(cx, 700), (cx - 430, base), (cx + 430, base)], fill=(150, 160, 220, 255))
    d.polygon([(cx, 700), (cx, base), (cx + 430, base)], fill=(70, 80, 150, 255))
    d.polygon([(cx, 700), (cx - 430, base), (cx, base)], fill=(210, 220, 255, 255))
    for t in (0.25, 0.5, 0.75):
        y = 700 + (base - 700) * t
        wdt = 430 * t
        d.line([cx - wdt, y, cx + wdt, y], fill=(255, 255, 255, 160), width=3)
    sigil(img, cx, 1080, 150, col=(255, 150, 220), alpha=230)
    ridge(img, 1760, 40, (12, 5, 30, 255), 71)
    text_center(img, 240, "THE TEMPLE OF CHROME", 40, (230, 235, 255))
    return finish(img, 7)


def scene8():
    img = vgrad([(10, 4, 34), (50, 12, 88), (100, 26, 116), (22, 8, 48)]).convert("RGBA")
    img.alpha_composite(glow_layer((W, H), [
        (540, 600, 520, (255, 80, 200), 130), (200, 1100, 380, (60, 180, 255), 100),
        (880, 300, 300, (255, 190, 90), 80)]))
    img = add_stars(img, 560, 88, ymax=1500)
    planet(img, 830, 300, 110, (140, 220, 255), (60, 60, 160))
    ridge(img, 1560, 60, (16, 6, 36, 255), 81, glow=(120, 60, 200, 90))
    traveller(img, 540, 1560, 640, rim=(255, 140, 220))
    text_center(img, 280, "ASTRAL AGE", 110, (255, 240, 200))
    text_center(img, 420, "THE SERIES BEGINS", 40, (180, 235, 255))
    text_center(img, 1700, "FOLLOW FOR EPISODE ONE", 30, (220, 220, 240))
    return finish(img, 8)


SCENES_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]


def make_audio(path, dur=60.5, sr=44100):
    """Original synth-pad soundtrack: slow chord pads + pentatonic plucks + wind."""
    t = np.arange(int(dur * sr), dtype=np.float32) / sr
    # chord progression (Hz): Am9, Fmaj7, Cmaj7, G6 — 15.125s each
    chords = [
        [110.0, 164.81, 220.0, 261.63, 329.63],
        [87.31, 174.61, 220.0, 261.63, 329.63],
        [130.81, 164.81, 196.0, 246.94, 329.63],
        [98.0, 146.83, 196.0, 246.94, 329.63],
    ]
    mix = np.zeros_like(t)
    seg = dur / 4
    for ci, chord in enumerate(chords):
        a = ci * seg
        env = np.clip(np.minimum((t - a) / 3.0, (a + seg - t) / 4.0), 0, 1)
        env = np.where((t >= a) & (t < a + seg), env, 0.0)
        for f in chord:
            mix += 0.055 * np.sin(2 * np.pi * f * t + 0.3 * ci) * env
            mix += 0.02 * np.sin(2 * np.pi * f * 2 * t) * env
    # pentatonic plucks (A C D E G)
    rnd = random.Random(7)
    scale = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    tt = 2.0
    while tt < dur - 2:
        f = rnd.choice(scale)
        idx = int(tt * sr)
        ln = int(2.2 * sr)
        tt_env = np.exp(-np.arange(ln) / (sr * 0.55))
        mix[idx:idx + ln] += 0.10 * np.sin(2 * np.pi * f * np.arange(ln) / sr) * tt_env
        mix[idx:idx + ln] += 0.04 * np.sin(2 * np.pi * f * 2 * np.arange(ln) / sr) * tt_env
        tt += rnd.uniform(1.6, 3.4)
    # soft wind: lowpassed noise swells
    noise = np.random.RandomState(3).randn(len(t)).astype(np.float32)
    k = np.ones(400, dtype=np.float32) / 400
    wind = np.convolve(noise, k, mode="same") * 0.05
    swell = 0.6 + 0.4 * np.sin(2 * np.pi * t / 23.0)
    mix += wind * swell
    mix = np.tanh(mix * 1.4) * 0.8
    stereo = np.stack([mix, mix], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def main():
    os.makedirs(SCENES, exist_ok=True)
    for i, fn in enumerate(SCENES_FN):
        p = os.path.join(SCENES, f"scene-{i}.png")
        fn().save(p)
        print("scene", i, p)
    audio = os.path.join(OUT, "audio.wav")
    make_audio(audio)
    print("audio", audio)
    # Build video: slow zoom/pan per shot, 0.5s crossfades, 8s per shot -> 60.5s
    inputs = []
    filters = []
    for i in range(8):
        inputs += ["-loop", "1", "-t", "8", "-i", os.path.join(SCENES, f"scene-{i}.png")]
        zoom = "1+0.10*on/239" if i % 2 == 0 else "1.10-0.10*on/239"
        filters.append(
            f"[{i}:v]zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d=240:s=1080x1920:fps=30,format=yuv420p[v{i}]")
    chain = "[v0]"
    for i in range(1, 8):
        off = 7.5 * i
        chain += f"[v{i}]xfade=transition=fade:duration=0.5:offset={off:.1f}[x{i}];"
    chain = chain.rstrip(";")
    # rebuild chain properly: sequential xfades
    parts = []
    prev = "[v0]"
    for i in range(1, 8):
        off = 7.5 * i
        parts.append(f"{prev}[v{i}]xfade=transition=fade:duration=0.5:offset={off:.1f}[x{i}]")
        prev = f"[x{i}]"
    fc = ";".join(filters + parts)
    out = os.path.join(OUT, "video.mp4")
    cmd = ["ffmpeg", "-y"] + inputs + [
        "-i", audio, "-filter_complex", fc,
        "-map", "[x7]", "-map", "8:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("video", out)


if __name__ == "__main__":
    main()
