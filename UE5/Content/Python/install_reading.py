"""Optional decorative library trim. Copy this file to Content/Python and the two
ReadingDetails source files to SourceAssets in the working UE 5.5 project.
Only Day, Dusk and Night are saved. Run again with QING_LIBRARY_SCREENS=0
to hide the freestanding screens while retaining the architectural trim.
"""
from pathlib import Path
import json, os, sys, traceback
import unreal as u

ROOT=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(ROOT/'Content'/'Python'))
from assemble_campus import ACTORS, LEVEL, LIB, SRC, import_group

OUT=ROOT/'Saved'/'ReadingDetails.json'
SCREENS=os.getenv('QING_LIBRARY_SCREENS','1')!='0'
report={'step':'Start','screens':SCREENS,'levels':{},'meshes':{},'errors':[]}
def note(step):
    report['step']=step
    OUT.parent.mkdir(exist_ok=True,parents=True)
    OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    u.log('[ReadingDetails] '+step)
def run():
    rows=json.loads((SRC/'ReadingDetails.json').read_text(encoding='utf-8-sig'))['objects']
    assert {r['id'] for r in rows}=={'SM_ReadingCornice','SM_ReadingScreens'}
    assert all(r['role']=='Atrium' and not r['collision'] for r in rows)
    levels=('Day','Dusk','Night')
    path='/Game/Qing/Maps/'
    for level in levels:
        if not LIB.does_asset_exist(path+level):
            raise RuntimeError('Map missing: '+level)
    materials={k:LIB.load_asset('/Game/Qing/Surfaces/M_Q_Atrium'+('_Night' if k=='Night' else '')) for k in levels}
    if not all(materials.values()):raise RuntimeError('M_Q_Atrium or M_Q_Atrium_Night missing.')
    meshes=import_group('ReadingDetails.fbx',rows)
    S=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    get_uv=getattr(S,'get_num_uv_channels',None) or getattr(S,'get_num_u_v_channels',None)
    for row in rows:
        mesh=meshes[row['id']]
        n=mesh.get_num_triangles(0)
        if n<.985*row['tri'] or not S.has_vertex_colors(mesh) or (get_uv and not get_uv(mesh,0)):
            raise RuntimeError('Geometry check failed for '+mesh.get_name())
        report['meshes'][mesh.get_name()]=n
        mesh.modify()
        mesh.set_material(0,materials['Day'])
        LIB.save_loaded_asset(mesh,False)
    note('Geometry ready')
    zero=u.Vector(0.,0.,0.)
    upright=u.Rotator(roll=0.,pitch=0.,yaw=0.)
    for level in levels:
        if not LEVEL.load_level(path+level):
            raise RuntimeError('Could not open '+level)
        actors={a.get_actor_label():a for a in ACTORS.get_all_level_actors()}
        records=[]
        for row in rows:
            label=row['name']
            mesh=meshes[row['id']]
            a=actors.get(label)
            if not a:
                a=ACTORS.spawn_actor_from_object(mesh,zero,upright)
                if not a:raise RuntimeError('Cannot spawn '+label)
                a.set_actor_label(label)
            a.modify()
            a.set_folder_path(u.Name('Campus/ReadingDetails'))
            a.set_actor_location_and_rotation(zero,upright,False,True)
            c=a.get_component_by_class(u.StaticMeshComponent)
            c.modify()
            c.set_static_mesh(mesh)
            c.set_material(0,materials[level])
            c.set_collision_profile_name('NoCollision')
            visible=(SCREENS or row['id']!='SM_ReadingScreens')
            c.set_visibility(visible,True)
            c.set_cast_shadow(visible)
            records.append({'mesh':mesh.get_name(),'label':label,'visible':visible,'collision':str(c.get_collision_profile_name()),'material':c.get_material(0).get_name()})
        if not LEVEL.save_current_level():
            raise RuntimeError('Could not save '+level)
        report['levels'][level]=records
        note('Saved '+level)
    note('Complete')
if __name__=='__main__':
    try:run()
    except Exception:
        report['errors'].append(traceback.format_exc())
        note('Failed')
        raise

