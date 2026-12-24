#!/usr/bin/env python3
"""Builds assets/header.svg, the profile header.

Name and role on the left, topographic contour lines (real contours from a height field)
on the right. The lines draw themselves once when the image loads and then stay still.
Pure SVG + CSS animation, which GitHub plays inside README images. Fonts are subset and
embedded so the text looks the same everywhere.

Usage: python .github/scripts/build_header.py <fonts_dir>
       fonts_dir holds inter.woff2 and mono.woff2 (latin, variable)
Requires: pip install fonttools brotli numpy scikit-image
"""
import base64
import io
import math
import sys
from pathlib import Path

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
from skimage import measure

ROOT = Path(__file__).resolve().parents[2]
FONTS = Path(sys.argv[1])
W, H = 1280, 320
CHARS = "".join(chr(c) for c in range(32, 127)) + "—·°′’↗"

BG = "#14181d"
INK = "#eceff2"
LINE = "#8f9dab"
ACCENT = "#e6b981"


def font_b64(name: str) -> str:
    font = TTFont(FONTS / name)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    sub = subset.Subsetter(opts)
    sub.populate(text=CHARS)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


I, M = font_b64("inter.woff2"), font_b64("mono.woff2")


def catmull(p: np.ndarray, closed: bool) -> str:
    """Smooth curve through the points (Catmull-Rom -> cubic Béziers), whole-pixel precision."""
    n = len(p)
    out = [f"M{p[0][0]:.0f} {p[0][1]:.0f}"]
    for i in range(n - 1):
        p0 = p[i - 1] if i > 0 else (p[-2] if closed else p[0])
        p1, p2 = p[i], p[i + 1]
        p3 = p[i + 2] if i + 2 < n else (p[1] if closed else p[-1])
        c1, c2 = p1 + (p2 - p0) / 6, p2 - (p3 - p1) / 6
        out.append(f"C{c1[0]:.0f} {c1[1]:.0f} {c2[0]:.0f} {c2[1]:.0f} {p2[0]:.0f} {p2[1]:.0f}")
    return "".join(out)


# ---------------------------------------------------------------- terrain
PX, PY = 1000, 150  # summit
X0, X1, Y0, Y1 = 520, W + 40, -40, H + 40
STEP = 4
gx, gy = np.meshgrid(np.arange(X0, X1, STEP), np.arange(Y0, Y1, STEP))


def bump(cx, cy, sx, sy, h, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    dx, dy = gx - cx, gy - cy
    u, v = dx * c + dy * s, -dx * s + dy * c
    return h * np.exp(-((u / sx) ** 2 + (v / sy) ** 2))


rng = np.random.default_rng(11)
z = (
    bump(PX, PY, 190, 130, 1.0, 0.25)
    + bump(1185, 250, 120, 90, 0.55, -0.4)
    + bump(820, 300, 150, 80, 0.42, 0.2)
    + bump(1110, 60, 110, 70, 0.35)
    + bump(PX + 40, PY + 70, 260, 60, 0.18, 0.5)  # a ridge running down to the right
)
# gentle irregularity so the rings don't look like perfect ellipses
for k, amp in ((0.012, 0.05), (0.025, 0.025)):
    ph = rng.uniform(0, math.tau, 3)
    z += amp * (np.sin(gx * k + ph[0]) * np.cos(gy * k * 1.3 + ph[1]) + np.sin((gx + gy) * k * 0.7 + ph[2]))

LEVELS = np.linspace(0.12, 0.98, 15)
paths, contours = [], []
for li, lev in enumerate(LEVELS):
    t = li / (len(LEVELS) - 1)
    major = li % 4 == 0
    for c in measure.find_contours(z, lev):
        pts = np.column_stack([X0 + c[:, 1] * STEP, Y0 + c[:, 0] * STEP])
        length = float(np.hypot(*np.diff(pts, axis=0).T).sum())
        if length < 40:
            continue
        closed = bool(np.allclose(pts[0], pts[-1]))
        p = pts[::3]
        if closed and not np.allclose(p[0], p[-1]):
            p = np.vstack([p, p[:1]])
        if len(p) < 3:
            continue
        d = catmull(p, closed)
        op = 0.14 + 0.30 * t + (0.14 if major else 0)
        sw = 1.4 if major else 0.9
        L = int(length) + 20
        pid = f"p{len(paths)}"
        paths.append(f'<path id="{pid}" d="{d}"/>')
        contours.append(
            f'<use href="#{pid}" class="c" stroke-width="{sw}" stroke-opacity="{op:.2f}" '
            f'style="stroke-dasharray:{L};stroke-dashoffset:{L};animation-delay:{0.15 + (1 - t) * 0.9:.2f}s"/>'
        )

css = f"""
@font-face{{font-family:I;src:url(data:font/woff2;base64,{I}) format('woff2');font-weight:100 900}}
@font-face{{font-family:M;src:url(data:font/woff2;base64,{M}) format('woff2');font-weight:100 800}}
.name{{font:650 62px I;letter-spacing:-.035em;fill:{INK}}}
.role{{font:500 23px I;letter-spacing:-.01em;fill:{INK};fill-opacity:.86}}
.meta{{font:400 17px I;fill:{INK};fill-opacity:.6}}
.place{{font:400 13px M;fill:{INK};fill-opacity:.75}}
.c{{fill:none;stroke:{LINE};stroke-linecap:round;animation:draw 2.6s cubic-bezier(.3,.6,.2,1) forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.fade{{animation:fade .9s ease both}}
@keyframes fade{{from{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.c{{stroke-dashoffset:0!important}}}}
"""

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">Akhmad Noval Annur</title>
<desc id="d">Full-stack developer working on Go backends, React interfaces and applied AI. Informatics student at Telkom University Purwokerto.</desc>
<defs>
<style>{css}</style>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<linearGradient id="fadeL" x1="0" x2="1"><stop offset=".48" stop-color="#fff" stop-opacity="0"/><stop offset=".74" stop-color="#fff"/></linearGradient>
<mask id="mapmask"><rect width="{W}" height="{H}" fill="url(#fadeL)"/></mask>
{"".join(paths)}
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="{BG}"/>
<g mask="url(#mapmask)">{"".join(contours)}</g>
<g class="fade" style="animation-delay:1.2s">
  <circle cx="{PX}" cy="{PY}" r="5" fill="{ACCENT}"/>
  <text class="place" x="{PX + 16}" y="{PY + 4.5}" stroke="{BG}" stroke-width="6" stroke-linejoin="round" paint-order="stroke">Purwokerto, Indonesia</text>
</g>
<text class="name" x="61" y="140">Akhmad Noval Annur</text>
<text class="role" x="64" y="190">Full-stack developer. Go backends, React interfaces, applied AI.</text>
<text class="meta" x="64" y="224">Informatics student at Telkom University Purwokerto</text>
</g>
</svg>"""

out = ROOT / "assets" / "header.svg"
out.write_text(svg, encoding="utf-8")
print(out, f"{len(svg) / 1024:.0f} KB, {len(contours)} contour paths")
