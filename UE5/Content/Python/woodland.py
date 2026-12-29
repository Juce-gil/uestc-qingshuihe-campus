"""Render nearby canopy layers with GPU-instanced foliage. Existing main tree meshes stay visible at every distance."""
import json, sys, os, traceback
from pathlib import Path
import unreal as u
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(root/'Content'/'Python'))
from assemble_campus import ACTORS,LEVEL,LIB,import_group
from qing_foliage import make_type,compose
import qing_style as surf
out=root/'Saved'/'Woodland.json'
report={'maps':{},'errors':[]}
def put(phase):
    report['step']=phase
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    u.log('[QingWoodland] '+phase)
def plant(tone,rows,meshes,total):
    if not LEVEL.load_level('/Game/Qing/Maps/'+tone):raise RuntimeError('Map '+tone)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    night=tone=='Night'
    mats={role:LIB.load_asset('/Game/Qing/Surfaces/M_Q_'+role+('_Night' if night else '')) for role in ('Court','Canopy','Meadow')}
    if not all(mats.values()): raise RuntimeError('Missing material')
    found=0;count=0
    for a in ACTORS.get_all_level_actors():
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            m=c.get_editor_property('static_mesh')
            if m and m.get_name().startswith('Woodland_'):found+=c.get_instance_count()
        if not isinstance(a,u.StaticMeshActor):continue
        c=a.get_component_by_class(u.StaticMeshComponent)
        m=c.get_editor_property('static_mesh')
        if m and m.get_name().endswith('SM_Motto'):
            c.modify();c.set_material(0,mats['Court']);count+=1
    assert count==1,(tone,count)
    if found not in (0,total):raise ValueError('Partial Grove in '+tone+': '+str(found))
    for r in rows:
        mesh=meshes[r['id']]
        detail=r['role']=='Canopy'
        material=mats[r['role']]
        if tone=='Day':
            mesh.set_material(0,material)
            if not LIB.save_loaded_asset(mesh,False):raise RuntimeError('Woodland failed to save')
        ft=make_type(dict(id=r['id'],kind='green'),mesh,night)
        interval=u.Int32Interval()
        interval.set_editor_property('min',20000 if detail else 2200)
        interval.set_editor_property('max',26000 if detail else 4200)
        ft.set_editor_property('cull_distance',interval)
        ft.set_editor_property('override_materials',[material])
        ft.set_editor_property('cast_shadow',False)
        ft.set_editor_property('enable_density_scaling',True)
        if not LIB.save_loaded_asset(ft,False):raise RuntimeError('Foliage type')
        if found==0:u.InstancedFoliageActor.add_instances(world,ft,[compose(t) for t in r['transforms']])
    if not LEVEL.save_current_level():raise RuntimeError('Save '+tone)
    report['maps'][tone]={'count':total,'types':len(rows),'motto':count}
    put('Saved '+tone)
if __name__=='__main__':
    try:
        source=json.loads((root/'SourceAssets'/'Woodland.json').read_text('utf8'))
        rows=source['objects']
        put('Read instances')
        meshes=import_group('Woodland.fbx',rows)
        report['meshes']={k:v.get_num_triangles(0) for k,v in meshes.items()}
        assert len(meshes)==len(rows)
        report['trees']=source['canopies'];report['tufts']=source['tufts']
        for tone in os.environ.get('QING_TONES','Day Dusk Night').split():plant(tone,rows,meshes,source['instances'])
        put('Complete')
    except Exception:
        report['errors'].append(traceback.format_exc());put('Failed');raise

