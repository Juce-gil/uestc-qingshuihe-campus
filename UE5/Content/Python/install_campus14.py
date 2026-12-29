"""Add the new landscape groups and cameras on copies of the three UE maps.
Retire only named source meshes, leaving the 1.3 source assets available.
"""
import unreal as u,sys,os,json,traceback,math
from pathlib import Path
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(root/'Content'/'Python'))
from assemble_campus import ACTORS,LEVEL,LIB,SRC,import_group,collision
from install_life_and_shore import light
from build_looks import pos,rot
master=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
uvs=getattr(master,'get_num_uv_channels',None) or getattr(master,'get_num_u_v_channels',None)
report={'step':'Start','errors':[],'data':{},'maps':{}}
def save(step):
    report['step']=step
    (root/'Saved'/'PhotoMap14.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    u.log('[PhotoMap14] '+step)
def read(name):
    return json.loads((SRC/(name+'.json')).read_text(encoding='utf-8-sig'))
def plant_trim(tone):
    from qing_foliage import compose
    data=read('Woodland')
    def counts():
        stats={}
        for actor in ACTORS.get_all_level_actors():
            for c in actor.get_components_by_class(u.InstancedStaticMeshComponent):
                m=c.get_editor_property('static_mesh')
                if m and m.get_name().startswith('Woodland_'):
                    k=m.get_name()[len('Woodland_'):]
                    stats[k]=stats.get(k,0)+c.get_instance_count()
        return stats
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    before=counts()
    assert sum(before.values()) in (11046,data['instances']),before
    updated=[]
    for r in data['objects']:
        if len(r['transforms'])==before.get(r['id']):continue
        assert r['role']=='Canopy',r['id']
        path='/Game/Qing/Foliage/'+('Night' if tone=='Night' else 'Day')+'/FT_'+r['id'][3:]+('_Night' if tone=='Night' else '')
        ft=LIB.load_asset(path)
        assert ft,path
        u.InstancedFoliageActor.remove_all_instances(world,ft)
        u.InstancedFoliageActor.add_instances(world,ft,[compose(t) for t in r['transforms']])
        updated.append(r['id'])
    for actor in ACTORS.get_all_level_actors():
        for c in actor.get_components_by_class(u.InstancedStaticMeshComponent):
            m=c.get_editor_property('static_mesh')
            if m and m.get_name().startswith('Woodland_SM_GroveFringe'):
                if c.get_editor_property('instance_end_cull_distance')!=26000:
                    actor.modify();c.modify();c.set_cull_distances(20000,26000)
    after=counts()
    assert after=={r['id']:len(r['transforms']) for r in data['objects']},after
    return dict(before=sum(before.values()),after=sum(after.values()),groups=updated)
def install():
    plan=read('Campus14')
    items={};lights=[]
    if 'Tracks' in plan['sets']:
        from qing_style import material
        for role in ('Track','Pitch','Chalk','SportsLight'):
            for night in [False,True]:
                name='/Game/Qing/Surfaces/M_Q_'+role+('_Night' if night else '')
                if not LIB.does_asset_exist(name) or os.environ.get('QING_SPORT_MATERIALS')=='1':
                    assert material(role,night)
    old={b['id']:b['file'].split('.')[0]+'_'+b['id']for b in read('manifest')['objects']}
    old.update({b['id']:'Accents_'+b['id']for b in read('Accents')['objects']})
    gone={old[k] for k in plan['retired']}
    assert len(gone)==len(plan['retired'])
    report['retired']=list(sorted(gone))
    for name in plan['sets']:
        src=read(name)
        lights.extend((name,row)for row in src.get('lights',[]))
        handles=import_group(name+'.fbx',src['objects'])
        audit={}
        for row in src['objects']:
            key=row['id'];mesh=handles[key]
            assert key not in items
            n=mesh.get_num_triangles(0)
            assert mesh.get_name()==name+'_'+key,(mesh.get_name(),key)
            assert n>=row['tri']*.985 and master.has_vertex_colors(mesh) and (not uvs or uvs(mesh,0)>0),(n,key,row)
            m=LIB.load_asset('/Game/Qing/Surfaces/M_Q_'+row['role'])
            if not m:raise RuntimeError('No surface '+row['role'])
            if mesh.get_material(0)!=m:
                mesh.modify();mesh.set_material(0,m);assert LIB.save_loaded_asset(mesh,False)
            if row['collision']:collision(mesh)
            items[key]=(mesh,row,name)
            audit[key]=dict(tris=n,delta=n-row['tri'],label=row['name'],role=row['role'])
        report['data'][name]=audit
        save('Imported '+name)
    assert items and len({v['name'] for _,v,_ in items.values()})==len(items)
    for tone in ['Day','Dusk','Night']:
        assert LEVEL.load_level('/Game/Qing/Maps/'+tone),tone
        trim=plant_trim(tone) if 'SM_Trees' in plan['retired'] else {}
        retired=[]
        for a in ACTORS.get_all_level_actors():
            if not isinstance(a,u.StaticMeshActor):continue
            component=a.get_component_by_class(u.StaticMeshComponent)
            mesh=component.get_editor_property('static_mesh')
            if mesh and mesh.get_name() in gone:
                oldname=mesh.get_name();assert oldname not in retired
                retired.append(oldname)
                assert ACTORS.destroy_actor(a),oldname
        already={a.get_actor_label():a for a in ACTORS.get_all_level_actors()}
        record={'woodland':trim,'removed':retired,'new':len(items),'lights':[],'cameras':[]}
        for key,(mesh,row,group) in items.items():
            label=row['name']
            m=LIB.load_asset('/Game/Qing/Surfaces/M_Q_'+row['role']+('_Night' if tone=='Night' else ''))
            assert m,label
            actor=already.get(label) or ACTORS.spawn_actor_from_object(mesh,pos(0,0,0),rot(0,0))
            assert isinstance(actor,u.StaticMeshActor),label
            actor.modify();actor.set_actor_label(label);actor.set_folder_path(u.Name('Campus/FieldStudy/'+group))
            actor.set_actor_location_and_rotation(pos(0,0,0),rot(0,0),False,True)
            c=actor.get_component_by_class(u.StaticMeshComponent)
            c.modify();c.set_static_mesh(mesh);c.set_material(0,m);c.set_collision_profile_name('BlockAll'if row['collision'] else 'NoCollision')
            c.set_cast_shadow(row.get('shadow',row['role'] not in ('Lantern','Light','Amber','Trim','Herbarium','Dial','Lake')))
            if row.get('max_distance'):c.set_editor_property('ld_max_draw_distance',float(row['max_distance']*100))
        for view in plan['views']:
            label=view['title']+' · '+view['key']
            start=pos(*view['eye']);v=pos(*view['look'])-start
            turn=rot(math.degrees(math.atan2(v.z,math.hypot(v.x,v.y))),math.degrees(math.atan2(v.y,v.x)))
            actor=already.get(label) or ACTORS.spawn_actor_from_class(u.CameraActor,start,turn)
            assert isinstance(actor,u.CameraActor)
            actor.modify();actor.set_actor_label(label);actor.set_folder_path(u.Name('Campus/FieldStudy/Views'))
            actor.set_actor_location_and_rotation(start,turn,False,True)
            c=actor.get_component_by_class(u.CameraComponent);c.modify()
            c.set_editor_property('field_of_view',float(view['fov']));c.set_editor_property('aspect_ratio',16/9)
            record['cameras'].append(label)
        for group,row in lights:
            if tone=='Night' or (not row.get('night_only',True) and tone in row.get('tones',['Day','Dusk'])):
                label=light(row,already)
                poi=next(a for a in ACTORS.get_all_level_actors() if a.get_actor_label()==label)
                poi.set_folder_path(u.Name('Campus/FieldStudy/'+group+'/Lighting'));record['lights'].append(label)
                if 'specular' in row:
                    bulb=poi.get_component_by_class(u.PointLightComponent)
                    bulb.set_editor_property('specular_scale',float(row['specular']))
        known={}
        for a in ACTORS.get_all_level_actors():
            if isinstance(a,u.StaticMeshActor):
                c=a.get_component_by_class(u.StaticMeshComponent)
                m=c.get_editor_property('static_mesh')
                if m:known[m.get_name()]=known.get(m.get_name(),0)+1
        assert not set(known)&gone
        for mesh,_,_ in items.values():assert known.get(mesh.get_name())==1,mesh.get_name()
        assert LEVEL.save_current_level()
        report['maps'][tone]=record
        save('Saved '+tone)
    save('Complete')
if __name__=='__main__':
    try:install()
    except Exception:
        report['errors'].append(traceback.format_exc());save('Failed');raise
