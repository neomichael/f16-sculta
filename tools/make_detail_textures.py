#!/usr/bin/env python3
"""
v4.4：從公有領域三視圖 (docs/reference/f16-3view.svg) 產生「面板線 + 鉚釘」細節貼圖。

輸出（docs/reference/textures/）：
  plan_detail.png   俯視投影用（機身上下表面、機翼、水平尾翼）
  side_detail.png   側視投影用（機身側面、垂直尾翼）
  灰階：白 = 平整，黑 = 面板線（凹），灰點 = 鉚釘
用法：python3 tools/make_detail_textures.py
需要：rsvg-convert（apt install librsvg2-bin）、pip install svgpathtools pillow
"""
import os, re, subprocess, xml.etree.ElementTree as ET
from svgpathtools import parse_path
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRC = os.path.join(ROOT, "docs", "reference", "f16-3view.svg")
OUT = os.path.join(ROOT, "docs", "reference", "textures")
PPU = 16            # 每個 SVG 單位幾個像素
LINE_W = 0.15       # 面板線寬（SVG 單位，約 6 mm）
RIVET_PITCH = 0.6   # 鉚釘間距（約 2.5 cm）
RIVET_OFF = 0.25    # 鉚釘離線距離（約 1 cm）
RIVET_R = 0.08      # 鉚釘半徑（約 3.4 mm）

# 裁切範圍（SVG 單位）：x0, y0, x1, y1 —— render.py 用相同數字對位
CROPS = {"plan": (13.0, 278.0, 413.0, 504.0), "side": (150.0, 435.0, 535.0, 570.0)}

def clean_svg():
    """只留下描線（去掉實心填色），線寬統一變細，回傳 (svg 文字, 描線 path d 清單)。"""
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    tree = ET.parse(SRC); root = tree.getroot()
    ns = "{http://www.w3.org/2000/svg}"
    strokes = []
    def walk(el, inh):
        st = dict(inh)
        for k in ("fill", "stroke", "stroke-width"):
            if k in el.attrib: st[k] = el.attrib[k]
        for ch in list(el):
            if ch.tag == ns + "path":
                s2 = dict(st)
                for k in ("fill", "stroke", "stroke-width"):
                    if k in ch.attrib: s2[k] = ch.attrib[k]
                stroked = s2.get("stroke", "none") not in ("none", None) and s2.get("stroke-width", "1") != "0"
                if not stroked:
                    el.remove(ch)
                else:
                    ch.set("fill", "none"); ch.set("stroke", "#000"); ch.set("stroke-width", str(LINE_W))
                    strokes.append(ch.attrib["d"])
            elif ch.tag == ns + "g":
                walk(ch, st)
                for k in ("fill", "stroke-width"):
                    ch.attrib.pop(k, None)
    walk(root, {"fill": "#000", "stroke": "none", "stroke-width": "1"})
    return ET.tostring(root, encoding="unicode"), strokes

def render_crop(svg_text, name, box):
    x0, y0, x1, y1 = box
    s = re.sub(r'viewBox="[^"]*"', f'viewBox="{x0} {y0} {x1 - x0} {y1 - y0}"', svg_text, count=1)
    s = re.sub(r'width="[^"]*"', f'width="{(x1 - x0) * PPU:.0f}px"', s, count=1)
    s = re.sub(r'height="[^"]*"', f'height="{(y1 - y0) * PPU:.0f}px"', s, count=1)
    tmp = os.path.join(OUT, f"_{name}.svg")
    open(tmp, "w").write(s)
    png = os.path.join(OUT, f"_{name}_lines.png")
    subprocess.run(["rsvg-convert", "-b", "white", "-o", png, tmp], check=True)
    os.remove(tmp)
    return png

def add_rivets(png, strokes, box, name):
    x0, y0, x1, y1 = box
    im = Image.open(png).convert("L")
    d = ImageDraw.Draw(im)
    r = RIVET_R * PPU
    n = 0
    for dstr in strokes:
        try:
            p = parse_path(dstr)
        except Exception:
            continue
        L = p.length(error=1e-3)
        if L < 2 * RIVET_PITCH:
            continue
        k = int(L / RIVET_PITCH)
        for i in range(1, k):
            t = p.ilength(i * RIVET_PITCH, s_tol=1e-3) if hasattr(p, "ilength") else i / k
            pt = p.point(t); tg = p.unit_tangent(t) if hasattr(p, "unit_tangent") else 1
            nx, ny = -tg.imag, tg.real
            x, y = pt.real + nx * RIVET_OFF, pt.imag + ny * RIVET_OFF
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            px, py = (x - x0) * PPU, (y - y0) * PPU
            d.ellipse([px - r, py - r, px + r, py + r], fill=140); n += 1
    out = os.path.join(OUT, f"{name}_detail.png")
    im.save(out)
    os.remove(png)
    print(f"{out}: {im.size[0]}x{im.size[1]} px, 鉚釘 {n} 顆")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    svg_text, strokes = clean_svg()
    for name, box in CROPS.items():
        add_rivets(render_crop(svg_text, name, box), strokes, box, name)
