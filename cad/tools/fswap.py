# Fusion script template: swap a component's bodies for an imported STEP (fill __JOB__ = (prefix, file, new name)).
import adsk.core, adsk.fusion, os, glob
X = 'C:/Users/avi1s/Coding/Accel_Const/SenseCube/cad/out_v6/extra_STEP'   # folder holding the STEP to swap in (edit as needed)
JOB = __JOB__

def find(occs, prefix):
    for o in occs:
        if o.component.name.startswith(prefix): return o
        r = find(o.childOccurrences, prefix)
        if r: return r
    return None

def bodies_rec(occ, acc):
    for b in occ.bRepBodies: acc.append(b)
    for c in occ.childOccurrences: bodies_rec(c, acc)
    return acc

def run(_c):
    app = adsk.core.Application.get(); d = adsk.fusion.Design.cast(app.activeProduct); root = d.rootComponent
    prefix, fname, newname = JOB
    tgt = find(root.occurrences, prefix)
    old = [b for b in tgt.bRepBodies]; oldc = [c for c in tgt.childOccurrences]
    tmp = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); tmp.component.name = 'TMP_import'
    app.importManager.importToTarget(app.importManager.createSTEPImportOptions(os.path.join(X, fname)), tmp.component)
    tmp = find(root.occurrences, 'TMP_import')
    nb = bodies_rec(tmp, [])
    for b in nb: b.moveToComponent(tgt)
    for b in old: b.deleteMe()
    for c in oldc: c.deleteMe()
    find(root.occurrences, 'TMP_import').deleteMe()
    if newname: tgt.component.name = newname
    print(tgt.component.name[:70], '| old', len(old), '+', len(oldc), 'child | new', len(nb))
