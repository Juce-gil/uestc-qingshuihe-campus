"""Verify the saved autumn edit and its native animation without updating the file."""
import bpy,sys,math,json
from pathlib import Path
src=Path(bpy.data.filepath)
out=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else src.with_suffix('.check.json')
s=bpy.context.scene
current=bool(s.get('detail14_views'))
stats_base={'elements':11004,'crowns':10383,'cameras':100,'details':44} if current else {'elements':11046,'crowns':10425,'cameras':80,'details':24}
revision=bool(s.get('detail15_views'))
if revision:
    stats_base['details']+=s['detail15_views']
    stats_base['cameras']+=s['detail15_views']
moving=[o for o in s.objects if o.type=='MESH' and o.animation_data and o.animation_data.action and o.data.users>=43]
cameras=[o for o in s.objects if o.type=='CAMERA']
shots=[o.name for o in cameras if any(z in o.name for z in ('林间','林下','运动区'))]
stats=dict(blender=bpy.app.version_string,objects=len(s.objects),meshes=len(bpy.data.meshes),cameras=len(cameras),selected=s.camera.name if s.camera else None,extras=shots,animation_length=s.frame_end-s.frame_start+1,fps=s.render.fps,instances=len(moving),drift_meshes=len(set(o.data.name for o in moving)),missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and im.filepath and not Path(bpy.path.abspath(im.filepath)).exists()],external_libraries=[p.name for p in bpy.data.libraries],engine=s.render.engine,material_count=len(bpy.data.materials),collections=len(bpy.data.collections))
def sample(frame):
    s.frame_set(frame)
    return [o.matrix_world.translation.copy() for o in moving]
a,b,c=sample(1),sample(112),sample(289)
stats['seam_error_m']=max([(u-v).length for u,v in zip(a,c)]+[0.0])
stats['active']=sum(1 for u,v in zip(a,b) if (u-v).length>.001)
stats['cycles_count']=sum(1 for o in moving if all(len(fc.keyframe_points)==73 and any(m.type=='CYCLES' for m in fc.modifiers) for fc in o.animation_data.action.fcurves))
stats['passed']=stats['active']==43==stats['cycles_count']==len(moving) and stats['drift_meshes']==1 and stats['animation_length']==(1152 if revision else 288) and stats['fps']==24 and stats['seam_error_m']<.0001 and len(shots)>=5 and bool(s.camera) and not stats['missing']
if s.get('grove_detail'):
    sets=[o for o in s.objects if o.get('instances') and o.name.endswith(' · 实例')]
    grove=[o for o in sets if '林带' in o.name]
    grasses=[o for o in sets if '林下野草' in o.name]
    deps=bpy.context.evaluated_depsgraph_get();deps.update()
    for o in sets:
        assert len(o.data.vertices)==o['instances']
        assert all(a in o.data.attributes for a in ('rotation_z','size_h'))
        assert o.modifiers[0].type=='NODES' and o.modifiers[0].node_group
    copies=sum(1 for ref in deps.object_instances if ref.is_instance and ref.parent and ref.parent.original in sets)
    stats['woodland']={'types':len(sets),'trees':sum(o['instances'] for o in grove),'tufts':sum(o['instances'] for o in grasses),'verified_instances':copies}
    stats['passed']=bool(stats['passed'] and len(sets)==13 and stats['woodland']['trees']==stats_base['crowns'] and stats['woodland']['tufts']==621 and copies==s['grove_detail']==stats_base['elements'])
if s.get('lobby_sets'):
    lenses={o['lobby_id']:list(o.location) for o in cameras if o.get('lobby_id')}
    fills=sum(1 for o in s.objects if o.type=='LIGHT' and o.get('lobby_fill'))
    faces={o['reference_id']:len(o.data.polygons) for o in s.objects if o.type=='MESH' and o.get('reference_id')}
    stats['added_interiors']={'lenses':lenses,'fill_lights':fills,'triangles':faces}
    stats['passed']=bool(stats['passed'] and set(lenses)=={'LIB','PIN','LIR','DOR','DIN'} and len(faces)==7 and fills==10 and sum(faces.values())==59740)
if s.get('living_detail'):
    faces={o['refinement_id']:len(o.data.polygons) for o in s.objects if o.type=='MESH' and o.get('refinement_id') and not o.get('detail14_id') and not o.get('detail15_id')}
    lamps=sum(1 for o in s.objects if o.type=='LIGHT' and o.get('garden_lamp'))
    stats['living_detail']={'triangles':faces,'garden_lamps':lamps}
    stats['passed']=bool(stats['passed'] and not stats['external_libraries'] and len(faces)==5 and sum(faces.values())==46954 and lamps==14)
if s.get('detail_groups'):
    import numpy as np
    from mathutils import Vector as V
    rows=json.loads(s['detail_groups'])
    expected={k:v for groups in rows.values() for k,v in groups.items()}
    additions=[o for o in s.objects if o.type=='MESH' and o.get('detail13_id')]
    cams=[o for o in cameras if o.get('detail_camera')]
    lamps=[o for o in s.objects if o.type=='LIGHT' and o.get('detail_light')]
    one={o['detail13_id']:len(o.data.polygons)for o in additions}
    faults=[]
    plaza=[o for o in s.objects if o.get('detail12_id')]
    assert len(plaza)==4 and sum(len(o.data.polygons)for o in plaza)==7668
    for ob in additions:
        m=ob.data
        if not (m.uv_layers.get('Surface') and m.color_attributes.get('Color') and len(m.loops)==3*len(m.polygons) and m.materials and ob.location.length<.00001):faults.append(ob.name)
        v=np.empty(len(m.vertices)*3,'f4');m.vertices.foreach_get('co',v)
        assert np.isfinite(v).all()
    bases=[Path(__file__).resolve().parents[1]/'SourceAssets',src.parent/'V13/SourceAssets',src.parent/'UE5/SourceAssets']
    source=next((d for d in bases if (d/'DetailViews.json').exists()),None)
    if source is not None:
        def read(k):return json.loads((source/(k+'.json')).read_text('utf-8-sig'))
        x={item['key']:item for item in read('DetailViews')}
        assert set(o['detail_camera']for o in cams)==set(x)
        for o in cams:
            row=x[o['detail_camera']]
            assert (o.location-V(row['eye'])).length<.0001
            assert abs(math.degrees(o.data.angle)-row['fov'])<.001
            assert (V(row['look'])-o.location).normalized().dot(o.matrix_world.to_quaternion() @ V((0,0,-1)))>.99999
        assert one=={r['id']:r['tri']for k in rows for r in read(k)['objects']}
        target={l['name']:l['point'] for group in (*rows,'PlazaPolish',*list(json.loads(s.get('detail14_groups','{}'))),*list(json.loads(s.get('detail15_groups','{}'))))for l in read(group)['lights']}
        for o in lamps:
            assert (o.location-V(target[o.name])).length<.0002
        assert len(lamps)==len(target)
    stats['photo_detail']=dict(groups=rows,cameras=len(cams),lamps=len(lamps),meshes=len(one),triangles=sum(one.values()),plaza_meshes=len(plaza),invalid=faults,compared_with_source=bool(source))
    stats['passed']=bool(stats['passed'] and not faults and one==expected and len(cams)==s['detail_view_count']==stats_base['details'] and len(cameras)==stats_base['cameras'] and len(lamps)==s['detail_light_count'] and len(one)==len(additions)==54 and sum(one.values())==s['detail_triangles']==1018337)
if current:
    assert not bpy.data.libraries and not list(bpy.utils.blend_paths(absolute=True,packed=False))
    details=json.loads(s['detail14_groups'])
    assert len(details)==9
    models=[o for o in s.objects if o.type=='MESH' and o.get('detail14_id')]
    check={}
    for o in models:
        label=o['detail_set']
        assert label in details and o.data.uv_layers.active and o.data.materials and o.data.color_attributes
        assert len(o.data.loops)==3*len(o.data.polygons)
        check[label]=check.get(label,0)+len(o.data.polygons)
    assert details==check and sum(check.values())==s['detail14_triangles']
    assert len(models)==53 and len(set(o['detail14_id']for o in models))==len(models)
    if source and (source/'Campus14.json').exists():
        manifest=read('Campus14')
        assert {o['detail14_id']:len(o.data.polygons) for o in models}=={a['id']:a['tri']for k in manifest['sets']for a in read(k)['objects']}
        assert set(v['key']for v in manifest['views'])==set(o['detail_camera']for o in bpy.data.collections['导览 · 20 处新景'].objects)
    assert len(bpy.data.collections['导览 · 20 处新景'].objects)==s['detail14_views']==20
    assert len([o for o in lamps if o['detail_light']in details])==s['detail14_lights']==45
    people=[o for o in s.objects if 'visitor_id'in o]
    assert len(people)==208 and len(set(o['visitor_id']for o in people))==208
    assert len(set(o['model_variant']for o in people))==8
    assert len(set(o['route_index']for o in people if o['route_index']>=0))==58
    def poses(f):
        s.frame_set(f);bpy.context.view_layer.update()
        xyz=[];motion=[]
        for o in people:
            rig=o.children[0];skin=rig.children[0]
            assert rig.type=='ARMATURE' and skin.type=='MESH' and len(skin.data.polygons)>4500
            assert any(mod.type=='ARMATURE' and mod.object==rig for mod in skin.modifiers)
            a=rig.animation_data.nla_tracks[0].strips[0].action
            route=int(o['route_index'])
            assert a.name=={-1:'AS_Idle',-2:'AS_Read',-3:'AS_Meal'}.get(route,'AS_Walk')
            xyz.append(o.matrix_world.translation[:])
            motion.append(rig.pose.bones['FootL' if route>=0 else 'HandR'].matrix.translation[:])
        return np.asarray(xyz),np.asarray(motion)
    p0,d0=poses(1);p1,d1=poses(12)
    diff=np.linalg.norm(p1-p0,axis=1)*s.render.fps/11.
    anim=np.linalg.norm(d1-d0,axis=1)
    track=np.asarray([int(o['route_index'])for o in people])
    assert [int((track==k).sum())for k in (-1,-2,-3)]==[18,8,8]
    assert np.all((diff[track>=0]>.65)&(diff[track>=0]<1.55)) and np.all(diff[track<0]<1.e-5)
    assert np.all(anim[track<-1]>.00001) and np.all(anim[track>=0]>.001)
    stats['extras14']=dict(groups=details,meshes=len(models),new_lights=s['detail14_lights'],visitors=len(people),
        actors=json.loads(s['detail14_crowd']),animated_hands=int((anim[track<-1]>.00001).sum()),animated_feet=int((anim[track>=0]>.001).sum()))
    s.frame_set(1)
if revision:
    from collections import Counter
    groups=json.loads(s['detail15_groups'])
    group_counts={k:{} for k in groups}
    models=[o for o in s.objects if o.get('detail15_id')]
    motion=[o for o in models if o.get('lake_track')]
    for o in models:
        assert o.type=='MESH' and o.data.uv_layers.active and o.data.materials and o.data.color_attributes
        assert len(o.data.loops)==3*len(o.data.polygons)
        xyz=np.empty((len(o.data.vertices),3),'f4');o.data.vertices.foreach_get('co',xyz.ravel())
        assert np.isfinite(xyz).all()
        group_counts[o['detail_set']][o['detail15_id']]=len(o.data.polygons)
    assert {k:sum(t.values())for k,t in group_counts.items()}==groups
    assert len(motion)==11 and sum(groups.values())==s['detail15_triangles']
    assert len([o for o in lamps if o['detail_light']in groups])==s['detail15_lights']
    if source:
        manifest=read('Campus15')
        assert set(manifest['sets'])==set(groups)
        expected={k:{item['id']:item['tri'] for item in read(k)['objects']} for k in groups}
        assert expected==group_counts
        before={r['id']:r for r in read('manifest')['objects']+read('Accents')['objects']}
        assert not any(s.objects.get(before[k]['name']) for k in manifest['retired'])
        assert Counter(t['id'] for t in read('SwanLake')['tracks'])==Counter(o['detail15_id'] for o in motion)
        assert len(manifest['views'])==len(bpy.data.collections['导览 · 1.5 新机位'].objects)==s['detail15_views']
    def where(frame):
        s.frame_set(frame)
        return np.array([np.asarray(o.matrix_world)for o in motion])
    f1,f2,f3,f4=where(1),where(258),where(679),where(1153)
    moved=np.max(abs(f1-f2)+abs(f1-f3),axis=(1,2))
    cycle_error=float(np.max(abs(f1-f4)))
    assert (moved>.001).all() and cycle_error<.0001,(moved,cycle_error)
    stats['extras15']=dict(additions=groups,views=s['detail15_views'],unique_meshes=sum(len(g)for g in group_counts.values()),
        mesh_actors=len(models),motion_tracks=len(motion),lights=s['detail15_lights'],seam=cycle_error)
    s.frame_set(1)
out.write_text(json.dumps(stats,indent=2,ensure_ascii=False),'utf-8')
print('QING',repr(stats),flush=True)
assert stats['passed'],stats

