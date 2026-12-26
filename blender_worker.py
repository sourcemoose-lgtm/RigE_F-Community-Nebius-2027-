"""Read a Blender rig without modifying or saving the source file."""
import argparse
import json
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
DEFAULT_RIG = HERE.parent / "Rig_Assets" / "Speed_Demon_Rig. Rig_E_F_VERSION -Rebuil.blend"
if not DEFAULT_RIG.is_file():
    DEFAULT_RIG = HERE.parent.parent / "RigE_F" / "Rig_Assets" / DEFAULT_RIG.name


def extract_rig(rig_path):
    rig_path = Path(rig_path).resolve(strict=True)
    bpy.ops.wm.open_mainfile(filepath=str(rig_path))
    armatures = []
    for obj in bpy.data.objects:
        if obj.type != "ARMATURE":
            continue
        bones = []
        for bone in obj.data.bones:
            bones.append({
                "name": bone.name,
                "length": float(bone.length),
                "parent": bone.parent.name if bone.parent else None,
                "head": list(bone.head_local),
                "tail": list(bone.tail_local),
                "world_head": list(obj.matrix_world @ bone.head_local),
                "world_tail": list(obj.matrix_world @ bone.tail_local),
            })
        armatures.append({"name": obj.name, "bones": bones})
        print(f"Armature: {obj.name} | Bones: {len(bones)}")
    return {"source": rig_path.name, "blender_version": bpy.app.version_string,
            "synthetic": False, "armatures": armatures}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rig", type=Path, default=DEFAULT_RIG)
    parser.add_argument("--output", type=Path, default=HERE / "bone_data.json")
    args = parser.parse_args()
    data = extract_rig(args.rig)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Exported {sum(len(a['bones']) for a in data['armatures'])} bones to {args.output}")
