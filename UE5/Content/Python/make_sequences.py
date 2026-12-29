"""Bake editable real camera moves into three Level Sequences, preserving the exploration maps.
All shots move in the 3D world. Visibility and lighting are evaluated by the Unreal renderer.
"""
import unreal as u
from pathlib import Path
import os, json, traceback, math
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
actor_sys=u.get_editor_subsystem(u.EditorActorSubsystem)
assets=u.EditorAssetLibrary
factory=u.AssetToolsHelpers.get_asset_tools()
dest='/Game/Qing/Tours'
report={'fps':24,'sequences':{},'errors':[]}
logfile=root/'Saved'/'CameraTours.json'
# Lens is inherited from the editor camera. Offsets below are local camera-space metres.
shots={
  'Day':[
    ('central',96,(0.,-19.,7.),(48.,19.,-11.),0,-.5),
    ('avenue',120,(-2.,.05,-.08),(16.9,-.29,.14),0,0),
    ('cabins',84,(-.52,-1.38,.04),(.93,.64,-.03),1.82,-2.31),
    ('time_square',84,(-1.21,-1.25,.18),(.74,1.61,.36),4.27,-5.64),
    ('motto',84,(-2.38,-2.31,.35),(.85,.435,.092),1.68,-.95),
    ('workshop',60,(-.077,-.16,.043),(.412,.246,-.066),1.51,-2.05),
    ('seminar',60,(-.044,.285,.073),(.493,-.196,-.013),-2.12,1.45),
    ('atrium',96,(-.15,-.78,.07),(.47,.78,1.38),2.09,-2.14),
    ('commons',84,(-.18,.11,.025),(.71,-.08,-.052),1.,.7),
    ('dormitory',72,(-.03,.068,.009),(.78,-.071,.004),.71,-.68),
    ('canteen',84,(-.51,.25,.11),(1.12,.24,.039),0,-.34),
  ],
  'Dusk':[
    ('clock',120,(-5.,-14.,1.),(8.,11.,.1),3.87,-3.53),
    ('clock_dusk',96,(1.,-3.,.6),(9.,4.71,-.74),.29,1.34)
  ],
  'Night':[
    ('main_side',96,(-.87,.11,.061),(5.99,4.683,.091),1.32,-1.54),
    ('main',84,(-4.,-.31,.19),(5.95,.11,-.1),0.,0.),
    ('waterlight',120,(-1.,-.75,.28),(2.1,.61,-.08),.84,-1.07)
  ]
}
def save():
    logfile.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
def camera_time_keys(cam,offset,delta):
    pos=cam.get_actor_location()
    r=cam.get_actor_rotation()
    yaw=math.radians(r.yaw)
    a,b,c=offset
    x=pos.x+100*(a*math.cos(yaw)-b*math.sin(yaw))
    y=pos.y+100*(a*math.sin(yaw)+b*math.cos(yaw))
    return [x,y,pos.z+100*c,r.roll,r.pitch,r.yaw+delta,1.,1.,1.]
def bake(scenario):
    level='/Game/Qing/Maps/'+scenario
    if not editor.load_level(level):raise RuntimeError('Missing '+scenario)
    cams={a.get_actor_label().split(' · ')[-1]:a for a in actor_sys.get_all_level_actors() if isinstance(a,u.CameraActor)}
    name='LS_Campus_'+scenario
    path=dest+'/'+name
    if assets.does_asset_exist(path):
        seq=assets.load_asset(path)
        if os.environ.get('QING_REPLACE')!='1':
            u.log_warning('Existing sequence preserved '+path)
            return
        for binding in list(seq.get_bindings()):binding.remove()
        for track in list(seq.get_tracks()):seq.remove_track(track)
    else:seq=factory.create_asset(name,dest,u.LevelSequence,u.LevelSequenceFactoryNew())
    if not seq:raise RuntimeError('Failed to create '+name)
    seq.set_display_rate(u.FrameRate(24,1))
    seq.set_playback_start(0)
    tick=0
    total=sum(s[1] for s in shots[scenario])
    seq.set_playback_end(total)
    cuts=seq.add_track(u.MovieSceneCameraCutTrack)
    info={'asset':path,'duration_frames':total,'shots':[]}
    report['sequences'][scenario]=info
    for key,length,start,finish,yaw_a,yaw_b in shots[scenario]:
        cam=cams[key];end=tick+length
        b=seq.add_possessable(cam)
        track=b.add_track(u.MovieScene3DTransformTrack)
        section=track.add_section()
        section.set_range(tick,end)
        channels=section.get_all_channels() if hasattr(section,'get_all_channels') else section.get_channels()
        if len(channels)<9:raise RuntimeError('Missing transform channels on '+key)
        start_val=camera_time_keys(cam,start,yaw_a)
        end_val=camera_time_keys(cam,finish,yaw_b)
        for frame,values in ((tick,start_val),(end-1,end_val)):
            for channel,val in zip(channels,values):
                channel.add_key(u.FrameNumber(frame),val,interpolation=u.MovieSceneKeyInterpolation.LINEAR)
        cut=cuts.add_section()
        cut.set_range(tick,end)
        if hasattr(seq,'get_binding_id'):bid=seq.get_binding_id(b)
        else:
            bid=u.MovieSceneObjectBindingID()
            bid.set_editor_property('guid',b.get_id())
        cut.set_camera_binding_id(bid)
        info['shots'].append({'key':key,'in':tick,'out':end-1,'start_cm':start_val[:3],'finish_cm':end_val[:3]})
        tick=end
    # A camera cut track may be set to auto-size in the editor. Restore the explicit ranges.
    for part,speed in zip(cuts.get_sections(),info['shots']):part.set_range(speed['in'],speed['out']+1)
    if not assets.save_loaded_asset(seq,False):raise RuntimeError('Cannot save '+path)
    u.log('[QingTour] '+name+' '+str(total)+' frames, '+str(len(cuts.get_sections()))+' cuts')
    save()
if __name__=='__main__':
    try:
        if not assets.does_directory_exist(dest):assets.make_directory(dest)
        for tone in os.environ.get('QING_TONES','Day Dusk Night').split():bake(tone)
        save()
    except Exception:
        report['errors'].append(traceback.format_exc());save();raise

