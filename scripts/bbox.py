# 用法：blender -b --python scripts/bbox.py -- <檔案1.glb> [檔案2.glb ...]
# 印出每個 glb 的外框尺寸（公尺）：min、max、size
import bpy, sys
from mathutils import Vector
files = sys.argv[sys.argv.index("--") + 1:]
for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    pts = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type == 'MESH' for c in o.bound_box]
    lo = [round(min(p[i] for p in pts), 2) for i in range(3)]
    hi = [round(max(p[i] for p in pts), 2) for i in range(3)]
    size = [round(hi[i] - lo[i], 2) for i in range(3)]
    print(f"BBOX {f}  min={lo}  max={hi}  size={size}")
