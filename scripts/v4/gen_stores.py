# v4.1：外掛（油箱、雷射導引炸彈、飛彈）、掛架、開口尾噴口、下反水平尾翼
# 座標同 v4：機頭 +Y、翼展 X、Z 朝上。外掛尺寸為公開資料的近似值。
import os
OUT = os.path.dirname(os.path.abspath(__file__))

def store(name, L, r, nose, fin_span, fin_chord, x, yc, zc, nose_r=0.0):
    """沿 Z 建：圓柱 + 機鼻錐 + 尾部十字翼，rot(-90,0,0) 後機鼻朝 +Y，再移到 (x, yc, zc)。"""
    body = L - nose
    s = []
    s.append(f"_{name}_b = cyl({r}, {body:.3f}, z0=0)")
    s.append(f"_{name}_n = cone({r}, {nose_r}, {nose}) | on(_{name}_b, gap=-0.01)")
    fs = fin_span; fc = fin_chord
    s.append(f"_{name}_f1 = box({2*fs + 2*r:.3f}, 0.012, {fc}, z0=0.02)")
    s.append(f"_{name}_f2 = box(0.012, {2*fs + 2*r:.3f}, {fc}, z0=0.02)")
    s.append(f"{name} = _{name}_b | add(_{name}_n) | add(_{name}_f1) | add(_{name}_f2) | move(0, 0, {-L/2:.3f}) | rot(-90, 0, 0) | move({x}, {yc}, {zc})")
    return s

def pylon(name, x, yc, ztop, h=0.22, chord=1.4):
    return [f"{name} = box(0.08, {chord}, {h}, z0={ztop - h:.3f}) | move({x}, {yc}, 0)"]

L = ["# F-16 v4.1 外掛：每側 翼尖 AIM-120、外側 AIM-9、中段 GBU-12、內側 370 加侖油箱（尺寸近似）"]
for side, sg in (("r", 1), ("l", -1)):
    # 翼尖 AIM-120：長 3.65、直徑 0.178，掛在翼尖掛架下緣外側
    L += store(f"aim120_{side}", 3.65, 0.089, 0.45, 0.22, 0.30, sg * 4.86, 5.3, 0.10 - 0.07 - 0.089)
    # 外側 AIM-9：長 2.87、直徑 0.127
    L += pylon(f"pylon2_{side}", sg * 4.0, 5.2, 0.07, h=0.18, chord=1.1)
    L += store(f"aim9_{side}", 2.87, 0.064, 0.35, 0.18, 0.25, sg * 4.0, 5.3, 0.07 - 0.18 - 0.064)
    # 中段 GBU-12：長 3.27、直徑 0.273
    L += pylon(f"pylon3_{side}", sg * 3.0, 6.2, 0.05, h=0.22, chord=1.5)
    L += store(f"gbu12_{side}", 3.27, 0.137, 0.70, 0.30, 0.45, sg * 3.0, 6.4, 0.05 - 0.22 - 0.137, nose_r=0.05)
    L += [f"gbu12band_{side} = cyl(0.142, 0.12, z0=0) | move(0, 0, -0.06) | rot(-90, 0, 0) | move({sg*3.0}, 7.4, {0.05-0.22-0.137:.3f})"]
    # 內側 370 加侖油箱：長 4.6、直徑 0.69，前後都是錐
    L += pylon(f"pylon4_{side}", sg * 2.0, 6.0, 0.04, h=0.20, chord=1.8)
    zt = 0.04 - 0.20 - 0.345
    L += [f"_tank_{side}_b = cyl(0.345, 2.6, z0=0)",
          f"_tank_{side}_n = cone(0.345, 0.03, 1.2) | on(_tank_{side}_b, gap=-0.01)",
          f"_tank_{side}_t = cone(0.345, 0.08, 0.8) | rot(180, 0, 0) | align(z, max, 0.01)",
          f"tank_{side} = _tank_{side}_b | add(_tank_{side}_n) | add(_tank_{side}_t) | move(0, 0, -1.3) | rot(-90, 0, 0) | move({sg*2.0}, 6.0, {zt:.3f})"]
open(os.path.join(OUT, "stores.sculta"), "w").write("\n".join(L) + "\n")

# 開口尾噴口：外錐 0.46→0.42，內孔 0.36；y -0.55 ~ 0.40（前段蓋住機身尾端）
open(os.path.join(OUT, "nozzle.sculta"), "w").write(
"# F-16 v4.1 尾噴口：開口錐管，長 0.95 m，前端套住機身尾部\n"
"nozzle = cone(0.46, 0.43, 0.95) | align(z, min, 0) | cut(cyl(0.37, 1.4, z0=-0.2)) | rot(90, 0, 0) | move(0, 0.40, 0)\n")
print("ok")
