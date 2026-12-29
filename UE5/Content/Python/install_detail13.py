"""Integrate original decorative meshes into the three lighting variants. Work on a copy.
Use fresh source assets for reimport. Existing geometry is re-used by semantic mesh ID.
"""
import unreal as u,sys,os,json,traceback
from pathlib import Path
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(root/'Content'/'Python'))
from assemble_campus import ACTORS,LEVEL,LIB,SRC,import_group
from install_life_and_shore import light
from build_looks import pos,rot
from qing_style import material
master=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
uvs=getattr(master,'get_num_uv_channels',None) or getattr(master,'get_num_u_v_channels',None)
report={'step':'Start','errors':[],'data':{},'maps':{},'shaders':[]}
def save(step):
    report['step']=step
    (root/'Saved'/'PhotoDetails.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    u.log('[PhotoDetails] '+step)
def setv(o,k,v):
    o.set_editor_property(k,v)
def install():
    roles=os.getenv('QING_SURFACES','Fans Cedar Lantern Herbarium Stone Grass Tarmac Foliage Canopy Litter Pool Print Orchard Plumage Drift Lake').split()
    for role in roles:
        for night in [False,True]:
            m=material(role,night)
            report['shaders'].append(m.get_name())
        save('Material '+role)
    lamps=[]
    groups=[]
    mall={}
    for group in ('AutumnGrove','Stonework','Eastbank','RoomCraft','CampusGarden','Riverside','WindowStudy','Courtyard','Stacks'):
        j=SRC/(group+'.json')
        if not j.is_file():continue
        src=json.loads(j.read_text('utf-8-sig'))
        lamps.extend((group,light_data) for light_data in src.get('lights',[]))
        handles=import_group(group+'.fbx',src['objects'])
        groups.append(group)
        audit={'meshes':{},'counts':src.get('counts',src.get('props',{}))}
        for item in src['objects']:
            label=item['name'];key=item['id'];mesh=handles[key]
            assert key not in mall and item['collision']==False
            n=mesh.get_num_triangles(0)
            assert mesh.get_name()==group+'_'+key,mesh.get_name()
            assert n>=item['tri']*.997 and master.has_vertex_colors(mesh) and (not uvs or uvs(mesh,0)>0),key
            m=LIB.load_asset('/Game/Qing/Surfaces/M_Q_'+item['role'])
            if not m:raise RuntimeError('No surface '+item['role'])
            if mesh.get_material(0)!=m:
                mesh.modify();mesh.set_material(0,m)
                if not LIB.save_loaded_asset(mesh,False):raise RuntimeError(key)
            mall[key]=(mesh,item,group)
            audit['meshes'][key]=dict(triangles=n,import_delta=n-item['tri'],role=item['role'],label=label)
        report['data'][group]=audit;save('Read '+group)
    assert 'AutumnGrove'in groups and mall
    assert len({item['name'] for _,item,_ in mall.values()})==len(mall)
    for tone in ('Day','Dusk','Night'):
        if not LEVEL.load_level('/Game/Qing/Maps/'+tone):raise RuntimeError(tone)
        existing={a.get_actor_label():a for a in ACTORS.get_all_level_actors()}
        wild=LIB.load_asset('/Game/Qing/Surfaces/M_Q_Drift'+('_Night' if tone=='Night' else ''))
        hits=0
        if wild:
            for actor in existing.values():
                if not isinstance(actor,u.StaticMeshActor):continue
                comp=actor.get_component_by_class(u.StaticMeshComponent)
                mesh=comp.get_editor_property('static_mesh')
                if mesh and mesh.get_name().endswith('_SM_Wildfowl'):
                    actor.modify();comp.modify();comp.set_material(0,wild);comp.set_cast_shadow(False)
                    hits+=1
            assert hits==1,('Water birds',hits)
        r={'new_meshes':len(mall),'lights':[]}
        for key,(mesh,item,group) in mall.items():
            name=item['name']
            m=LIB.load_asset('/Game/Qing/Surfaces/M_Q_'+item['role']+('_Night' if tone=='Night' else ''))
            if not m:raise RuntimeError(name)
            actor=existing.get(name) or ACTORS.spawn_actor_from_object(mesh,pos(0,0,0),rot(0,0))
            actor.modify();actor.set_actor_label(name);actor.set_folder_path(u.Name('Campus/'+group))
            actor.set_actor_location_and_rotation(pos(0,0,0),rot(0,0),False,True)
            c=actor.get_component_by_class(u.StaticMeshComponent)
            c.modify();c.set_static_mesh(mesh);c.set_material(0,m);c.set_collision_profile_name('NoCollision')
            c.set_cast_shadow(item.get('shadow',item['role'] not in ('Lantern','Light','Amber','Trim','Herbarium','Dial')))
            if item.get('max_distance'):setv(c,'ld_max_draw_distance',float(item['max_distance']*100))
        views=SRC/'DetailViews.json'
        r['closeups']=[]
        if views.exists():
            import math
            for cam in json.loads(views.read_text(encoding='utf8')):
                name=cam['title']+' · '+cam['key']
                here=pos(*cam['eye']); delta=pos(*cam['look'])-here
                turn=rot(math.degrees(math.atan2(delta.z,math.hypot(delta.x,delta.y))),math.degrees(math.atan2(delta.y,delta.x)))
                body=existing.get(name) or ACTORS.spawn_actor_from_class(u.CameraActor,here,turn)
                assert isinstance(body,u.CameraActor),name
                body.modify();body.set_actor_label(name);body.set_folder_path(u.Name('Campus/Closeups'))
                body.set_actor_location_and_rotation(here,turn,False,True)
                lens=body.get_component_by_class(u.CameraComponent)
                lens.modify();setv(lens,'field_of_view',float(cam['fov']));setv(lens,'aspect_ratio',16/9)
                r['closeups'].append(name)
        for group,ldata in lamps:
            if tone=='Night' or (not ldata.get('night_only',True) and tone in ldata.get('tones',['Dusk','Day'])):
                label=light(ldata,existing)
                actor=next(a for a in ACTORS.get_all_level_actors() if a.get_actor_label()==label)
                actor.set_folder_path(u.Name('Campus/'+group+'/Lighting'))
                r['lights'].append(label)
        assert LEVEL.save_current_level(),tone
        report['maps'][tone]=r
        save('Saved '+tone)
    save('Complete')
if __name__=='__main__':
    try:install()
    except Exception:
        report['errors'].append(traceback.format_exc());save('Failed');raise
