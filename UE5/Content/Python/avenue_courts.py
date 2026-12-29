"""Install Blender-made avenue furniture and sports courts, with a native 12 s falling-leaf loop."""
import os,sys,traceback,json
from pathlib import Path
import unreal as u
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(root/'Content'/'Python'))
from assemble_campus import ACTORS,LIB,LEVEL,import_group,collision
from build_looks import add_camera,rot,pos
source=json.loads((root/'SourceAssets'/'Scenic.json').read_text(encoding='utf8'))
out=root/'Saved'/'Scenic.json'
report={'errors':[],'new_details':source['counts'],'levels':{},'step':'start'}
def save(s):
    report['step']=s
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    u.log('[QingScenic] '+s)
def stadium_lighting(tone,existing):
    if tone!='Night':return 0
    import math
    layout=json.loads((root/'SourceAssets'/'ScenicLayout.json').read_text('utf8'))
    lights=0
    for sport,subset,offsets,z in [('soccer',[0,3],[-.75,0,.75],9.004),('tennis',[0,1,5],[-.75,.75],8.099)]:
        for index in subset:
            pitch=layout[sport][index]
            x0,y0=pitch['center'];angle=pitch['angle']
            w=pitch['width']*.5+(.05 if sport=='soccer' else -.08)
            length=pitch['length']*.5-(.08 if sport=='soccer' else .37)
            for side in (-1.,1.):
                for offset in offsets:
                    x=length*offset;y=(w-.23)*side
                    p=pos(x0+x*math.cos(angle)-y*math.sin(angle),y0+x*math.sin(angle)+y*math.cos(angle),z)
                    direction=rot(-36 if sport=='soccer' else -42,90*side-math.degrees(angle))
                    lights+=1;label='运动区 · 场灯 %02d'%lights
                    lamp=existing.get(label) or ACTORS.spawn_actor_from_class(u.SpotLight,p,direction)
                    lamp.modify();lamp.set_actor_label(label);lamp.set_folder_path(u.Name('Campus/Sport/Night'))
                    lamp.set_actor_location_and_rotation(p,direction,False,True)
                    beam=lamp.get_component_by_class(u.SpotLightComponent)
                    beam.set_mobility(u.ComponentMobility.MOVABLE)
                    beam.set_cast_shadows(False);beam.set_light_color(u.LinearColor(.873,.946,1.,1.),False)
                    beam.set_attenuation_radius(3150. if sport=='soccer' else 3240.)
                    beam.set_outer_cone_angle(59. if sport=='soccer' else 72.);beam.set_inner_cone_angle(25. if sport=='soccer' else 44.)
                    beam.set_source_radius(34.);beam.set_intensity(390. if sport=='soccer' else 345.)
                    beam.set_editor_property('max_draw_distance',15600.)
                    beam.set_editor_property('max_distance_fade_range',4800.)
    # Low secondary bounce under the trees, with a short distance fade.
    from build_looks import place_bulb
    if '林下 · 暖光' not in existing:place_bulb('林下 · 暖光',(-137.29,-395.29,4.75),(1.,.786,.476),21.,9.,125.,4200.)
    if '木屋 · 漫反射' not in existing:place_bulb('木屋 · 漫反射',(-109.68,-389.75,4.16),(1.,.72,.398),28.,10.5,118.,4900.)
    return lights
def setup(tone,meshes):
    if not LEVEL.load_level('/Game/Qing/Maps/'+tone):raise RuntimeError(tone)
    existing={a.get_actor_label():a for a in ACTORS.get_all_level_actors()}
    folder='/Game/Qing/Tours';title='LS_Leaves_'+tone
    if not LIB.does_directory_exist(folder):LIB.make_directory(folder)
    if LIB.does_asset_exist(folder+'/'+title):
        if os.environ.get('QING_REPLACE')!='1':raise RuntimeError('Use a staging copy')
        seq=LIB.load_asset(folder+'/'+title)
        for b in list(seq.get_bindings()):b.remove()
        for t in list(seq.get_tracks()):seq.remove_track(t)
    else:seq=u.AssetToolsHelpers.get_asset_tools().create_asset(title,folder,u.LevelSequence,u.LevelSequenceFactoryNew())
    seq.set_display_rate(u.FrameRate(24,1));seq.set_playback_start(0);seq.set_playback_end(288)
    def spawn(obj,row,material,label,point):
        actor=existing.get(label)
        if actor is None:actor=ACTORS.spawn_actor_from_object(obj,point,rot(0,0))
        if not actor:raise RuntimeError('Scenery actor '+label)
        actor.modify();actor.set_actor_label(label)
        actor.set_folder_path(u.Name('Campus/Autumn' if label.startswith('银杏') else 'Campus/Sport'))
        comp=actor.get_component_by_class(u.StaticMeshComponent)
        comp.set_material(0,material)
        comp.set_collision_profile_name('BlockAll' if row['collision'] else 'NoCollision')
        return actor,comp
    n=0
    for row in source['objects']:
        key=row['id'];m=meshes[key];role=row['role']
        mat=LIB.load_asset('/Game/Qing/Surfaces/M_Q_'+role+('_Night' if tone=='Night' else ''))
        if not mat: raise RuntimeError('Bad surface '+role)
        if tone=='Day':
            m.set_material(0,mat)
            if row['collision']:collision(m)
            elif not LIB.save_loaded_asset(m,False):raise RuntimeError('Missing '+key)
        if key!='SM_LeafDrift':
            a,c=spawn(m,row,mat,row['name'],pos(0,0,0))
            if key=='SM_StadiumNet':
                c.set_cast_shadow(False); c.set_editor_property('ld_max_draw_distance',15800.)
            if key=='SM_Astro':c.set_cast_shadow(False)
            if key=='SM_CourtLights':c.set_cast_shadow(False)
            n+=1;continue
        for index,frames in enumerate(source['drift']):
            f=frames[0];label='银杏 · 飘叶 %02d'%(index+1)
            a,c=spawn(m,row,mat,label,pos(*f[1:4]))
            c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_cast_shadow(False);c.set_editor_property('ld_max_draw_distance',7800.)
            a.set_actor_rotation(u.Rotator(roll=-f[4],pitch=-f[5],yaw=-f[6]),False)
            a.set_actor_scale3d(u.Vector(f[7],f[7],f[7]))
            track=seq.add_possessable(a).add_track(u.MovieScene3DTransformTrack)
            sec=track.add_section()
            sec.set_range(0,288)
            channels=sec.get_all_channels()
            for fr,x,y,z,roll,pitch,yaw,size in frames:
                transform=[x*100.,-y*100.,z*100.,-roll,-pitch,-yaw,size,size,size]
                for chan,v in zip(channels,transform):
                    chan.add_key(u.FrameNumber(fr),v,interpolation=u.MovieSceneKeyInterpolation.LINEAR)
            n+=1
    player=existing.get('银杏 · 秋风循环')
    if not player:
        player=ACTORS.spawn_actor_from_class(u.LevelSequenceActor,u.Vector(),u.Rotator())
        player.set_actor_label('银杏 · 秋风循环')
        player.set_folder_path(u.Name('Campus/Autumn'))
    player.modify()
    player.set_sequence(seq)
    cfg=player.get_editor_property('playback_settings')
    loop=cfg.get_editor_property('loop_count');loop.set_editor_property('value',-1)
    for k,v in [('loop_count',loop),('auto_play',True),('disable_camera_cuts',True)]:cfg.set_editor_property(k,v)
    player.set_editor_property('playback_settings',cfg)
    if len(seq.get_bindings())!=len(source['drift']):raise RuntimeError('Some clusters unbound')
    if not LIB.save_loaded_asset(seq,False):raise RuntimeError('Failed to save '+title)
    for cam in source['cameras']:
        label=cam['title']+' · '+cam['key']
        if label not in existing:add_camera(cam['key'],cam['title'],cam['eye'],cam['look'],cam['fov'])
    lamps=stadium_lighting(tone,existing)
    if not LEVEL.save_current_level():raise RuntimeError('Save failed '+tone)
    report['levels'][tone]={'field_lights':lamps,'scenic_actors':n,'camera_count':len(source['cameras']),'leaf_tracks':len(seq.get_bindings())}
    save('Saved '+tone)
if __name__=='__main__':
    try:
        save('Reading scene dressing')
        meshes=import_group('Scenic.fbx',source['objects'])
        report['meshes']={k:v.get_num_triangles(0) for k,v in meshes.items()}
        if len(meshes)!=len(source['objects']):raise RuntimeError('FBX set incomplete')
        for tone in os.environ.get('QING_TONES','Day Dusk Night').split():setup(tone,meshes)
        save('Complete')
    except Exception:
        report['errors'].append(traceback.format_exc());save('Failed');raise
