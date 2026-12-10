"""Clip A, night layer extras (2026-12-02), run by shot_render.py --extra: the hay heap the west mound cuts through is removed."""
import bpy
for o in [o for o in bpy.data.objects if o.name.startswith(("hay_heap.002",))]: o.hide_render = True
print("CLIPA night extra: hid hay_heap.002", flush=True)
