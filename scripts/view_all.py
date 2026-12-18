# 用法：blender --python scripts/view_all.py            → 匯入 parts/
#       blender --python scripts/view_all.py -- parts_v4 → 匯入指定資料夾
import bpy, glob, os, sys
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
folder = os.path.join(here, "..", args[0] if args else "parts")
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
for f in sorted(glob.glob(os.path.join(folder, "*.glb"))):
    bpy.ops.import_scene.gltf(filepath=f)
    print("imported", os.path.basename(f))
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.shade_smooth()
