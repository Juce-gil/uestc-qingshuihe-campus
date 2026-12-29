"""An optional over-the-shoulder exploration pawn using the original Tideborn rig.
Inherits native DefaultPawn movement, with a collision-aware camera arm and controller attitude."""
import unreal as u
import os, json, traceback
from pathlib import Path
ROOT=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
out=ROOT/'Saved'/'Glide.json'
D='/Game/Qing/Flight'
LIB=u.EditorAssetLibrary
sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
fn=u.SubobjectDataBlueprintFunctionLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
bpops=u.BlueprintEditorLibrary
report={'step':'start','errors':[],'notes':[]}
def stage(name):
    report['step']=name
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    u.log('[QingGlide] '+name)
def bp(name,base):
    path=D+'/'+name
    if LIB.does_asset_exist(path):
        if os.environ.get('QING_REPLACE')!='1':raise RuntimeError('Existing '+path)
        return LIB.load_asset(path)
    factory=u.BlueprintFactory()
    factory.set_editor_property('parent_class',base)
    b=tools.create_asset(name,D,u.Blueprint,factory)
    if not b:raise RuntimeError('Create failed '+path)
    return b
def props(o,**kw):
    for k,v in kw.items():o.set_editor_property(k,v)
def optional(o,**kw):
    for k,v in kw.items():
        try:o.set_editor_property(k,v)
        except Exception as ex:report['notes'].append(str(ex))
def handles(b):
    return sub.k2_gather_subobject_data_for_blueprint(b)
def val(h,b):
    data=fn.get_data(h)
    item=fn.get_object_for_blueprint(data,b)
    return item if item else fn.get_object(data)
def child(b,parent,klass,name):
    for h in handles(b):
        d=fn.get_data(h)
        if str(fn.get_variable_name(d))==name:return h
    args=u.AddNewSubobjectParams(parent_handle=parent,new_class=klass,blueprint_context=b)
    h,err=sub.add_new_subobject(args)
    if not fn.is_valid(fn.get_data(h)):raise RuntimeError(name+' '+str(err))
    if not sub.rename_subobject(h,u.Text(name)):raise RuntimeError('Rename '+name)
    return h
def glider():
    if not LIB.does_directory_exist(D):LIB.make_directory(D)
    b=bp('BP_Tideborn',u.DefaultPawn)
    proto=u.get_default_object(b.generated_class())
    report['components']=[str(fn.get_display_name(fn.get_data(h))) for h in handles(b)]
    root=next(h for h in handles(b) if fn.is_root_component(fn.get_data(h)))
    stage('Building components')
    body=child(b,root,u.SkeletalMeshComponent,'Tideborn')
    arm=child(b,root,u.SpringArmComponent,'ChaseArm')
    camera=child(b,arm,u.CameraComponent,'FlyCamera')
    child(b,root,u.PointLightComponent,'KeySun')
    child(b,root,u.PointLightComponent,'RimSea')
    # Reacquire SCS templates after construction in case the generated class was reinstanced.
    def get(k):
        return val(next(h for h in handles(b) if str(fn.get_variable_name(fn.get_data(h)))==k),b)
    stage('Creating pilot')
    mesh=LIB.load_asset('/Game/Qing/Tideborn/SK_Tideborn')
    clip=LIB.load_asset('/Game/Qing/Tideborn/AS_Flight')
    if not mesh or not clip:raise RuntimeError('Missing Tideborn assets')
    hero=get('Tideborn')
    hero.modify()
    props(hero,skeletal_mesh_asset=mesh,animation_mode=u.AnimationMode.ANIMATION_SINGLE_NODE,
          relative_location=u.Vector(0,0,-122),relative_rotation=u.Rotator(roll=0,pitch=0,yaw=90),
          owner_no_see=False,hidden_in_game=False,cast_shadow=True)
    hero.set_collision_profile_name(u.Name('NoCollision'))
    data=hero.get_editor_property('animation_data')
    props(data,anim_to_play=clip,saved_looping=True,saved_playing=True,saved_play_rate=1.,saved_position=0.)
    props(hero,animation_data=data)
    stage('Placing pilot-only edge lights')
    channels=u.LightingChannels()
    channels.import_text('(bChannel0=True,bChannel1=True,bChannel2=False)')
    props(hero,lighting_channels=channels)
    channels=u.LightingChannels()
    channels.import_text('(bChannel0=False,bChannel1=True,bChannel2=False)')
    for key,p,col,power in [('RimSea',(69,-111,77),(.42,.86,1.),16.),('KeySun',(-161,65,132),(1.,.826,.591),12.5)]:
        lamp=get(key);lamp.modify()
        props(lamp,relative_location=u.Vector(*p),intensity=power,cast_shadows=False,source_radius=52.,
              attenuation_radius=365.,lighting_channels=channels,affects_world=True)
        lamp.set_light_color(u.LinearColor(*col,1.),False)
        report[key]=lamp.get_editor_property('lighting_channels').export_text()
    stage('Framing camera')
    follow=get('ChaseArm');follow.modify()
    props(follow,relative_location=u.Vector(0,0,32),target_arm_length=419.,socket_offset=u.Vector(0,54,65),
          do_collision_test=True,probe_size=11.,use_pawn_control_rotation=True,
          enable_camera_lag=True,camera_lag_speed=13.,camera_lag_max_distance=43.,
          enable_camera_rotation_lag=False,camera_rotation_lag_speed=18.)
    cam=get('FlyCamera');cam.modify()
    props(cam,relative_location=u.Vector(0,0,0),relative_rotation=u.Rotator(roll=0,pitch=-4,yaw=0),
         auto_activate=True,field_of_view=79.,use_pawn_control_rotation=False,constrain_aspect_ratio=False)
    bpops.compile_blueprint(b)
    stage('Preparing inherited movement')
    proto=u.get_default_object(b.generated_class())
    proto.modify()
    props(proto,use_controller_rotation_pitch=True,use_controller_rotation_yaw=True,add_default_movement_bindings=True)
    optional(proto,hidden=False,find_camera_component_when_view_target=True)
    globe=proto.get_editor_property('mesh_component')
    if globe:
        globe.modify()
        props(globe,hidden_in_game=True,cast_shadow=False,owner_no_see=True)
    movement=proto.get_editor_property('movement_component')
    if movement:
        movement.modify()
        props(movement,max_speed=1850.,acceleration=5000.,deceleration=6200.,turning_boost=6.)
    report['pilot_class']=b.generated_class().get_path_name()
    report['mesh']=get('Tideborn').get_editor_property('skeletal_mesh_asset').get_name()
    report['clip']=get('Tideborn').get_editor_property('animation_data').get_editor_property('anim_to_play').get_name()
    if not LIB.save_loaded_asset(b,False):raise RuntimeError('Saving pilot')
    stage('Saving optional game mode')
    mode=bp('BP_GlideMode',u.GameModeBase)
    bpops.compile_blueprint(mode)
    defaults=u.get_default_object(mode.generated_class())
    defaults.modify()
    props(defaults,default_pawn_class=b.generated_class())
    report['mode_class']=mode.generated_class().get_path_name()
    report['default_pawn']=defaults.get_editor_property('default_pawn_class').get_name()
    if not LIB.save_loaded_asset(mode,False):raise RuntimeError('Saving mode')
    stage('Complete')
if __name__=='__main__':
    try:glider()
    except Exception:
        report['errors'].append(traceback.format_exc());stage('Failed');raise
