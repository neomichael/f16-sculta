# 從三視圖量測資料產生 v4 Sculta 腳本
# 座標：1 = 1 m，機尾 y=0、機頭 +Y；翼展 X；Z 朝上（z=0 為尾噴口中心線）
# 比例：俯視長度 0.041812 m/單位（雷達罩尖~尾噴口=14.8 m）、俯視橫向 0.044566 m/單位（翼展=9.8 m）
#       側視 0.043103 m/單位（雷達罩尖~尾噴口=14.8 m）
import math, os

KS = 0.043103
def side_y(y_m):  # y_m → 側視 SVG x
    return 524.34 - y_m / KS
def z_of(svg_y):
    return (522.5 - svg_y) * KS
def interp(pts, x):
    pts = sorted(pts)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0) if x1 != x0 else 0
            return y0 + t * (y1 - y0)
    return pts[0][1] if x < pts[0][0] else pts[-1][1]

# 側視輪廓（SVG 座標，已去除座艙罩與垂尾）
TOP = [(181,524),(197,516),(212.2,512.1),(226.7,509.2),(237.4,507.4),(260,505.5),(290,503),
       (320,501),(336,500),(357,501.5),(386,502.4),(404,501.5),(430,502),(464,503),(490,505.5),(510,509)]
BOT = [(181,524),(190.8,525.3),(204.5,526.7),(236.4,527.7),(276,526.7),(286.5,539.2),(298,541.1),
       (357,540.4),(420,539),(464,537.5),(490,535.1),(510,531)]

# 站位：y(m)、機身半寬 hw(m)、外緣半寬 W(m，含邊條/後機身平台)
ST = [
    (0.00, 0.40, 0.40),
    (0.31, 0.42, 0.42),
    (0.70, 0.62, 0.62),
    (1.49, 0.80, 1.14),
    (2.98, 0.82, 1.14),
    (4.95, 0.82, 1.14),
    (6.50, 0.82, 1.20),
    (7.90, 0.82, 1.47),
    (8.60, 0.80, 1.36),
    (9.60, 0.76, 1.065),
    (10.60, 0.70, 0.856),
    (11.40, 0.66, 0.75),
    (11.94, 0.616, 0.616),
    (12.40, 0.588, 0.588),
    (13.20, 0.504, 0.504),
    (14.00, 0.343, 0.343),
    (14.50, 0.17, 0.17),
    (14.80, 0.03, 0.03),
]
ZC = 0.10  # 邊條/機翼平面高度

def section(y, hw, W):
    sx = side_y(y)
    if y <= 0.31:            # 尾噴口：圓形
        zt, zb = 0.40 if y == 0 else 0.42, -(0.40 if y == 0 else 0.42)
        zc = 0.0
    else:
        zt, zb = z_of(interp(TOP, sx)), z_of(interp(BOT, sx))
        zc = min(max(ZC, zb + 0.05), zt - 0.05)
        if y >= 14.8:
            zt, zb, zc = 0.03, -0.03, 0.0
    bt, bb = zt - zc, zc - zb
    pts = [(W, zc)]
    for i in range(1, 11):          # 上半弧 12°~168°
        th = math.radians(12 + 156 * (i - 1) / 9)
        c, s = math.cos(th), math.sin(th)
        pts.append((hw * math.copysign(abs(c) ** (2 / 2.3), c), zc + bt * abs(s) ** (2 / 2.3)))
    pts.append((-W, zc))
    for i in range(1, 11):          # 下半弧 192°~348°（較方，指數 3）
        th = math.radians(192 + 156 * (i - 1) / 9)
        c, s = math.cos(th), math.sin(th)
        pts.append((hw * math.copysign(abs(c) ** (2 / 3.0), c), zc - bb * abs(s) ** (2 / 3.0)))
    # 轉到 loft 截面座標：(x, yy) 其中 yy = -z（之後 rot(-90,0,0) 會把 yy 轉成 -z）
    sec = [(round(x, 4), round(-z, 4)) for x, z in pts]
    sec.reverse()   # 鏡射後維持逆時針
    return sec, (zt, zb)

def fmt_sec(z, sec):
    return "  (%.3f, [%s])" % (z, ", ".join("(%.4f, %.4f)" % p for p in sec))

out = []
out.append("# F-16 v4 機身：由三視圖量測的 18 個截面 loft，含邊條翼 (LERX) 與後機身平台")
out.append("# 先沿 Z 建模（z = 機身 y 位置），再 rot(-90,0,0)：z→+y、截面 yy→-z")
lines = []
for y, hw, W in ST:
    sec, _ = section(y, hw, W)
    lines.append(fmt_sec(y, sec))
out.append("_body = loft([\n" + ",\n".join(lines) + "\n], segs=22)")
# 進氣口開口：在機腹前緣挖出凹口
cut = [(-0.48, 0.30), (0.48, 0.30), (0.48, 0.74), (-0.48, 0.74)]
cut.reverse()
out.append("# 進氣口凹口：x ±0.48、z -0.30~-0.74，深 0.9 m")
out.append("_inlet = loft([(9.6, %s), (10.9, %s)])" % (cut, cut))
out.append("fuselage = _body | cut(_inlet) | rot(-90, 0, 0)")
OUT = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(OUT, "fuselage.sculta"), "w").write("\n".join(out) + "\n")

# ---------- 翼型截面工具 ----------
def lens(c_le, c_te, t, a0=0.0, n=12):
    """沿弦向 (y) 的對稱翼型截面，回傳 (a, y) 點；a 為厚度方向。"""
    up, lo = [], []
    for i in range(n + 1):
        f = i / n
        y = c_te + (c_le - c_te) * f
        th = t * 2.0 * math.sqrt(max(f * (1 - f), 0)) * (1.0 if f > 0 else 0)
        th = max(th, 0.004)
        up.append((a0 + th / 2, y)); lo.append((a0 - th / 2, y))
    return lo + up[::-1][1:-1]

# ---------- 主翼（loft 沿翼展，再旋轉）----------
# 平面量測 (x 翼展, y)：翼根 x=1.0：LE 8.286、TE 4.974；翼尖 x=4.70：LE 5.255、TE 4.297
def wing_part(sign):
    secs = []
    for x, le, te, t in [(1.0, 8.286, 4.974, 0.14), (4.70, 5.255, 4.297, 0.05)]:
        pts = lens(le, te, t)
        # rot(0,90,0)：原 z→+x（翼展）、原 x→-z（厚度）。截面點 (a, y) 放在原 (x, y)
        secs.append((x, [(round(a, 4), round(y, 4)) for a, y in pts]))
    body = "loft([\n" + ",\n".join("  (%.3f, [%s])" % (z, ", ".join("(%.4f, %.4f)" % p for p in s)) for z, s in secs) + "\n])"
    if sign > 0:
        return body + " | rot(0, 90, 0) | move(0, 0, %.2f)" % ZC
    return body + " | rot(0, -90, 0) | move(0, 0, %.2f)" % ZC

w = ["# F-16 v4 主翼：翼根 x=1.0（埋入機身）到翼尖 x=4.70，對稱翼型，根厚 0.14 m、尖厚 0.05 m",
     "# 量測自三視圖俯視圖；翼尖飛彈掛架 x 4.70~4.90、y 3.80~6.31",
     "wing_r = " + wing_part(1),
     "wing_l = " + wing_part(-1),
     "_rail = [(-0.10, -0.07), (0.10, -0.07), (0.10, 0.07), (-0.10, 0.07)]",
     "rail_r = loft([(3.80, _rail), (6.31, _rail)]) | rot(-90, 0, 0) | move(4.80, 0, %.2f)" % ZC,
     "rail_l = loft([(3.80, _rail), (6.31, _rail)]) | rot(-90, 0, 0) | move(-4.80, 0, %.2f)" % ZC]
open(os.path.join(OUT, "wings.sculta"), "w").write("\n".join(w) + "\n")

# ---------- 垂直尾翼（沿 Z loft，截面在 x-y 平面）----------
def fin_sec(le, te, t):
    return [(round(a, 4), round(y, 4)) for a, y in lens(le, te, t)]
fin = [(0.80, 5.00, 0.47, 0.14), (1.55, 2.97, 0.40, 0.12), (3.55, 0.665, -0.106, 0.05)]
f = ["# F-16 v4 垂直尾翼：根部含背鰭延伸，翼尖後伸超過機尾（量測自側視圖）",
     "fin = loft([\n" + ",\n".join("  (%.2f, [%s])" % (z, ", ".join("(%.4f, %.4f)" % p for p in fin_sec(le, te, t))) for z, le, te, t in fin) + "\n])"]
# 水平尾翼：翼根 x=0.9 LE 3.186 TE 0.486；翼尖 x=2.92 LE 1.487 TE 0.486
def stab(sign):
    secs = []
    for x, le, te, t in [(0.9, 3.186, 0.486, 0.12), (2.92, 1.487, 0.486, 0.04)]:
        secs.append((x, [(round(a, 4), round(y, 4)) for a, y in lens(le, te, t)]))
    body = "loft([\n" + ",\n".join("  (%.3f, [%s])" % (z, ", ".join("(%.4f, %.4f)" % p for p in s)) for z, s in secs) + "\n])"
    # v4.1：下反角 10 度（翼尖朝下），翼根因繞原點旋轉下降約 0.16 m，所以 z 補回 0.21
    return body + (" | rot(0, 90, 0) | rot(0, 10, 0)" if sign > 0 else " | rot(0, -90, 0) | rot(0, -10, 0)") + " | move(0, 0, 0.21)"
f += ["stab_r = " + stab(1), "stab_l = " + stab(-1)]
open(os.path.join(OUT, "tail.sculta"), "w").write("\n".join(f) + "\n")

# ---------- 座艙罩 ----------
open(os.path.join(OUT, "canopy.sculta"), "w").write(
"# F-16 v4 座艙罩：側視 y 8.75~12.18 m、頂點 z 1.34 m；俯視半寬 0.40 m\n"
"canopy = sphere(1, segs=48) | scale(0.40, 1.72, 0.55) | move(0, 10.46, 0.80)\n")
print("generated")
