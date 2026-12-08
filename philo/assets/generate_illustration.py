#!/usr/bin/env python3
"""
generate_illustration.py: draws dining_philosophers_deadlock.svg

The cover image of this project: the dining philosophers at a marble table inside
the hall of Raphael's fresco "The School of Athens" (1509-1511). Plato and Aristotle
fight over the same fork and cry out "ἀπορία!" (aporia, "no way through"): DEADLOCK!

How it was made (AI-assisted, with Claude by Anthropic):
  * Source: public-domain photo of the fresco on Wikimedia Commons,
    "The School of Athens by Raffaello Sanzio da Urbino in Vatican-Chroma denoise version.jpg"
    (20111 x 13936 px), https://commons.wikimedia.org/wiki/File:The_School_of_Athens_by_Raffaello_Sanzio_da_Urbino_in_Vatican-Chroma_denoise_version.jpg
  * source/hall.jpg: the crowd-free upper part of the fresco (vaults, Apollo, Athena),
    crop box in 1/12.57 scale units (290,170)-(1310,625), resized to 1600 px wide.
  * source/<philosopher>.png: the five figures cut out of the fresco with OpenCV
    GrabCut seeded by hand-drawn outlines. Aristotle is mirrored so that he faces Plato.
    The faces are Raphael's: only cropped, mirrored and scaled.
  * Everything else (floor, marble table, plates, forks, speech bubbles, text) is drawn
    here as SVG.

Usage:
  python3 generate_illustration.py [source_dir] [out.svg]
  # PNG render, e.g. with headless Chrome:
  google-chrome --headless=new --hide-scrollbars --window-size=1600,1200 \
      --screenshot=dining_philosophers_deadlock.png dining_philosophers_deadlock.svg
"""
import base64
import math
import os
import random
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "source")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "dining_philosophers_deadlock.svg")

W, H = 1600, 1200
SERIF = "Georgia, 'Palatino Linotype', 'Book Antiqua', 'Times New Roman', serif"
random.seed(7)
out = []
add = out.append


def data_uri(name):
    path = os.path.join(SRC, name)
    mime = "image/png" if name.endswith(".png") else "image/jpeg"
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def png_size(name):
    with open(os.path.join(SRC, name), "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


# ------------------------------------------------------------------ figures
# k: display px per cut-out px. (x, y): top-left of the cut-out on the canvas.
FIG = {
    "aristotle":  dict(k=0.80, x=330, y=392),
    "plato":      dict(k=0.80, x=664, y=380),
    "socrates":   dict(k=0.80, x=1032, y=384),
    "heraclitus": dict(k=1.00, x=-40, y=None),   # y=None: bottom on the canvas edge
    "diogenes":   dict(k=1.00, x=1115, y=None),
}
for name, f in FIG.items():
    w, h = png_size(f"{name}.png")
    f["w"], f["h"] = w * f["k"], h * f["k"]
    if f["y"] is None:
        f["y"] = H - f["h"] + 2


def fig_pt(name, px, py):
    """Canvas point of a pixel of a cut-out."""
    f = FIG[name]
    return f["x"] + px * f["k"], f["y"] + py * f["k"]


def use_fig(name, clip=None):
    c = f' clip-path="url(#{clip})"' if clip else ""
    return f'<use href="#img_{name}"{c}/>'


# ------------------------------------------------------------------ props
def fork_shape():
    return ('<g>'
            '<rect x="-48" y="-3.2" width="62" height="6.4" rx="3.2" fill="url(#silver)" stroke="#55585f" stroke-width=".8"/>'
            '<path d="M12,-3 C20,-3 22,-9 30,-9 L30,9 C22,9 20,3 12,3Z" fill="url(#silver)" stroke="#55585f" stroke-width=".8"/>'
            '<g fill="url(#silver)" stroke="#55585f" stroke-width=".7">'
            '<rect x="29" y="-9" width="28" height="3.4" rx="1.7"/>'
            '<rect x="29" y="-3.9" width="28" height="3.2" rx="1.6"/>'
            '<rect x="29" y=".7" width="28" height="3.2" rx="1.6"/>'
            '<rect x="29" y="5.6" width="28" height="3.4" rx="1.7"/></g>'
            '<rect x="-44" y="-1.6" width="50" height="1.2" fill="#fff" opacity=".8"/>'
            '</g>')


def fork_between(x1, y1, x2, y2, extra=0.0):
    """A fork whose handle end is at (x1,y1) and tine tips at (x2,y2)."""
    L = math.hypot(x2 - x1, y2 - y1)
    s = L / 105.0
    a = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return (f'<g transform="translate({x1:.1f},{y1:.1f}) rotate({a:.1f}) scale({s:.3f}) translate(48,0)">'
            f'{fork_shape()}</g>')


def table_fork(x, y, rot, sq=0.42, scale=1.0):
    return (f'<g transform="translate({x},{y}) scale({scale},{scale*sq}) rotate({rot})">'
            '<g transform="translate(4,10)" opacity=".28" filter="url(#soft)"><rect x="-48" y="-7" width="106" height="14" rx="7"/></g>'
            f'{fork_shape()}</g>')


def spaghetti(cx, cy, rx, ry, n, clip_id, width=2.4, seed=None):
    if seed is not None:
        random.seed(seed)

    def pt():
        a = random.uniform(0, 2 * math.pi)
        r = math.sqrt(random.uniform(0, 1))
        return cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
    paths = []
    for _ in range(n):
        x, y = pt()
        d = f"M{x:.1f},{y:.1f}"
        for _ in range(random.randint(3, 5)):
            (qx, qy), (ex, ey) = pt(), pt()
            d += f" Q{qx:.1f},{qy:.1f} {ex:.1f},{ey:.1f}"
        paths.append(d)
    s = f'<g clip-path="url(#{clip_id})" fill="none" stroke-linecap="round">'
    s += "".join(f'<path d="{d}" stroke="#b07a1e" stroke-width="{width+1.6}"/>' for d in paths)
    s += "".join(f'<path d="{d}" stroke="#f3cd6a" stroke-width="{width}"/>' for d in paths)
    s += "".join(f'<path d="{d}" stroke="#fff1bf" stroke-width="{width*0.35}" opacity=".8"/>' for d in paths[::3])
    return s + "</g>"


def sauce(cx, cy, s=1.0):
    r = f'<ellipse cx="{cx}" cy="{cy}" rx="{22*s}" ry="{10*s}" fill="#a3261b" opacity=".9"/>'
    r += f'<ellipse cx="{cx-3*s}" cy="{cy-2*s}" rx="{14*s}" ry="{6*s}" fill="#c9392a"/>'
    for dx, dy in ((-8, -3), (7, -1), (0, 3)):
        r += f'<circle cx="{cx+dx*s}" cy="{cy+dy*s-4*s}" r="{6*s}" fill="url(#meat)"/>'
    r += f'<path d="M{cx+10*s},{cy-12*s} q{6*s},{-6*s} {12*s},{-2*s} q{-6*s},{5*s} {-12*s},{2*s}z" fill="#3f8a3a"/>'
    return r


_plate_n = [0]


def plate(cx, cy, s=1.0, amount=1.0):
    _plate_n[0] += 1
    cid = f"pl{_plate_n[0]}"
    r = f'<clipPath id="{cid}"><ellipse cx="{cx}" cy="{cy}" rx="{44*s}" ry="{17*s}"/></clipPath>'
    r += f'<ellipse cx="{cx+6*s}" cy="{cy+9*s}" rx="{66*s}" ry="{24*s}" fill="#5a4630" opacity=".25" filter="url(#soft)"/>'
    r += f'<ellipse cx="{cx}" cy="{cy}" rx="{64*s}" ry="{25*s}" fill="url(#porcelain)" stroke="#8c7a63" stroke-width="1.2"/>'
    r += f'<ellipse cx="{cx}" cy="{cy}" rx="{57*s}" ry="{21.5*s}" fill="none" stroke="#3d5a8a" stroke-width="1.4" stroke-dasharray="3 4" opacity=".7"/>'
    r += f'<ellipse cx="{cx}" cy="{cy+1}" rx="{46*s}" ry="{18*s}" fill="#e9e0cf"/>'
    if amount > 0:
        r += spaghetti(cx, cy - 2 * s, 40 * s * amount, 14 * s * amount, int(14 * amount), cid)
        r += sauce(cx, cy - 4 * s, 0.8 * s * amount)
    return r


def caption(x, y, text, color="#3a2414", size=24, anchor="middle"):
    return (f'<text x="{x}" y="{y}" font-family="{SERIF}" font-size="{size}" font-style="italic" '
            f'text-anchor="{anchor}" fill="{color}" stroke="#fbf3e2" stroke-width="5" stroke-linejoin="round" '
            f'paint-order="stroke">{text}</text>')


# ------------------------------------------------------------------ document
add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
add("<title>The Dining Philosophers: ἀπορία (deadlock)</title>")
add("<defs>")
add(f'<image id="img_hall" href="{data_uri("hall.jpg")}" width="1600" height="714" preserveAspectRatio="none"/>')
for name, f in FIG.items():
    add(f'<image id="img_{name}" href="{data_uri(name + ".png")}" x="{f["x"]:.1f}" y="{f["y"]:.1f}" '
        f'width="{f["w"]:.1f}" height="{f["h"]:.1f}" preserveAspectRatio="none"/>')
add('''
<linearGradient id="marble" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#fbf7ee"/><stop offset=".5" stop-color="#ece4d4"/><stop offset="1" stop-color="#d6cbb5"/>
</linearGradient>
<radialGradient id="tableTop" cx="38%" cy="30%" r="80%">
  <stop offset="0" stop-color="#fffdf7"/><stop offset=".55" stop-color="#efe8da"/><stop offset="1" stop-color="#cfc3ab"/>
</radialGradient>
<linearGradient id="drum" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#f3ecdd"/><stop offset=".35" stop-color="#e3d8c2"/><stop offset=".8" stop-color="#b9ab90"/><stop offset="1" stop-color="#9d8f74"/>
</linearGradient>
<linearGradient id="rim" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#e9dfca"/><stop offset=".4" stop-color="#d9cdb3"/><stop offset="1" stop-color="#a99a7c"/>
</linearGradient>
<linearGradient id="step" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#efe6d3"/><stop offset="1" stop-color="#c9bba0"/>
</linearGradient>
<radialGradient id="porcelain" cx="45%" cy="35%" r="70%">
  <stop offset="0" stop-color="#fffaf0"/><stop offset=".8" stop-color="#e6dccb"/><stop offset="1" stop-color="#bfae94"/>
</radialGradient>
<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#f6f7f9"/><stop offset=".5" stop-color="#aeb2ba"/><stop offset="1" stop-color="#6b6f78"/>
</linearGradient>
<radialGradient id="meat" cx="35%" cy="35%" r="70%">
  <stop offset="0" stop-color="#a0603a"/><stop offset="1" stop-color="#4b2412"/>
</radialGradient>
<radialGradient id="sun" cx="22%" cy="20%" r="90%">
  <stop offset="0" stop-color="#fff4d6" stop-opacity=".22"/><stop offset=".6" stop-color="#fff4d6" stop-opacity="0"/>
</radialGradient>
<radialGradient id="vignette" cx="50%" cy="52%" r="75%">
  <stop offset=".62" stop-color="#2a1a0c" stop-opacity="0"/><stop offset="1" stop-color="#2a1a0c" stop-opacity=".55"/>
</radialGradient>
<linearGradient id="bubble" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fffaf0"/><stop offset="1" stop-color="#f1e6cf"/>
</linearGradient>
<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5"/></filter>
<filter id="shadow" x="-10%" y="-10%" width="130%" height="130%">
  <feGaussianBlur in="SourceAlpha" stdDeviation="6"/><feOffset dx="8" dy="6"/>
  <feComponentTransfer><feFuncA type="linear" slope=".35"/></feComponentTransfer>
  <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="veins" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency=".006 .018" numOctaves="5" seed="11" result="n"/>
  <feColorMatrix in="n" type="matrix" values="0 0 0 0 .42  0 0 0 0 .40  0 0 0 0 .38  1 0 0 0 0" result="a"/>
  <feComponentTransfer in="a"><feFuncA type="table" tableValues="0 0 0 0 0 .9 0 0 0 0 0"/></feComponentTransfer>
</filter>
<filter id="grain" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="3"/>
  <feColorMatrix values="0 0 0 0 .3  0 0 0 0 .22  0 0 0 0 .12  0 0 0 .08 0"/>
</filter>
<pattern id="meander" width="48" height="34" patternUnits="userSpaceOnUse">
  <rect width="48" height="34" fill="#c9a24c"/>
  <path d="M0,29 H40 V5 H8 V21 H32 V13 H16" fill="none" stroke="#3b2a14" stroke-width="3.2"/>
  <path d="M40,29 H48" stroke="#3b2a14" stroke-width="3.2"/>
</pattern>
<clipPath id="tableClip"><ellipse cx="800" cy="832" rx="492" ry="166"/></clipPath>
''')
# hands are drawn a second time on top of the forks they grip
ax, ay = fig_pt("aristotle", 0, 0)
add(f'<clipPath id="clipAriHand"><path d="M{ax+258},{ay+200} l60,-10 l30,30 l-10,40 l-70,4 z"/></clipPath>')
add(f'<clipPath id="clipPlatoHand"><rect x="{fig_pt("plato", 0, 0)[0]+4}" y="{fig_pt("plato", 0, 0)[1]+62}" width="52" height="58" rx="10"/></clipPath>')
sx, sy = fig_pt("socrates", 0, 0)
add(f'<clipPath id="clipSocHands"><rect x="{sx-2}" y="{sy+212}" width="62" height="64" rx="12"/></clipPath>')
add("</defs>")

# ------------------------------------------------------------------ the hall (real fresco)
add('<rect width="1600" height="1200" fill="#d8cdb6"/>')
add('<use href="#img_hall"/>')

# ------------------------------------------------------------------ marble pavement in the fresco's pattern
HOR, F, HC = 470.0, 1200.0, 1.0


def proj(X, Z):
    return 800 + F * X / Z, HOR + F * HC / Z


add('<rect x="0" y="700" width="1600" height="500" fill="#efe7d6"/>')
tile = 0.42
zs = [F * HC / (1200 - HOR) - 0.2]
while zs[-1] < F * HC / (712 - HOR):
    zs.append(zs[-1] + tile)
for i in range(len(zs) - 1):
    z0, z1 = zs[i], zs[i + 1]
    for j in range(-6, 6):
        X0, X1 = j * tile, (j + 1) * tile
        def quad(a0, a1, b0, b1, fill, op=1.0):
            p = [proj(a0, b0), proj(a1, b0), proj(a1, b1), proj(a0, b1)]
            d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in p) + "Z"
            return f'<path d="{d}" fill="{fill}" opacity="{op}"/>'
        m = tile * 0.12
        add(quad(X0, X1, z0, z1, "#b39089", .75))                       # mauve frame
        add(quad(X0 + m, X1 - m, z0 + m, z1 - m, "#f4eee2"))            # white field
        n = tile * 0.33
        add(quad(X0 + n, X1 - n, z0 + n, z1 - n, "#c4a59b" if (i + j) % 2 else "#a8a9ad", .75))
add('<rect x="0" y="700" width="1600" height="500" fill="url(#sun)"/>')
# top step: the landing where the fresco's figures stand
add('<rect x="0" y="690" width="1600" height="26" fill="url(#step)"/>')
add('<rect x="0" y="714" width="1600" height="6" fill="#8d7c62" opacity=".45"/>')
add('<rect x="0" y="690" width="1600" height="2" fill="#fffaf0" opacity=".8"/>')

# ------------------------------------------------------------------ back row (behind the table)
add(use_fig("aristotle"))
add(use_fig("socrates"))
add(use_fig("plato"))

# ------------------------------------------------------------------ marble table with Greek-key rim
CX, CY, RX, RY = 800, 832, 492, 166
add(f'<ellipse cx="{CX+30}" cy="1105" rx="330" ry="40" fill="#4a3824" opacity=".35" filter="url(#soft)"/>')
# drum base
add(f'<path d="M{CX-250},{CY+120} V1080 A250,40 0 0 0 {CX+250},1080 V{CY+120}Z" fill="url(#drum)"/>')
add(f'<path d="M{CX-250},1050 A250,40 0 0 0 {CX+250},1050" fill="none" stroke="#8c7c60" stroke-width="2" opacity=".6"/>')
add(f'<path d="M{CX-270},1080 A270,44 0 0 0 {CX+270},1080 V1095 A270,44 0 0 1 {CX-270},1095Z" fill="#cdbfa3"/>')
for i in range(-5, 6):   # fluting
    x = CX + i * 44
    add(f'<path d="M{x},{CY+150} V{1070 + 6*math.cos(i/5)}" stroke="#9d8f74" stroke-opacity=".35" stroke-width="3"/>')
# rim (side of the slab) with the meander band
add(f'<path d="M{CX-RX},{CY} V{CY+36} A{RX},{RY} 0 0 0 {CX+RX},{CY+36} V{CY}Z" fill="url(#rim)"/>')
add(f'<path d="M{CX-RX+6},{CY+6} V{CY+30} A{RX-6},{RY-4} 0 0 0 {CX+RX-6},{CY+30} V{CY+6} A{RX-6},{RY-4} 0 0 1 {CX-RX+6},{CY+6}Z" fill="url(#meander)" opacity=".92"/>')
add(f'<path d="M{CX-RX},{CY+36} A{RX},{RY} 0 0 0 {CX+RX},{CY+36}" fill="none" stroke="#7c6a4c" stroke-width="2"/>')
add(f'<path d="M{CX-RX+40},{CY+20} A{RX},{RY} 0 0 0 {CX+RX-40},{CY+20}" fill="none" stroke="#000" stroke-opacity=".12" stroke-width="40" clip-path="url(#tableClip)"/>')
# top
add(f'<ellipse cx="{CX}" cy="{CY}" rx="{RX}" ry="{RY}" fill="url(#tableTop)"/>')
add(f'<ellipse cx="{CX}" cy="{CY}" rx="{RX}" ry="{RY}" filter="url(#veins)" clip-path="url(#tableClip)" opacity=".5"/>')
add(f'<ellipse cx="{CX}" cy="{CY}" rx="{RX-3}" ry="{RY-2}" fill="none" stroke="#fffdf8" stroke-width="3" opacity=".9"/>')
add(f'<ellipse cx="{CX}" cy="{CY}" rx="{RX}" ry="{RY}" fill="none" stroke="#9d8f74" stroke-width="1.5"/>')

# plates (Socrates' plate is half eaten)
PLATES = {"aristotle": (540, 735), "plato": (812, 712), "socrates": (1080, 735),
          "heraclitus": (520, 880), "diogenes": (1090, 885)}
for name, (x, y) in PLATES.items():
    add(plate(x, y, s=1.05, amount=0.6 if name == "socrates" else 1.0))

# forks: two still lie on the table; dashed marks show where the taken ones lay
add(table_fork(380, 815, 160))
add(table_fork(800, 930, 95))
for (x, y) in ((680, 712), (948, 712), (1205, 812)):
    add(f'<ellipse cx="{x}" cy="{y}" rx="30" ry="8" fill="none" stroke="#8c6a3a" stroke-opacity=".55" stroke-width="1.6" stroke-dasharray="4 4"/>')

# ------------------------------------------------------------------ the disputed fork: Aristotle (palm down) vs Plato (pointing up)
hx, hy = fig_pt("aristotle", 361, 278)       # Aristotle's palm
px_, py_ = fig_pt("plato", 37, 100)          # Plato's fist
dx, dy = px_ - hx, py_ - hy
L = math.hypot(dx, dy)
ux, uy = dx / L, dy / L
add(fork_between(hx - ux * 22, hy - uy * 22, px_ + ux * 52, py_ + uy * 52))
add(use_fig("aristotle", "clipAriHand"))
add(use_fig("plato", "clipPlatoHand"))
# tug-of-war marks
mx, my = (hx + px_) / 2, (hy + py_) / 2
add('<g stroke="#c0392b" stroke-width="3.2" stroke-linecap="round">')
for a in (-150, -120, -60, -30, 30, 150):
    t = math.radians(a)
    add(f'<line x1="{mx + 26*math.cos(t):.0f}" y1="{my + 26*math.sin(t):.0f}" x2="{mx + 42*math.cos(t):.0f}" y2="{my + 42*math.sin(t):.0f}"/>')
add("</g>")

# ------------------------------------------------------------------ Socrates eats with two forks
s1 = fig_pt("socrates", 20, 300)
s2 = fig_pt("socrates", 45, 320)
add(fork_between(s1[0] + 18, s1[1] + 14, s1[0] - 48, s1[1] - 78))
add(fork_between(s2[0] - 6, s2[1] - 10, PLATES["socrates"][0] + 6, PLATES["socrates"][1] - 6))
tx, ty = s1[0] - 44, s1[1] - 82
add('<g fill="none" stroke-linecap="round">'
    f'<ellipse cx="{tx}" cy="{ty}" rx="15" ry="11" stroke="#b07a1e" stroke-width="4"/>'
    f'<ellipse cx="{tx}" cy="{ty}" rx="15" ry="11" stroke="#f3cd6a" stroke-width="2.6"/>'
    f'<ellipse cx="{tx}" cy="{ty+1}" rx="10" ry="7" stroke="#f3cd6a" stroke-width="2.4"/>'
    f'<path d="M{tx-8},{ty+9} q-6,18 3,34" stroke="#f3cd6a" stroke-width="2.2"/>'
    f'<path d="M{tx+7},{ty+9} q9,16 0,30" stroke="#f3cd6a" stroke-width="2.2"/></g>')
add(f'<circle cx="{tx+3}" cy="{ty-2}" r="4" fill="#c9392a"/>')
add(use_fig("socrates", "clipSocHands"))

# ------------------------------------------------------------------ front corners
add(f'<g filter="url(#shadow)">{use_fig("heraclitus")}</g>')
add(f'<g filter="url(#shadow)">{use_fig("diogenes")}</g>')

# ------------------------------------------------------------------ speech: ἀπορία!
ahx, ahy = fig_pt("aristotle", 250, 80)      # near Aristotle's mouth
phx, phy = fig_pt("plato", 200, 95)          # near Plato's mouth
BX, BY, BW, BH = 520, 168, 330, 150
add('<g filter="url(#shadow)">')
add(f'<path d="M{BX+70},{BY+BH-4} L{ahx+18:.0f},{ahy-34:.0f} L{BX+120},{BY+BH-4}Z" fill="url(#bubble)" stroke="#5a3c1c" stroke-width="2.5" stroke-linejoin="round"/>')
add(f'<path d="M{BX+BW-120},{BY+BH-4} L{phx-10:.0f},{phy-40:.0f} L{BX+BW-70},{BY+BH-4}Z" fill="url(#bubble)" stroke="#5a3c1c" stroke-width="2.5" stroke-linejoin="round"/>')
add(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="60" fill="url(#bubble)" stroke="#5a3c1c" stroke-width="2.5"/>')
add(f'<rect x="{BX+66}" y="{BY+BH-8}" width="58" height="12" fill="#f1e6cf"/>')
add(f'<rect x="{BX+BW-124}" y="{BY+BH-8}" width="58" height="12" fill="#f1e6cf"/>')
add("</g>")
add(f'<text x="{BX+BW/2}" y="{BY+70}" font-family="{SERIF}" font-size="60" font-weight="bold" font-style="italic" text-anchor="middle" fill="#3a2414">ἀπορία!</text>')
add(f'<text x="{BX+BW/2}" y="{BY+98}" font-family="{SERIF}" font-size="17" font-style="italic" text-anchor="middle" fill="#6b4e24">aporia · “no way through”</text>')
add(f'<text x="{BX+BW/2}" y="{BY+132}" font-family="{SERIF}" font-size="30" font-weight="bold" letter-spacing="4" text-anchor="middle" fill="#b0281c">DEADLOCK!</text>')

# ------------------------------------------------------------------ Heraclitus thinks: πάντα ῥεῖ
hhx, hhy = fig_pt("heraclitus", 210, 20)
add('<g fill="url(#bubble)" stroke="#5a3c1c" stroke-width="2" filter="url(#shadow)">'
    f'<circle cx="{hhx+70:.0f}" cy="{hhy-22:.0f}" r="8"/><circle cx="{hhx+92:.0f}" cy="{hhy-52:.0f}" r="12"/>'
    '<path d="M70,640 C40,640 40,590 80,588 C80,550 140,540 160,565 C180,535 250,540 255,575 '
    'C295,575 300,630 262,640 C262,668 205,675 190,655 C170,675 105,672 100,650 C85,655 70,650 70,640Z" '
    f'transform="translate({hhx-50:.0f},{hhy-210:.0f}) translate(-70,-540)"/></g>')
cbx, cby = hhx - 50 - 70 + 168, hhy - 210 - 540 + 613
add(f'<text x="{cbx:.0f}" y="{cby:.0f}" font-family="{SERIF}" font-size="28" font-style="italic" text-anchor="middle" fill="#3a2414">πάντα ῥεῖ</text>')
add(f'<text x="{cbx:.0f}" y="{cby+24:.0f}" font-family="{SERIF}" font-size="14" text-anchor="middle" fill="#6b4e24">everything flows…</text>')

# ------------------------------------------------------------------ Diogenes sleeps
dgx, dgy = fig_pt("diogenes", 290, 30)
add(f'<g font-family="{SERIF}" font-style="italic" font-weight="bold" fill="#2f4f86" stroke="#fbf3e2" stroke-width="4" paint-order="stroke">'
    f'<text x="{dgx+40:.0f}" y="{dgy-6:.0f}" font-size="26">z</text>'
    f'<text x="{dgx+64:.0f}" y="{dgy-34:.0f}" font-size="34">z</text>'
    f'<text x="{dgx+94:.0f}" y="{dgy-68:.0f}" font-size="46">Z</text></g>')

# ------------------------------------------------------------------ actions (the program's own log lines)
a_top = fig_pt("aristotle", 250, 0)
p_top = fig_pt("plato", 250, 0)
s_top = fig_pt("socrates", 190, 0)
add(caption(a_top[0] - 120, a_top[1] + 18, "has taken a fork"))
add(caption(p_top[0] + 60, p_top[1] - 16, "has taken a fork"))
add(caption(s_top[0] + 60, s_top[1] - 14, "is eating"))
add(caption(cbx, cby + 78, "is thinking"))
add(caption(dgx - 10, dgy - 92, "is sleeping"))

# ------------------------------------------------------------------ title, carved on a stone plaque
add('<g filter="url(#shadow)">'
    '<rect x="430" y="26" width="740" height="92" rx="6" fill="url(#marble)" stroke="#9d8f74" stroke-width="2"/>'
    '<rect x="442" y="38" width="716" height="68" rx="3" fill="none" stroke="#b8a47e" stroke-width="1.5"/></g>')
add(f'<text x="801" y="91" font-family="{SERIF}" font-size="40" letter-spacing="6" text-anchor="middle" fill="#fffaf0">THE DINING PHILOSOPHERS</text>')
add(f'<text x="800" y="89" font-family="{SERIF}" font-size="40" letter-spacing="6" text-anchor="middle" fill="#5a4630">THE DINING PHILOSOPHERS</text>')

# ------------------------------------------------------------------ finish
add('<rect width="1600" height="1200" fill="url(#vignette)"/>')
add('<rect width="1600" height="1200" filter="url(#grain)"/>')
add(caption(800, 1186, 'after Raphael, “The School of Athens” (1509–1511) · figures and hall from the fresco, scene composed with AI', size=14))
add("</svg>")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("wrote", OUT)
