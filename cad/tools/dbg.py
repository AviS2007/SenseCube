import sys; sys.argv=['x', sys.argv[1]]
sys.path.insert(0,'.')
import check_real as cr
from kern_occ import Kernel, bbox, common_vol
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
import importlib
K=Kernel(); importlib.import_module('design_v5').build(K, log=lambda m:None)
by={}
for n in K.comps: by[n.name.split(' ')[0]]=n
def chk(a,b,key):
    for bn,sh,_,_ in by[b].bodies:
        if key in bn:
            for an,ah,_,_ in by[a].bodies:
                c=BRepAlgoAPI_Common(ah,sh).Shape(); bb=bbox(c)
                if bb and common_vol(ah,sh)>0.01: print(a,b,bn,[round(v,2) for v in bb], 'body bbox',[round(v,2) for v in bbox(sh)])
chk('P01_Lower_shell_nose_bay','E_SHT45_reference_RH_T','CHIPLED')
chk('P03_Upper_shell_brain_bay','E_STHS34PF80_IR_presence','CHIPLED')
chk('P07_Gas_sensor_bracket','W_C18','')
for nm in ['E_SHT45_reference_RH_T','E_STHS34PF80_IR_presence','E_BME688_gas_RH_T_p']:
    for bn,sh,_,_ in by[nm].bodies:
        if 'CHIPLED' in bn or 'JST' in bn.upper(): print(nm,bn,[round(v,2) for v in bbox(sh)])
