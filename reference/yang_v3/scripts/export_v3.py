"""Export SenseCube v3: named + coloured STEP assembly, STL per printed part, STEP per machined part, GLB, cable list."""
import sys, os, json, re
sys.path.insert(0, '.')
from run_check import build
from export_glb import export, PALETTE
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.StlAPI import StlAPI_Writer
from OCP.Interface import Interface_Static

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
K = build('design_v3')

def compound(shapes):
    bb = BRep_Builder(); c = TopoDS_Compound(); bb.MakeCompound(c)
    for s in shapes: bb.Add(c, s)
    return c

# --- assembly STEP with names and colours
Interface_Static.SetCVal_s('write.step.schema', 'AP214')
doc = TDocStd_Document(TCollection_ExtendedString('SenseCube v3'))
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
asm = st.NewShape(); TDataStd_Name.Set_s(asm, TCollection_ExtendedString('SenseCube v3'))
for n in K.comps:
    shp = compound([b[1] for b in n.bodies])
    lab = st.AddShape(shp, False)
    TDataStd_Name.Set_s(lab, TCollection_ExtendedString(n.path()))
    rgb = PALETTE.get(n.bodies[0][2], (150, 150, 150))
    ct.SetColor(lab, Quantity_Color(rgb[0] / 255., rgb[1] / 255., rgb[2] / 255., Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    from OCP.TopLoc import TopLoc_Location
    st.AddComponent(asm, lab, TopLoc_Location())
st.UpdateAssemblies()
w = STEPCAFControl_Writer(); w.SetNameMode(True); w.SetColorMode(True)
w.Transfer(doc, STEPControl_AsIs)
w.Write(os.path.join(OUT, 'SenseCube_v3_assembly.step'))
print('assembly STEP written')

# --- printed parts (STL, as installed; print orientation in the doc) and machined parts (STEP)
printed = {'P01_Lower_shell_nose_bay': 'P01', 'P02_Taste_bay_Atlas_cards': 'P02', 'P03_Upper_shell_brain_bay': 'P03', 'P04_Face_bezel': 'P04',
           'P05_Eye_cradle': 'P05', 'P06_Lid': 'P06', 'P07_Gas_sensor_bracket': 'P07', 'P08_Skin_pod_housing': 'P08', 'P09_Skin_pod_lid': 'P09',
           'P10_Probe_rack': 'P10', 'P11_Mux_bracket': 'P11', 'P12_Pod_cable_strain_relief': 'P12'}
machined = {'C01_Foot_6061_machined': 'C01', 'C02_Evaporation_pan_6061_machined': 'C02'}
os.makedirs(os.path.join(OUT, 'print_STL'), exist_ok=True); os.makedirs(os.path.join(OUT, 'parts_STEP'), exist_ok=True)
done = []
for n in K.comps:
    for key, tag in list(printed.items()) + list(machined.items()):
        if n.name.startswith(key):
            shp = compound([b[1] for b in n.bodies])
            fn = re.sub(r'[^A-Za-z0-9_.-]+', '_', n.name)[:60]
            sw = STEPControl_Writer(); sw.Transfer(shp, STEPControl_AsIs); sw.Write(os.path.join(OUT, 'parts_STEP', fn + '.step'))
            if key in printed:
                BRepMesh_IncrementalMesh(shp, 0.02, False, 0.2, True)
                StlAPI_Writer().Write(shp, os.path.join(OUT, 'print_STL', fn + '.stl'))
            done.append(fn)
print('parts', len(done), done)
n = export(K, os.path.join(OUT, 'SenseCube_v3.glb'), lin=0.08)
json.dump(K.info['cables'], open(os.path.join(OUT, 'cables_v3.json'), 'w'), indent=1)
json.dump({k: v for k, v in K.info['placements'].items()}, open(os.path.join(OUT, 'placements_v3.json'), 'w'), indent=1, default=str)
print('glb bodies', n)
