#!/usr/bin/env python3
"""Builds assets/profile-header.svg, the profile header.

The photo in assets/sunrise.webp fills the frame, darkened on the left so the name stays
readable, with a thin layer of mist drifting slowly across the valley. Pure SVG + CSS
animation, which GitHub plays inside README images. The photo and the font are embedded,
because GitHub does not load external files from inside an SVG.

Usage: python .github/scripts/build_header.py <fonts_dir>
       fonts_dir holds inter.woff2 (latin, variable)
Requires: pip install fonttools brotli
"""
import base64
import io
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
W, H = 1280, 420
BG, INK = "#0e1114", "#f3f1ec"
NAME = "Akhmad Noval Annur"
ROLE = "Full-stack developer"
FOCUS = "Go backends, React interfaces and applied AI"
SCHOOL = "Informatics, Telkom University Purwokerto"


def font_b64(path: Path, text: str) -> str:
    font = TTFont(path)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt"]
    sub = subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


inter = font_b64(Path(sys.argv[1]) / "inter.woff2", NAME + ROLE + FOCUS + SCHOOL)
photo = base64.b64encode((ROOT / "assets" / "sunrise.webp").read_bytes()).decode()

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">{NAME}</title>
<desc id="d">{ROLE}. {FOCUS}. {SCHOOL}.</desc>
<defs>
<style>
@font-face{{font-family:I;src:url(data:font/woff2;base64,{inter}) format('woff2');font-weight:100 900}}
text{{font-family:I,sans-serif;fill:{INK}}}
.name{{font-size:66px;font-weight:650;letter-spacing:-.035em}}
.role{{font-size:27px;font-weight:550;letter-spacing:-.015em}}
.sub{{font-size:19px;font-weight:400;fill-opacity:.78}}
.m1{{animation:drift 26s ease-in-out infinite alternate}}
.m2{{animation:drift 34s ease-in-out infinite alternate-reverse}}
@keyframes drift{{from{{transform:translateX(-70px)}}to{{transform:translateX(90px)}}}}
@media (prefers-reduced-motion:reduce){{.m1,.m2{{animation:none}}}}
</style>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<linearGradient id="shade" x1="0" x2="1"><stop offset="0" stop-color="{BG}" stop-opacity=".9"/><stop offset=".38" stop-color="{BG}" stop-opacity=".66"/><stop offset=".68" stop-color="{BG}" stop-opacity="0"/></linearGradient>
<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset=".62" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}" stop-opacity=".55"/></linearGradient>
<radialGradient id="mist"><stop offset="0" stop-color="#d9d2c4" stop-opacity=".2"/><stop offset="1" stop-color="#d9d2c4" stop-opacity="0"/></radialGradient>
</defs>
<g clip-path="url(#frame)">
<image href="data:image/webp;base64,{photo}" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice"/>
<ellipse class="m1" cx="700" cy="380" rx="420" ry="70" fill="url(#mist)"/>
<ellipse class="m2" cx="1120" cy="350" rx="300" ry="80" fill="url(#mist)"/>
<rect width="{W}" height="{H}" fill="url(#shade)"/>
<rect width="{W}" height="{H}" fill="url(#floor)"/>
<text class="name" x="61" y="196">{NAME}</text>
<text class="role" x="64" y="246">{ROLE}</text>
<text class="sub" x="64" y="284">{FOCUS}</text>
<text class="sub" x="64" y="312">{SCHOOL}</text>
</g>
</svg>"""

out = ROOT / "assets" / "profile-header.svg"
out.write_text(svg, encoding="utf-8")
print(out, f"{len(svg) / 1024:.0f} KB")
