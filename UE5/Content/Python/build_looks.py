"""Editor build pass. Derive independent user-editable light variants from the imported map."""
import json, os, sys, traceback, math
from pathlib import Path
import unreal as u
R=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(R/'Content'/'Python'))
import qing_style as surf
import qing_foliage as forest
from assemble_campus import spawn, LIB, LEVEL, ACTORS, MAP
manifest=json.loads((R/'SourceAssets'/'manifest.json').read_text(encoding='utf8'))
report={'steps':[],'warnings':[],'failures':[]}
out=R/'Saved'/'QingLook.json'
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
def note(m):
    report['steps'].append(m)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    u.log('[QingLook] '+m)
def optional(a,name,v):
    try:a.set_editor_property(name,v);return True
    except Exception as ex:
        line=name+': '+str(ex)
        if line not in report['warnings']:report['warnings'].append(line)
        return False
def pos(x,y,z):
    return u.Vector(x*100.,-y*100.,z*100.)
def rgb(r,g,b):
    return u.LinearColor(r,g,b,1.)
def rot(p,y):
    return u.Rotator(roll=0.,pitch=p,yaw=y)
def place_bulb(text,p,c,intensity,radius,source=42.,distance=12500.):
    a=spawn(u.PointLight,pos(*p),rot(0,0),text,'Sky/Local')
    b=a.get_component_by_class(u.PointLightComponent)
    b.set_mobility(u.ComponentMobility.MOVABLE)
    b.set_cast_shadows(False)
    b.set_light_color(rgb(*c),False)
    b.set_attenuation_radius(radius*100)
    b.set_intensity(intensity)
    b.set_source_radius(source)
    optional(b,'max_draw_distance',distance)
    optional(b,'max_distance_fade_range',1600.)
def tune_lighting(tone,actors):
    night=tone=='Night';dusk=tone=='Dusk'
    light=next(a for a in actors if isinstance(a,u.DirectionalLight))
    dc=light.get_component_by_class(u.DirectionalLightComponent)
    dc.set_mobility(u.ComponentMobility.MOVABLE)
    light.set_actor_label({'Day':'秋日 · 斜照','Dusk':'暮色 · 暖阳','Night':'月色 · 湖面'}[tone])
    elev,az,illuminance,col,skylux={
        'Day':(-47.,-149.,3.13,(1.,.967,.894),.71),
        'Dusk':(-18.,47.,2.83,(1.,.766,.595),.61),
        'Night':(-27.,122.,.142,(.44,.609,1.),.58)}[tone]
    light.set_actor_rotation(rot(elev,az),False)
    dc.set_intensity(illuminance)
    dc.set_light_color(rgb(*col),False)
    dc.set_dynamic_shadow_distance_movable_light(15800.)
    dc.set_dynamic_shadow_cascades(3)
    optional(dc,'shadow_bias',.42)
    optional(dc,'shadow_slope_bias',.44)
    optional(dc,'light_source_angle',1.48)
    optional(dc,'cascade_distribution_exponent',2.45)
    optional(dc,'atmosphere_sun_light',False)
    note('Loading sky mesh')
    sphere=LIB.load_asset('/Engine/BasicShapes/Sphere.Sphere')
    note('Placing sky mesh')
    dome=ACTORS.spawn_actor_from_object(sphere,pos(0,0,0),rot(0,0))
    dome.set_actor_label('云层 · '+tone)
    dome.set_folder_path(u.Name('Sky'))
    sm=dome.get_component_by_class(u.StaticMeshComponent)
    note('Drawing sky')
    sm.set_material(0,surf.skyline(tone))
    note('Placed sky')
    sm.set_cast_shadow(False)
    sm.set_collision_profile_name('NoCollision')
    dome.set_actor_scale3d(u.Vector(8200,8200,8200))
    sky=next(a for a in actors if isinstance(a,u.SkyLight))
    sc=sky.get_component_by_class(u.SkyLightComponent)
    sc.set_intensity(skylux)
    optional(sc,'real_time_capture',True)
    optional(sc,'lower_hemisphere_color',rgb(.12,.13,.16) if not night else rgb(.012,.015,.026))
    skyat=next(a for a in actors if isinstance(a,u.SkyAtmosphere))
    at=skyat.get_component_by_class(u.SkyAtmosphereComponent)
    optional(at,'sky_luminance_factor',rgb(1.58,1.40,1.30) if dusk else rgb(.88,.92,1.05))
    fog=spawn(u.ExponentialHeightFog,pos(0,0,.07),rot(0,0),'湿润空气','Sky')
    fc=fog.get_component_by_class(u.ExponentialHeightFogComponent)
    for k,v in dict(fog_density=.008 if dusk else (.005 if night else .006),fog_height_falloff=.24,
            fog_inscattering_luminance=rgb(.019,.033,.097) if night else rgb(.72,.612,.514) if dusk else rgb(.60,.756,.82),
            start_distance=3100.,enable_volumetric_fog=False).items():optional(fc,k,v)
    optional(fc,'fog_cutoff_distance',280000.)
    tonev=spawn(u.PostProcessVolume,pos(-91,42,24),rot(0,0),'影调 · '+tone,'Sky')
    tonev.set_editor_property('unbound',True)
    pp=tonev.get_editor_property('settings')
    def pair(k,v):
        if optional(pp,k,v):optional(pp,'override_'+k,True)
    pair('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL)
    pair('auto_exposure_apply_physical_camera_exposure',False)
    pair('auto_exposure_bias',{'Day':.05,'Dusk':.14,'Night':.27}[tone])
    pair('bloom_intensity',.19 if not night else .48)
    pair('vignette_intensity',.19 if not night else .31)
    pair('ambient_occlusion_intensity',.93)
    pair('ambient_occlusion_radius',103.)
    pair('ambient_occlusion_quality',81.)
    pair('screen_space_reflection_intensity',100.)
    pair('screen_space_reflection_quality',81.)
    pair('screen_space_reflection_max_roughness',.58)
    pair('motion_blur_amount',0.)
    pair('color_saturation',u.Vector4(1.,1.,1.,1.027))
    tonev.set_editor_property('settings',pp)
    place_bulb('天窗 · 漫射',(-164.92,-34.1,16.8),(.85,.915,1.),478.,17.4,236.,5600.)
    place_bulb('中庭 · 地面反光',(-164.92,-34.1,6.65),(1.,.848,.686),167.,13.,126.,5200.)
    if not night:return
    place_bulb('湖心 · 红心',(-314.2,27.25,1.1),(1.,.03,.07),38.,4.6)
    place_bulb('湖心 · 白字',(-313.,24.,1.83),(.66,.846,1.),46.,6.)
    for j in range(-3,4):
        x=j*10.8;d=6.15
        p=(-289.18-.81*x+.586*d,-451.1+.586*x+.81*d,5.34)
        place_bulb('主楼 · 柱廊灯 %02d'%(j+4),p,(1.,.637,.264),126.,13.7,34.,19800.)
    lamps=json.loads((R/'SourceAssets'/'Lighting.json').read_text('utf8'))['avenue']
    for i,p in enumerate(lamps):
        place_bulb('林荫 · %03d'%(i+1),p,(1.,.84,.592),99.,11.3,37.,8610.)
    report['matched_avenue_lights']=len(lamps)

def add_camera(key,label,eye,look,hfov=67):
    loc=pos(*eye);diff=pos(*look)-loc
    face=rot(math.degrees(math.atan2(diff.z,math.hypot(diff.x,diff.y))),math.degrees(math.atan2(diff.y,diff.x)))
    cam=spawn(u.CameraActor,loc,face,label+' · '+key,'Explore/Scenic')
    optic=cam.get_component_by_class(u.CameraComponent)
    optic.set_editor_property('field_of_view',hfov)
    optic.set_editor_property('aspect_ratio',16/9)
    return cam
def place_entry(tone,actors):
    Cams={}
    for a in actors:
        if isinstance(a,u.CameraActor):
            k=a.get_actor_label().split(' · ')[-1]
            Cams[k]=a
            component=a.get_component_by_class(u.CameraComponent)
            component.set_editor_property('aspect_ratio',16./9.)
            component.set_editor_property('constrain_aspect_ratio',True)
    add_camera('aerial','全景 · 校园',(-890.,-1310.,1319.),(10.,-15.,0.),66.)
    add_camera('central','中心湖 · 鸟瞰',(-494.,-702.,379.),(-103.,-93.,25.),61.5)
    add_camera('autumn','银杏大道 · 俯望',(-160.,-442.,47.),(-72.,-316.,10.7),58.)
    add_camera('hall_floor','阅览大厅',(-172.,-43.,4.67),(-162.,-23.8,8.92),89.)
    add_camera('commons_view','校园 · 图书馆与西湖',(-338.,-159.,76.),(-165.,-41.,13.),53.)
    start=next(x for x in actors if isinstance(x,u.PlayerStart))
    key={'Day':'avenue','Dusk':'clock_dusk','Night':'waterlight'}[tone]
    src=Cams[key]
    start.set_actor_location_and_rotation(src.get_actor_location(),src.get_actor_rotation(),False,True)
    start.set_actor_label('自由漫游 · '+key)
    editor.set_level_viewport_camera_info(src.get_actor_location(),src.get_actor_rotation())
    return key
def accents(tone,styles):
    from assemble_campus import collision
    data,meshes=surf.additions()
    for row in data['objects']:
        key=row['id'];mesh=meshes[key];role=row['role']
        if not mesh.get_material(0) or not mesh.get_material(0).get_name().startswith('M_Q_'):
            mesh.set_material(0,styles[role])
            if row['collision']:collision(mesh)
            elif not LIB.save_loaded_asset(mesh,False):raise RuntimeError('Additional mesh save failed '+key)
        obj=ACTORS.spawn_actor_from_object(mesh,pos(0,0,0),rot(0,0))
        obj.set_actor_label(row['name'])
        obj.set_folder_path(u.Name('Horizon' if role in ('Distance','District') else 'Campus/PhotoDetails'))
        c=obj.get_component_by_class(u.StaticMeshComponent)
        c.set_material(0,styles[role])
        c.set_collision_profile_name('BlockAll' if row['collision'] else 'NoCollision')
        if role in ('Amber','Distance','District','Letter','SignRed'):c.set_cast_shadow(False)
        if key.startswith(('SM_Read','SM_Learning','SM_Ceiling','SM_Class','SM_Dining')):
            optional(c,'ld_max_draw_distance',13500.)
    for l in data['lights']:
        place_bulb(l['name'],l['point'],l['rgb'],l['power'],l['radius'],51.,6100.)
    for c in data['cameras']:
        add_camera(c['key'],c['title'],c['eye'],c['look'],c['fov'])
    report['accents']={'meshes':len(meshes),'cameras':len(data['cameras']),'lights':len(data['lights'])}
def build(tone,styles):
    dest='/Game/Qing/Maps/'+tone
    if LIB.does_asset_exist(dest) and os.environ.get('QING_REPLACE')!='1':
        note('Existing scene skipped '+tone);return
    note('Loading base to create '+tone)
    if not LEVEL.load_level(MAP):raise RuntimeError('No source level')
    edworld=editor.get_editor_world()
    actors=ACTORS.get_all_level_actors()
    note('Applying materials')
    names={r['file'].split('.')[0]+'_'+r['id']:r for r in manifest['objects']}
    placed={}
    for a in actors:
        if not isinstance(a,u.StaticMeshActor):continue
        c=a.get_component_by_class(u.StaticMeshComponent)
        m=c.get_editor_property('static_mesh')
        if not m:continue
        row=names.get(m.get_name())
        if not row:continue
        key=row['id']
        mat=surf.category(key,row['group'])
        c.set_material(0,styles[mat])
        placed[key]=mat
        if mat in ('Lake','Light','Jet','Dial','Trim','Grass','Tarmac','Heart','Litter') or key.startswith(('SM_Roads_Leaf','SM_Wildfowl')):
            c.set_cast_shadow(False)
        if mat=='Jet':optional(c,'bounds_scale',1.38)
        if not row['collision']:c.set_collision_profile_name('NoCollision')
    assert len(placed)==len(manifest['objects']),len(placed)
    note('Styling '+tone)
    tune_lighting(tone,actors)
    entry=place_entry(tone,actors)
    note('Installing accents')
    accents(tone,styles)
    note('Adding foliage')
    count=forest.plant(edworld,styles['Leaf'],tone=='Night')
    note('Saving '+dest)
    if not u.EditorLoadingAndSavingUtils.save_map(edworld,dest):raise RuntimeError('Map save failed '+dest)
    report[tone]={'mesh_count':len(placed),'instances':count,'entry':entry}
    note('Saved '+dest)
def main():
    info=json.loads((R/'Saved'/'QingImport.json').read_text(encoding='utf8')) if (R/'Saved'/'QingImport.json').exists() else {}
    if info and (info.get('swapped_xy') or info.get('sign')!=[1,-1] or abs(info.get('centimeters_per_imported_meter',100)-100)>.005):
        raise ValueError('Unexpected FBX axes. Check QingImport.json before planting.')
    palette={}
    for tone in os.environ.get('QING_TONES','Day Dusk Night').split():
        if tone not in ('Day','Dusk','Night'):raise ValueError(tone)
        note('Prepare '+tone)
        if (tone=='Night') not in palette:
            palette[tone=='Night']=surf.make_all(tone=='Night')
        build(tone,palette[tone=='Night'])
    note('Complete')
if __name__=='__main__':
    try:main()
    except Exception:
        report['failures'].append(traceback.format_exc());note('Failed');raise

