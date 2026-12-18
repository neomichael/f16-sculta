# 用法：blender --python scripts/view_all.py
# 清空場景，匯入 parts/ 下所有 .glb
import bpy, glob, os
here = os.path.dirname(os.path.abspath(__file__))
parts = os.path.join(here, "..", "parts")
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
for f in sorted(glob.glob(os.path.join(parts, "*.glb"))):
    bpy.ops.import_scene.gltf(filepath=f)
    print("imported", os.path.basename(f))
