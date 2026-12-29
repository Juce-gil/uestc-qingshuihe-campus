"""10 s looping lake animation using named fountain meshes. Keeps all ring bases on water."""
from pathlib import Path
import math, os, json, traceback
import unreal as u
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
assets=u.EditorAssetLibrary
output=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Saved'/'Fountain.json'
folder='/Game/Qing/Tours'
report={'cycle_seconds':10,'fps':24,'scenes':{},'errors':[]}
actor_label='西湖 · 喷泉律动'
def emit():
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
def bake(tone):
    if not editor.load_level('/Game/Qing/Maps/'+tone):raise RuntimeError('Unknown scene '+tone)
    key='LS_Fountain_'+tone
    asset=folder+'/'+key
    if assets.does_asset_exist(asset):
        if os.environ.get('QING_REPLACE')!='1':raise RuntimeError('Existing sequence preserved '+asset)
        seq=assets.load_asset(asset)
        for b in list(seq.get_bindings()):b.remove()
        for track in list(seq.get_tracks()):seq.remove_track(track)
    else:
        seq=u.AssetToolsHelpers.get_asset_tools().create_asset(key,folder,u.LevelSequence,u.LevelSequenceFactoryNew())
    if not seq:raise RuntimeError('Unwritable sequence '+key)
    seq.set_display_rate(u.FrameRate(24,1))
    seq.set_playback_start(0);seq.set_playback_end(240)
    picked={}; player=None
    for a in actors.get_all_level_actors():
        if a.get_actor_label()==actor_label and isinstance(a,u.LevelSequenceActor):player=a
        if not isinstance(a,u.StaticMeshActor):continue
        c=a.get_component_by_class(u.StaticMeshComponent)
        m=c.get_editor_property('static_mesh')
        if not m:continue
        for name in ['JetCrown','JetSpray','JetRing']:
            if m.get_name().endswith('SM_'+name):picked[name]=(a,c)
    if len(picked)!=3:raise RuntimeError(str(list(picked)))
    info={'path':asset,'mesh_tracks':{}}
    report['scenes'][tone]=info
    for k,name in enumerate(['JetCrown','JetSpray','JetRing']):
        a,c=picked[name]
        a.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_editor_property('bounds_scale',1.35)
        pos=a.get_actor_location()
        rot=a.get_actor_rotation()
        size=a.get_actor_scale3d()
        track=seq.add_possessable(a).add_track(u.MovieScene3DTransformTrack)
        part=track.add_section()
        part.set_range(0,240)
        channels=part.get_all_channels()
        if len(channels)<9:raise RuntimeError('Incomplete transform track')
        powers=[]
        for f in range(0,241,3):
            t=math.tau*f/240
            z=1.+(.151+.026*k)*math.sin(t*2.-1.4*k)+.075*math.sin(t*4.+1.18*k)+.027*math.sin(t*7.-2.*k)
            powers.append(z)
            # Each jet starts at a world-space elevation of 21.8 cm, even for off-centre mesh pivots.
            values=[pos.x,pos.y,21.8+(pos.z-21.8)*z,rot.roll,rot.pitch,rot.yaw,size.x,size.y,size.z*z]
            for chan,value in zip(channels,values):
                chan.add_key(u.FrameNumber(f),value,interpolation=u.MovieSceneKeyInterpolation.LINEAR)
        info['mesh_tracks'][name]={'amplitude':[min(powers),max(powers)],'scale':size.z,'base_z':pos.z,'keys':len(powers)}
    if player is None:
        player=actors.spawn_actor_from_class(u.LevelSequenceActor,u.Vector(),u.Rotator())
        player.set_actor_label(actor_label)
        player.set_folder_path(u.Name('Campus/Lake'))
    player.modify()
    player.set_sequence(seq)
    settings=player.get_editor_property('playback_settings')
    settings.set_editor_property('auto_play',True)
    loops=settings.get_editor_property('loop_count')
    loops.set_editor_property('value',-1)
    settings.set_editor_property('loop_count',loops)
    settings.set_editor_property('disable_camera_cuts',True)
    player.set_editor_property('playback_settings',settings)
    info['loop']=player.get_editor_property('playback_settings').get_editor_property('loop_count').get_editor_property('value')
    info['autoplay']=player.get_editor_property('playback_settings').get_editor_property('auto_play')
    if info['loop']!=-1 or not info['autoplay']:raise RuntimeError('No autoplay')
    if not assets.save_loaded_asset(seq,False):raise RuntimeError('Cannot save '+key)
    if not editor.save_current_level():raise RuntimeError('Failed to save '+tone)
    u.log('[QingPulse] '+tone+' saved, 3 animated sets')
    emit()
if __name__=='__main__':
    try:
        if not assets.does_directory_exist(folder):assets.make_directory(folder)
        for tone in os.environ.get('QING_TONES','Day Dusk Night').split():bake(tone)
    except Exception:
        report['errors'].append(traceback.format_exc());emit();raise
