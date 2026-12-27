import pyvista as pv
import json
from pathlib import Path 

class RigViewer:
    def __init__(self):
    
        self.plotter = pv.Plotter()
        self.plotter.set_background("#20252b")
        self.plotter.add_axes()


    def show(self):
        self.plotter.show()   
    
    def load(self, rig_data):    
        for armature in rig_data["armatures"]:
         print(armature["name"], len(armature["bones"]))

        for bone in armature["bones"]:
            head = bone["world_head"]
            tail = bone["world_tail"]
            length = bone["length"]

            length = bone["length"]
            color = "green"


            if length == 0.0:
                geometry = pv.Sphere(radius=0.5, center=head)
                color = "red"
            else:
                geometry = pv.Line(head, tail)
                color = "green"

           
            
            line = pv.Line(head, tail)
            self.plotter.add_mesh(geometry, color=color, line_width=5) 

            print("Rendering:", bone["name"], length, color)

    

    

HERE = Path(__file__).resolve().parent
RIG_DATA = HERE / "bone_data.json"

with open(RIG_DATA, "r", encoding="utf-8") as file:
    rig_data = json.load(file)


if __name__ == "__main__":
    viewer = RigViewer()
    
    test_data = [
        {
            "name": "Test_Bone",
            "head": [0, 0, 0],
            "tail": [0, 0, 2]
            
        },
        {

            "name": "Test_Bone_2",
            "head": [0, 0, 2],
            "tail": [2, 0, 3]
        }
    ]

viewer.load(rig_data)
viewer.show()