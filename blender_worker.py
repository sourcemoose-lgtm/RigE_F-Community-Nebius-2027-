import bpy
import json 

print("Rig E_F Competition Blender Worker loaded")
print("Blender version:", bpy.app.version_string)



rig_path = r"C:\Users\Charlie\Desktop\RigE_F\Rig_Assets\Speed_Demon_Rig. Rig_E_F_VERSION -Rebuil.blend"

bpy.ops.wm.open_mainfile(filepath=rig_path)




print("Blender files sucessuflly loaded.")

bones =[]

for obj in bpy.data.objects:
    if obj.type == "ARMATURE": 
        
        if len(obj.data.bones) == 0:
             print("Warning: Empty armature detected:", obj.name)
    
        print("Armature detected:", obj.name)
        print("Total bones:", len(obj.data.bones))
        
        for bone in obj.data.bones:
            bones.append({
             "armature": obj.name,
             "name": bone.name,
             "length": bone.length
       })
        
print(json.dumps(bones, indent=4))
    

with open("bone_data.json", "w") as file:
    json.dump(bones, file, indent=4)

print("Bone data successfully exported")
