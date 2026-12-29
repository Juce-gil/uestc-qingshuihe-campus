"""Add small decorative props to a staging copy of the completed lighting variants.
Re-runs use existing static meshes by name. Use a fresh copy when changing the FBX."""
from pathlib import Path
import unreal as u, json, sys, traceback
ROOT=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(ROOT/'Content'/'Python'))
from assemble_campus import ACTORS, LEVEL, LIB, SRC, import_group
from build_looks import pos, rgb, rot
report={'step':'start','meshes':{},'levels':{},'errors':[]}
out=ROOT/'Saved'/'LifeAndShore.json'
def save(stage):
    report['step']=stage
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    u.log('[LifeAndShore] '+stage)
def light(item,known):
    name=item['name']; origin=pos(*item['point'])
    a=known.get(name) or ACTORS.spawn_actor_from_class(u.PointLight,origin,rot(0.,0.))
    if not a or not isinstance(a,u.PointLight):raise RuntimeError('Light '+name)
    a.modify();a.set_actor_label(name);a.set_folder_path(u.Name('Campus/Shores/Lighting'))
    a.set_actor_location(origin,False,True)
    c=a.get_component_by_class(u.PointLightComponent);c.modify()
    c.set_mobility(u.ComponentMobility.MOVABLE);c.set_cast_shadows(False)
    c.set_light_color(rgb(*item['rgb']),False)
    c.set_attenuation_radius(item['radius']*100.)
    c.set_source_radius(float(item['source_radius_cm']))
    c.set_intensity(float(item['power']))
    c.set_editor_property('max_draw_distance',float(item['max_draw_distance_cm']))
    c.set_editor_property('max_distance_fade_range',1400.)
    return a.get_actor_label()
def install():
    mesh_info={}
    meshes={}
    lamps=[]
    master=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    get_uv=getattr(master,'get_num_uv_channels',None) or getattr(master,'get_num_u_v_channels',None)
    for group,count in [('CampusLife',2),('Shores',3)]:
        cfg=json.loads((SRC/(group+'.json')).read_text(encoding='utf-8-sig'))
        rows=cfg['objects']; assert len(rows)==count
        handles=import_group(group+'.fbx',rows)
        for row in rows:
            k=row['id'];mesh=handles[k]
            assert not row['collision'] and k not in meshes
            n=mesh.get_num_triangles(0)
            if n<row['tri']*.99 or not master.has_vertex_colors(mesh) or (get_uv and not get_uv(mesh,0)):raise ValueError(k)
            m=LIB.load_asset('/Game/Qing/Surfaces/M_Q_'+row['role'])
            if not m:raise ValueError(row['role'])
            mesh.modify();mesh.set_material(0,m);LIB.save_loaded_asset(mesh,False)
            meshes[k]=mesh;mesh_info[k]=(row,group)
            report['meshes'][mesh.get_name()]={'role':row['role'],'triangles':n,'import_delta':n-row['tri']}
        if group=='Shores':lamps=cfg['lights']
        else:report['props']=cfg.get('props',{})
        save('Imported '+group)
    assert len(lamps)==14
    for tone in ('Day','Dusk','Night'):
        if not LEVEL.load_level('/Game/Qing/Maps/'+tone):raise RuntimeError(tone)
        existing={a.get_actor_label():a for a in ACTORS.get_all_level_actors()}
        result={'objects':[],'lights':[]}
        for k,mesh in meshes.items():
            row,group=mesh_info[k];name=row['name']
            material=LIB.load_asset('/Game/Qing/Surfaces/M_Q_'+row['role']+('_Night' if tone=='Night' else ''))
            if not material:raise ValueError(name)
            actor=existing.get(name) or ACTORS.spawn_actor_from_object(mesh,pos(0,0,0),rot(0,0))
            actor.modify();actor.set_actor_label(name);actor.set_folder_path(u.Name('Campus/'+group))
            actor.set_actor_location_and_rotation(pos(0,0,0),rot(0,0),False,True)
            c=actor.get_component_by_class(u.StaticMeshComponent)
            c.modify();c.set_static_mesh(mesh);c.set_material(0,material)
            c.set_collision_profile_name('NoCollision')
            result['objects'].append({'name':name,'material':material.get_name(),'profile':str(c.get_collision_profile_name())})
        if tone=='Night':
            result['lights']=[light(it,existing) for it in lamps]
        if not LEVEL.save_current_level():raise RuntimeError('Could not save '+tone)
        report['levels'][tone]=result;save('Saved '+tone)
    save('Complete')
if __name__=='__main__':
    try:install()
    except Exception:
        report['errors'].append(traceback.format_exc());save('Failed');raise
