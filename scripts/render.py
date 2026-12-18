# 用法：blender -b --python scripts/render.py               → 渲染 parts/
#       blender -b --python scripts/render.py -- parts_v4    → 渲染指定資料夾
# 匯入 *.glb → 平滑著色 → 上色 → 相機與燈光 → Cycles(GPU) → renders/<資料夾>_render.png + .blend
import bpy, glob, os, sys, math
from mathutils import Vector

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.abspath(os.path.join(here, ".."))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = args[0] if args else "parts"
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

gray   = make_mat("F16_Gray", (0.42, 0.45, 0.48), 0.2, 0.45)   # 機身、油箱、掛架
glass  = make_mat("Canopy",   (0.22, 0.17, 0.06), 0.7, 0.05)   # 座艙罩：帶金色鍍膜
metal  = make_mat("Nozzle",   (0.12, 0.12, 0.12), 0.9, 0.35)   # 尾噴口
olive  = make_mat("Bomb",     (0.20, 0.22, 0.10), 0.1, 0.55)   # GBU-12 彈體
yellow = make_mat("Band",     (0.85, 0.65, 0.05), 0.0, 0.5)    # 炸彈黃色環帶
white  = make_mat("Missile",  (0.80, 0.81, 0.80), 0.1, 0.4)    # 飛彈

meshes = [o for o in scene.objects if o.type == 'MESH']
for o in meshes:
    n = o.name.lower()
    m = (glass if "canopy" in n else metal if "nozzle" in n else yellow if "band" in n
         else olive if "gbu" in n else white if "aim" in n else gray)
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
scene.render.filepath = os.path.join(out, f"f16_{name}_render.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"f16_{name}.blend"))
print("DONE", scene.render.filepath)
