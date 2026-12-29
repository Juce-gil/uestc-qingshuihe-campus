"""Build GPU-instanced leaf groups. All foliage placement is stored in each map."""
import unreal as u
import json,math
from pathlib import Path
from assemble_campus import import_group, SRC
BASE='/Game/Qing/Foliage'
AL=u.EditorAssetLibrary
AT=u.AssetToolsHelpers.get_asset_tools()
def alias(name):
    def lower(x):return x.lower().replace('_','')
    for x in dir(u):
        if lower(x)==lower(name):return getattr(u,x)
    raise ValueError('UE class not present '+name)
def make_type(row,mesh,night):
    path=BASE+('/Night' if night else '/Day')
    if not AL.does_directory_exist(path):AL.make_directory(path)
    name='FT_'+row['id'][3:]+('_Night' if night else '')
    key=path+'/'+name
    if AL.does_asset_exist(key):
        ft=AL.load_asset(key)
    else:
        t=alias('FoliageType_InstancedStaticMesh')
        factory=alias('FoliageType_InstancedStaticMeshFactory')()
        ft=AT.create_asset(name,path,t,factory)
    if not ft:raise RuntimeError('Tree asset missing')
    ft.set_editor_property('mesh',mesh)
    interval=u.Int32Interval()
    interval.set_editor_property('min',6700)
    interval.set_editor_property('max',11200 if row['kind']=='green' else 9400)
    ft.set_editor_property('cull_distance',interval)
    ft.set_editor_property('cast_shadow',False)
    ft.set_editor_property('enable_density_scaling',True)
    return ft
def compose(v):
    x,y,z,qx,qy,qz,qw,sx,sy,sz=v
    # Axis mapping fitted on the imported buildings. A reflected frame changes the vector part of each quaternion by det(M)*M.
    t=u.Transform()
    t.set_editor_property('translation',u.Vector(x*100,-y*100,z*100))
    t.set_editor_property('rotation',u.Quat(-qx,qy,-qz,qw))
    t.set_editor_property('scale3d',u.Vector(sx,sy,sz))
    return t
def plant(world,material,is_night):
    data=json.loads((SRC/'Sprays.json').read_text(encoding='utf8'))
    rows=data['prototypes']
    items=import_group('Sprays.fbx',rows)
    total=0
    for r in rows:
        mesh=items[r['id']]
        if not mesh.get_material(0) or not mesh.get_material(0).get_name().startswith('M_Q_Leaf'):
            mesh.set_material(0,material)
            AL.save_loaded_asset(mesh,False)
        ft=make_type(r,mesh,is_night)
        ft.set_editor_property('override_materials',[material])
        if not AL.save_loaded_asset(ft,False):raise RuntimeError('Foliage type save failed')
        tt=[compose(v) for v in r['transforms']]
        total+=len(tt)
        u.InstancedFoliageActor.add_instances(world,ft,tt)
    assert total==data['instances']
    u.log('[QingFoliage] Placed %d leaf and shrub clusters from %d prototypes'%(total,len(rows)))
    return total

