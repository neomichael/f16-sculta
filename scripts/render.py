# 用法：blender -b --python scripts/render.py               → 渲染 parts/
#       blender -b --python scripts/render.py -- parts_v4    → 渲染指定資料夾
# 匯入 *.glb → 平滑著色 → 上色 → 相機與燈光 → Cycles(GPU) → renders/<資料夾>_render.png + .blend
import bpy, glob, os, sys, math
from mathutils import Vector

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.abspath(os.path.join(here, ".."))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = args[0] if args else "parts"
CLOSE = "close" in args[1:]          # v4.4：加上 close 參數 → 座艙附近近拍，看面板線與鉚釘
parts, out = os.path.join(root, src), os.path.join(root, "renders")
os.makedirs(out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
for f in sorted(glob.glob(os.path.join(parts, "*.glb"))):
    bpy.ops.import_scene.gltf(filepath=f)

def make_mat(name, rgb, metal, rough):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m

# ---- 色票：專案根目錄有 palette.json 就用它（tools/photo_palette.py 產生），否則用預設 ----
# 預設值是 F-16 灰色迷彩的近似色（FS36270 中灰在上、FS36375 淺灰在下、雷達罩較深）
import json
PAL = {"upper_color": "#7E8287", "lower_color": "#A3A7AB", "radome_color": "#5C6064", "canopy_tint": "#6B5A2E"}
pp = os.path.join(root, "palette.json")
if os.path.exists(pp):
    try:
        PAL.update({k: v for k, v in json.load(open(pp, encoding="utf-8")).items() if k in PAL})
        print("palette:", pp)
    except Exception as e:
        print("palette 讀取失敗，用預設值：", e)
def lin(h):   # sRGB 十六進位 → Blender 線性色
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def camo_mat():
    """上表面中灰、下表面淺灰（依法線 Z 漸變），雷達罩（y > 13.4 m）較深灰。"""
    m = make_mat("F16_Camo", lin(PAL["upper_color"]), 0.15, 0.5)
    try:
        nt = m.node_tree; N = nt.nodes; Lk = nt.links
        bsdf = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")
        sep_n = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Normal"], sep_n.inputs[0])
        mr_n = N.new("ShaderNodeMapRange"); Lk.new(sep_n.outputs["Z"], mr_n.inputs["Value"])
        mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value = -0.15, 0.35
        mix1 = N.new("ShaderNodeMix"); mix1.data_type = 'RGBA'
        Lk.new(mr_n.outputs["Result"], mix1.inputs[0])
        mix1.inputs[6].default_value = (*lin(PAL["lower_color"]), 1)
        mix1.inputs[7].default_value = (*lin(PAL["upper_color"]), 1)
        sep_p = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Position"], sep_p.inputs[0])
        mr_p = N.new("ShaderNodeMapRange"); Lk.new(sep_p.outputs["Y"], mr_p.inputs["Value"])
        mr_p.inputs["From Min"].default_value, mr_p.inputs["From Max"].default_value = 13.35, 13.45
        mix2 = N.new("ShaderNodeMix"); mix2.data_type = 'RGBA'
        Lk.new(mr_p.outputs["Result"], mix2.inputs[0])
        Lk.new(mix1.outputs[2], mix2.inputs[6])
        mix2.inputs[7].default_value = (*lin(PAL["radome_color"]), 1)
        Lk.new(mix2.outputs[2], bsdf.inputs["Base Color"])
    except Exception as e:
        print("迷彩節點建立失敗，改用單色：", e)
    return m

# ---- v4.4 面板線 + 鉚釘：由 tools/make_detail_textures.py 從公有領域三視圖產生 ----
TEX = os.path.join(root, "docs", "reference", "textures")
# 貼圖 ↔ 模型座標對位（與 make_detail_textures.py 的裁切範圍、v4 量測比例一致）
PLAN_Y = (-0.2291, 16.4956); PLAN_X = (-5.0346, 5.0333)   # 俯視：u ← y、v ← x
SIDE_Y = (16.135, -0.4595);  SIDE_Z = (-2.0474, 3.7715)   # 側視：u ← y、v ← z
def add_detail(m):
    try:
        nt = m.node_tree; N = nt.nodes; Lk = nt.links
        bsdf = N.get("Principled BSDF")
        geo = N.new("ShaderNodeNewGeometry")
        pos = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Position"], pos.inputs[0])
        nrm = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Normal"], nrm.inputs[0])
        def mr(src, lo, hi, a=0.0, b=1.0, clamp=False):
            n = N.new("ShaderNodeMapRange"); n.clamp = clamp
            Lk.new(src, n.inputs["Value"])
            n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
            n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = a, b
            return n.outputs["Result"]
        def tex(name, u, v):
            c = N.new("ShaderNodeCombineXYZ"); Lk.new(u, c.inputs["X"]); Lk.new(v, c.inputs["Y"])
            t = N.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
            t.image.colorspace_settings.name = "Non-Color"
            t.extension = 'EXTEND'
            Lk.new(c.outputs[0], t.inputs["Vector"])
            return t.outputs["Color"]
        plan = tex("plan_detail.png", mr(pos.outputs["Y"], *PLAN_Y), mr(pos.outputs["X"], *PLAN_X))
        side = tex("side_detail.png", mr(pos.outputs["Y"], *SIDE_Y), mr(pos.outputs["Z"], *SIDE_Z))
        ax = N.new("ShaderNodeMath"); ax.operation = 'ABSOLUTE'; Lk.new(nrm.outputs["X"], ax.inputs[0])
        w = mr(ax.outputs[0], 0.55, 0.8, clamp=True)       # 側面朝外 → 用側視貼圖
        mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        Lk.new(w, mix.inputs[0]); Lk.new(plan, mix.inputs[6]); Lk.new(side, mix.inputs[7])
        bw = N.new("ShaderNodeRGBToBW"); Lk.new(mix.outputs[2], bw.inputs[0])
        bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
        bump.inputs["Distance"].default_value = 0.004
        Lk.new(bw.outputs[0], bump.inputs["Height"]); Lk.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        # 顏色：線與鉚釘稍微變暗
        dark = mr(bw.outputs[0], 0.0, 1.0, 0.55, 1.0, clamp=True)
        mul = N.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.0
        old = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
        if old is not None: Lk.new(old, mul.inputs[6])
        else: mul.inputs[6].default_value = bsdf.inputs["Base Color"].default_value
        Lk.new(dark, mul.inputs[7]); Lk.new(mul.outputs[2], bsdf.inputs["Base Color"])
        print("detail: 面板線 + 鉚釘貼圖已套用")
    except Exception as e:
        print("detail 貼圖略過：", e)
    return m

gray   = add_detail(camo_mat())                                  # 機身、機翼、尾翼（有面板線）
plain  = camo_mat()                                              # 油箱、掛架（無面板線）
glass  = make_mat("Canopy",   lin(PAL["canopy_tint"]), 0.7, 0.05)   # 座艙罩：帶金色鍍膜
try: glass.node_tree.nodes.get("Principled BSDF").inputs["Transmission Weight"].default_value = 0.35
except Exception: pass
metal  = make_mat("Nozzle",   (0.12, 0.12, 0.12), 0.9, 0.35)   # 尾噴口
olive  = make_mat("Bomb",     (0.20, 0.22, 0.10), 0.1, 0.55)   # GBU-12 彈體
yellow = make_mat("Band",     (0.85, 0.65, 0.05), 0.0, 0.5)    # 炸彈黃色環帶
white  = make_mat("Missile",  (0.80, 0.81, 0.80), 0.1, 0.4)    # 飛彈

meshes = [o for o in scene.objects if o.type == 'MESH']
for o in meshes:
    n = o.name.lower()
    m = (glass if "canopy" in n else metal if "nozzle" in n else yellow if "band" in n
         else olive if "gbu" in n else white if "aim" in n
         else plain if ("tank" in n or "pylon" in n) else gray)
    o.data.materials.clear(); o.data.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    except Exception: bpy.ops.object.shade_smooth()
    print("material", o.name, "->", m.name)

pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
center = sum(pts, Vector()) / len(pts)
target = bpy.data.objects.new("Target", None); scene.collection.objects.link(target)
target.location = center
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); scene.collection.objects.link(cam)
cam.data.lens = 50
size = max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
cam.location = center + Vector((0.55, 0.65, 0.42)).normalized() * size * 1.9   # 依大小自動拉遠
if CLOSE:   # 座艙、邊條翼附近近拍
    target.location = Vector((0.0, 9.8, 0.5))
    cam.location = target.location + Vector((3.6, 3.0, 2.1))
c = cam.constraints.new('TRACK_TO'); c.target = target
c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
scene.camera = cam

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN')); scene.collection.objects.link(sun)
sun.data.energy = 4.5
sun.rotation_euler = (math.radians(45), 0, math.radians(135))
w = bpy.data.worlds.new("World"); scene.world = w
try: w.use_nodes = True
except Exception: pass
bg = w.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.55, 0.65, 0.8, 1)
bg.inputs["Strength"].default_value = 0.25

scene.render.engine = 'CYCLES'
scene.cycles.samples = 64
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = t; prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices: d.use = (d.type == t)
                scene.cycles.device = 'GPU'; print("GPU render:", t); break
        except Exception: pass
except Exception as e:
    print("CPU render:", e)

scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
name = os.path.basename(os.path.normpath(src))
tag = "_close" if CLOSE else ""
scene.render.filepath = os.path.join(out, f"f16_{name}_render{tag}.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"f16_{name}.blend"))
print("DONE", scene.render.filepath)
