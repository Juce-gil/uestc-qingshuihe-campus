"""Create the editable Blender file, one shared rig, eight FBX skins and two loop clips.
Run Blender 4.5 background, using --python author.py. Exported vertices use cm and
JSON positions use metres. No root displacement, add runtime travel along local +X.
"""
from pathlib import Path
import sys, os, math, json, traceback
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from plate import *
from kinematics import *
from mathutils import Matrix,Quaternion,Vector as V
def rig_unit(sc=1.,coll=None):
    data=bpy.data.armatures.new('Walker')
    cog=bpy.data.objects.new('Armature',data)
    (coll or bpy.context.scene.collection).objects.link(cog)
    data.display_type='STICK';cog.show_in_front=False
    bpy.ops.object.select_all(action='DESELECT')
    cog.select_set(True);bpy.context.view_layer.objects.active=cog
    bpy.ops.object.mode_set(mode='EDIT')
    eb={}
    for name,v in BONES.items():
        b=data.edit_bones.new(name)
        b.head=V(v['head'])*sc;b.tail=V(v['tail'])*sc
        b.use_deform=True
        if v['parent']:b.parent=eb[v['parent']]
        eb[name]=b
    bpy.ops.object.mode_set(mode='OBJECT')
    return cog
def bind(cog,obj,g):
    groups={k:obj.vertex_groups.new(name=k)for k in BONES}
    for i,ws in enumerate(g.w):
        for n,f in ws:
            if f>0:groups[n].add([i],f,'REPLACE')
    obj.parent=cog
    mod=obj.modifiers.new('Walk','ARMATURE')
    mod.object=cog;mod.use_vertex_groups=True
    mod.use_deform_preserve_volume=False
    obj['label']=g.label;obj['code']=g.name
    obj['scale_for_nominal_height']=g.height/float(max(g.P[:,2]))
def action(rig,name,count,func,sc):
    anim=bpy.data.actions.new(name)
    anim.use_fake_user=True
    rig.animation_data_create()
    rig.animation_data.action=anim
    old={}
    for f in range(1,count+2):
        pose_m=func((f-1)/count)
        world={}
        for n,b in BONES.items():
            p=rig.pose.bones[n]
            R,t=pose_m[n]
            M=Matrix(R.tolist()).to_4x4()
            M.translation=V(t)*sc
            local=p.bone.matrix_local
            parent=world[b['parent']] if b['parent'] else Matrix.Identity(4)
            delta=local.inverted()@parent.inverted()@M@local
            q=delta.to_quaternion().normalized()
            if n in old and old[n].dot(q)<0:q.negate()
            old[n]=q.copy()
            p.rotation_mode='QUATERNION'
            p.location=delta.translation if n=='Pelvis' else V((0,0,0))
            p.rotation_quaternion=q
            p.keyframe_insert('rotation_quaternion',frame=f,group=n)
            if n=='Pelvis':p.keyframe_insert('location',frame=f,group=n)
            world[n]=M
    for track in anim.fcurves:
        for key in track.keyframe_points:key.interpolation='LINEAR'
        track.update()
    return anim
def test(cog,obj,mesh,clips,unit):
    s=bpy.context.scene;faults={}
    for act,count,fn in clips:
        cog.animation_data.action=act
        s.frame_end=count+1
        err=0.
        for i in range(0,count+1,2):
            s.frame_set(i+1);bpy.context.view_layer.update()
            ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            pts=np.empty((len(mesh.P),3),'f4')
            ev.data.vertices.foreach_get('co',pts.ravel())
            expected=deform(mesh,fn(i/count))
            err=max(err,float(np.max(np.linalg.norm(pts/unit-expected,axis=1))))
        assert err<.00004,(act.name,err)
        faults[act.name]=round(err,8)
    return faults
def export_fbx(filepath,objs,action):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    state=bpy.ops.export_scene.fbx(filepath=str(filepath),use_selection=True,
        object_types={'MESH','ARMATURE'} if not action else {'ARMATURE'},
        use_mesh_modifiers=False,apply_scale_options='FBX_SCALE_NONE',
        apply_unit_scale=True,global_scale=1.,axis_forward='-Y',axis_up='Z',
        armature_nodetype='NULL',bake_space_transform=False,add_leaf_bones=False,
        use_armature_deform_only=False,primary_bone_axis='Y',secondary_bone_axis='X',
        use_triangles=True,mesh_smooth_type='FACE',colors_type='SRGB',
        prioritize_active_color=True,bake_anim=action,bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,bake_anim_step=1.,
        bake_anim_simplify_factor=0.,use_custom_props=False,
        path_mode='AUTO',embed_textures=False)
    assert 'FINISHED' in state
def make_clips(cog,u):
    return [(action(cog,key,N,fn,u),N,fn)for key,N,fn in [('AS_Walk',COUNT,pose),('AS_Idle',120,idle)]]
def publish(files):
    s=fresh();s.unit_settings.scale_length=.01
    rig=rig_unit(100.)
    meshes=[]
    for i,g in enumerate(files):
        name='SK_Walker%02d'%(i+1)
        obj=skin(g,g.P*100.,name)
        bind(rig,obj,g);meshes.append(obj)
        bpy.context.view_layer.update()
        export_fbx(root/(name+'.fbx'),[rig,obj],False)
    clips=make_clips(rig,100.)
    report=test(rig,meshes[0],files[0],clips,100.)
    for a,n,fn in clips:
        rig.animation_data.action=a
        s.frame_end=n+1
        s.frame_set(1);bpy.context.view_layer.update()
        export_fbx(root/(a.name+'.fbx'),[rig],True)
    print('FBX_SKIN_ERRORS',report,flush=True)
    return report
def archive(files):
    s=fresh();s.name='清水河 · 秋日行人'
    studio(s)
    rigs=[];skins=[]
    for i,g in enumerate(files):
        coll=bpy.data.collections.new('%02d · %s'%(i+1,g.label));s.collection.children.link(coll)
        rig=rig_unit(1.,coll)
        rig.name='WalkerRig%02d'%(i+1)
        obj=skin(g,coll=coll);bind(rig,obj,g)
        if i==0:
            clips=make_clips(rig,1.)
            print('BLEND_SKIN_ERRORS',test(rig,obj,g,clips,1.),flush=True)
        rig.animation_data_create();rig.animation_data.action=clips[0][0];rig.animation_data.action_slot=clips[0][0].slots[0]
        rig.location.y=(i-3.5)*.745
        rig.scale=(g.height/max(g.P[:,2]),)*3
        rig.rotation_euler.z=(-.175 if i in [1,2,5]else .18)
        rig['target_speed_m_s']=TARGET_SPEED*rig.scale.x
        rig['cycle_seconds']=DURATION
        rig['label']=g.label;rig['forward']='+X'
        rigs.append(rig);skins.append(obj)
    s.frame_start=1;s.frame_end=COUNT
    s.frame_set(2)
    view(s,1800,640,(0,0,.964),dir=(9,0,1.12),span=6.1)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=rigs[0]
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.overlay.show_overlays=False;sp.shading.type='SOLID'
            sp.shading.color_type='VERTEX';sp.shading.light='STUDIO'
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=5
            sp.region_3d.view_location=(0,0,.94);sp.region_3d.view_distance=5
    note=bpy.data.texts.new('阅读说明')
    note.write('秋日行人 · 8 款原创成人校园角色\\n每组人物共享骨架命名与两个动作。\\nAS_Walk 原地步行，30 fps，帧 1–32，帧 33 回环。\\nAS_Idle 原地站立，帧 1–120，帧 121 回环。\\n人物脚下为原点。前方为 +X，Z 是上方。\\n每个骨架的自定义属性 target_speed_m_s 给出建议行进速度。\\n每个网格的顶点色 Color 存放衣物配色。\\n'.replace('\\n','\n'))
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'CampusWalkers.blend'),compress=True)
def save_json(data,report):
    meta=dict(n=8,forward='+X',up='+Z',unit='metre',FBX_unit='cm',FBX_standard='metres before pose * 100, object scale 1.0, apply listed scale in level',
        bones=list(BONES),material='M_Walker',color='Color',color_encoding='sRGB uint8',fps=FPS,duration=DURATION,reference_speed_m_s=TARGET_SPEED,
        clips=[dict(name='AS_Walk',frames=COUNT+1,duration=DURATION),dict(name='AS_Idle',frames=121,duration=4.0)],joint_error=report,people=[])
    for i,g in enumerate(data):
        scale=g.height/float(np.max(g.P[:,2]))
        rec=dict(name=g.name,title=g.label,fbx='SK_Walker%02d.fbx'%(i+1),
            vertex_count=len(g.p),triangle_count=len(g.f),height=g.height,
            scale=round(scale,8),speed=round(TARGET_SPEED*scale,8),duration=DURATION)
        meta['people'].append(rec.copy())
        if os.getenv('WALK_JSON','1')=='1':
            data=dict(rec)
            frames=[];norm=[]
            for j in range(16):
                p=deform(g,pose(j/16.))
                frames.append((p*scale).round(6).tolist())
                norm.append(normals(p,g.F).round(5).tolist())
            data.update(vertices=(g.P*scale).round(6).tolist(),normals=normals(g.P,g.F).round(5).tolist(),
                colors=g.C.tolist(),triangles=g.F.tolist(),frames=frames,frames_normals=norm)
            (root/('Walk_%02d.json'%(i+1))).write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False),'utf8')
    (root/'Walkers.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False),'utf8')
    return meta
if __name__=='__main__':
    data=[Person(i) for i in range(8)]
    if os.getenv('BLEND_ONLY')=='1':archive(data)
    else:
        report=publish(data)
        archive(data)
        save_json(data,report)
    print('FINISHED',flush=True)
