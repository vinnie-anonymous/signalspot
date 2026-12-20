"""
Generates the looping "networking" background video for the SignalSpot home page.

    pip install -r tools/requirements.txt
    python tools/make_hero_video.py

Output: static/media/hero-network.mp4 (the video) and static/media/hero-poster.jpg (first frame).

How it works (so you can explain it): a small graph of nodes is drawn frame by frame with OpenCV.
Every movement is a sine wave with a whole number of cycles per loop, so the last frame flows
straight into the first one and the loop has no visible jump. A blurred copy of the bright
elements is added back on top to create the glow.
"""
import math
import random
from pathlib import Path

import cv2
import imageio
import numpy as np

# ---- settings you can change -------------------------------------------------
W, H = 1280, 640          # video size
FPS = 24
SECONDS = 10              # loop length
N_NODES = 44              # ordinary devices
N_HUBS = 5                # routers (orange, with pulsing rings; max 5 fixed spots)
MAX_LINK = 230            # longest link drawn, in pixels
SEED = 11
TURQUOISE = (8, 207, 194)    # RGB, sampled from the logo
MINT = (190, 255, 250)
ORANGE = (253, 94, 60)
DEEP_A, DEEP_B = (9, 17, 31), (22, 50, 86)   # background gradient: deep navy
CRF = "29"                # video quality: lower = better and bigger
# -------------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "static" / "media"
FRAMES = FPS * SECONDS
TAU = 2 * math.pi
rng = random.Random(SEED)


def make_background():
    """Diagonal deep-navy gradient with a soft vignette."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip((x / W) * 0.55 + (y / H) * 0.45, 0, 1)[..., None]
    bg = np.array(DEEP_A, np.float32) * (1 - t) + np.array(DEEP_B, np.float32) * t
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)[..., None]
    return np.clip(bg * (1.08 - 0.35 * np.clip(d, 0, 1.2)), 0, 255)


BACKGROUND = make_background()


HUB_SPOTS = [(0.14, 0.36), (0.36, 0.72), (0.52, 0.26), (0.74, 0.70), (0.90, 0.30)]
placed = []


def spread_point():
    """Pick the random point that is farthest from the nodes placed so far (even spacing)."""
    best, best_d = None, -1
    for _ in range(25):
        p = (rng.uniform(50, W - 50), rng.uniform(45, H - 45))
        d = min((math.dist(p, q) for q in placed), default=1e9)
        if d > best_d:
            best, best_d = p, d
    return best


class Node:
    def __init__(self, hub=False, index=0):
        self.hub = hub
        if hub:
            hx, hy = HUB_SPOTS[index]
            self.x0 = hx * W + rng.uniform(-30, 30)
            self.y0 = hy * H + rng.uniform(-30, 30)
        else:
            self.x0, self.y0 = spread_point()
        placed.append((self.x0, self.y0))
        self.ax = rng.uniform(14, 46)
        self.ay = rng.uniform(14, 46)
        self.kx = rng.choice([1, 1, 2])         # whole cycles per loop => seamless loop
        self.ky = rng.choice([1, 2, 2])
        self.px = rng.uniform(0, TAU)
        self.py = rng.uniform(0, TAU)
        self.size = rng.uniform(2.5, 4.2) if not hub else 7.5

    def pos(self, f):
        a = TAU * f / FRAMES
        return (self.x0 + self.ax * math.sin(self.kx * a + self.px),
                self.y0 + self.ay * math.sin(self.ky * a + self.py))


nodes = [Node(hub=True, index=i) for i in range(N_HUBS)] + [Node() for _ in range(N_NODES)]

# Permanent links: each node connects to its 3 nearest neighbours, and each device also to a hub.
edges = set()
for i, n in enumerate(nodes):
    dists = sorted(((math.dist((n.x0, n.y0), (m.x0, m.y0)), j) for j, m in enumerate(nodes) if j != i))
    for d, j in dists[:3]:
        if d < MAX_LINK:
            edges.add((min(i, j), max(i, j)))
    if not n.hub:
        hub = min(range(N_HUBS), key=lambda h: math.dist((n.x0, n.y0), (nodes[h].x0, nodes[h].y0)))
        if math.dist((n.x0, n.y0), (nodes[hub].x0, nodes[hub].y0)) < MAX_LINK * 1.3:
            edges.add((min(i, hub), max(i, hub)))
edges = sorted(edges)

# Data packets that travel along links. `laps` whole trips per loop => seamless loop.
packets = []
for _ in range(38):
    a, b = rng.choice(edges)
    packets.append({"a": a, "b": b, "u0": rng.random(), "laps": rng.choice([1, 1, 2]),
                    "dir": rng.choice([1, -1]), "color": rng.choice([MINT, MINT, TURQUOISE, ORANGE])})


def scale(color, k):
    return tuple(int(c * k) for c in color)


def render(f):
    layer = np.zeros((H, W, 3), np.uint8)       # bright things that will also glow
    pos = [n.pos(f) for n in nodes]

    # Links
    for a, b in edges:
        pa, pb = pos[a], pos[b]
        length = math.dist(pa, pb)
        k = max(0.18, 0.55 - length / 700)       # long links fade out
        cv2.line(layer, (int(pa[0]), int(pa[1])), (int(pb[0]), int(pb[1])), scale(TURQUOISE, k), 1, cv2.LINE_AA)

    # Pulsing signal rings around the routers (3 pulses per loop, 1/3 of the loop apart)
    for h in range(N_HUBS):
        cx, cy = int(pos[h][0]), int(pos[h][1])
        for p in range(3):
            phase = ((f / FRAMES) * 3 + p / 3 + h * 0.17) % 1.0
            radius = int(10 + phase * 120)
            cv2.circle(layer, (cx, cy), radius, scale(ORANGE, (1 - phase) ** 1.8 * 0.6), 2, cv2.LINE_AA)

    # Packets (a bright head with a short fading tail)
    for pk in packets:
        pa, pb = pos[pk["a"]], pos[pk["b"]]
        for tail in range(6):
            u = (pk["u0"] + pk["dir"] * (pk["laps"] * f / FRAMES - tail * 0.012)) % 1.0
            x = pa[0] + (pb[0] - pa[0]) * u
            y = pa[1] + (pb[1] - pa[1]) * u
            cv2.circle(layer, (int(x), int(y)), 3 if tail == 0 else 2, scale(pk["color"], 1 - tail * 0.16), -1, cv2.LINE_AA)

    # Nodes
    for n, (x, y) in zip(nodes, pos):
        if n.hub:
            cv2.circle(layer, (int(x), int(y)), int(n.size + 3), scale(ORANGE, 0.35), -1, cv2.LINE_AA)
            cv2.circle(layer, (int(x), int(y)), int(n.size), ORANGE, -1, cv2.LINE_AA)
            cv2.circle(layer, (int(x), int(y)), 2, (255, 244, 214), -1, cv2.LINE_AA)
        else:
            cv2.circle(layer, (int(x), int(y)), int(round(n.size)), MINT, -1, cv2.LINE_AA)

    glow = cv2.GaussianBlur(layer, (0, 0), 9).astype(np.float32)
    frame = BACKGROUND + layer.astype(np.float32) + glow * 1.5
    return np.clip(frame, 0, 255).astype(np.uint8)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Sanity check for a seamless loop: the frame after the last one must equal the first one.
    # (tiny rounding differences of a pixel are invisible, so we compare the average difference.)
    diff = np.abs(render(0).astype(np.int16) - render(FRAMES).astype(np.int16)).mean()
    assert diff < 0.5, f"loop is not seamless (difference {diff:.3f})"

    cv2.imwrite(str(OUT_DIR / "hero-poster.jpg"), cv2.cvtColor(render(0), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 80])

    writer = imageio.get_writer(
        str(OUT_DIR / "hero-network.mp4"), fps=FPS, codec="libx264", quality=None, macro_block_size=None,
        ffmpeg_params=["-crf", CRF, "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an"])
    for f in range(FRAMES):
        writer.append_data(render(f))
    writer.close()
    size = (OUT_DIR / "hero-network.mp4").stat().st_size / 1_000_000
    print(f"Done: {FRAMES} frames, {SECONDS}s loop, {size:.2f} MB -> {OUT_DIR}")


if __name__ == "__main__":
    main()
