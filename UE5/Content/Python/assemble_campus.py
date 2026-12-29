"""Build the campus in the editor. Run using OpenCampus.ps1 or Execute Python Script.
Only a fresh destination is built. Existing maps and user work are never replaced.
"""
from pathlib import Path
import json, math, traceback, statistics, os
import unreal as ue

PROJECT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
SRC = PROJECT / 'SourceAssets'
MAP = '/Game/Qing/Maps/Campus'
LIB = ue.EditorAssetLibrary
ASSETS = ue.AssetToolsHelpers.get_asset_tools()
LEVEL = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LOG = PROJECT / 'Saved' / 'QingImport.json'
LOG.parent.mkdir(exist_ok=True, parents=True)
REPORT = {'phase': 'starting', 'errors': [], 'warnings': [], 'batches': {}}

def log(phase):
    REPORT['phase'] = phase
    LOG.write_text(json.dumps(REPORT, indent=2, ensure_ascii=False), encoding='utf8')
    ue.log('[QingCampus] ' + phase)

def option(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as exc:
        REPORT['warnings'].append(name + ': ' + str(exc)[:180])
        return False

def material(name, rough, metal=0.0, emissive=0.0):
    path = '/Game/Qing/Materials'
    if LIB.does_asset_exist(path + '/' + name):
        return LIB.load_asset(path + '/' + name)
    m = ASSETS.create_asset(name, path, ue.Material, ue.MaterialFactoryNew())
    if not m:
        raise RuntimeError('Cannot create material '+name)
    m.set_editor_property('two_sided',True)
    g = ue.MaterialEditingLibrary
    mp = ue.MaterialProperty
    vc = g.create_material_expression(m, ue.MaterialExpressionVertexColor, -620, -120)
    g.connect_material_property(vc,'',mp.MP_BASE_COLOR)
    for j,(val,key) in enumerate([(rough,mp.MP_ROUGHNESS),(metal,mp.MP_METALLIC)]):
        c = g.create_material_expression(m, ue.MaterialExpressionConstant,-260,90+j*120)
        c.set_editor_property('r',val)
        g.connect_material_property(c,'',key)
    if emissive:
        node = g.create_material_expression(m,ue.MaterialExpressionMultiply,-260,-260)
        node.set_editor_property('const_b',emissive)
        g.connect_material_expressions(vc,'',node,'A')
        g.connect_material_property(node,'',mp.MP_EMISSIVE_COLOR)
    g.recompile_material(m)
    LIB.save_loaded_asset(m,False)
    return m

def import_group(filename, rows):
    destination = '/Game/Qing/Geometry/'+Path(filename).stem
    def lookup():
        known = {}
        if not LIB.does_directory_exist(destination):
            return known
        ids = {r['id'] for r in rows}
        for path in LIB.list_assets(destination,recursive=True,include_folder=False):
            asset = LIB.load_asset(path)
            if not isinstance(asset,ue.StaticMesh):
                continue
            short = asset.get_name()
            candidates = [name for name in ids if short==name or short.endswith('_'+name)]
            if len(candidates)==1:
                known[candidates[0]] = asset
            elif len(rows)==1:
                known[rows[0]['id']]=asset
        return known
    found = lookup()
    if len(found)==len(rows):
        return found
    if found:
        raise RuntimeError('Incomplete target already exists in '+destination+'. Use a fresh copy for reimport.')
    options = ue.FbxImportUI()
    options.set_editor_property('import_as_skeletal',False)
    options.set_editor_property('mesh_type_to_import',ue.FBXImportType.FBXIT_STATIC_MESH)
    options.set_editor_property('automated_import_should_detect_type',False)
    options.set_editor_property('import_mesh',True)
    options.set_editor_property('import_materials',False)
    options.set_editor_property('import_textures',False)
    options.set_editor_property('import_animations',False)
    d = options.get_editor_property('static_mesh_import_data')
    for key,val in [('combine_meshes',False),('transform_vertex_to_absolute',True),
                    ('convert_scene',True),('convert_scene_unit',True),
                    ('force_front_x_axis',False),('generate_lightmap_u_vs',False),
                    ('auto_generate_collision',False),('import_uniform_scale',1.0),
                    ('build_nanite',False),('remove_degenerates',True)]:
        option(d,key,val)
    d.set_editor_property('vertex_color_import_option',ue.VertexColorImportOption.REPLACE)
    # New FBX files carry a face-aligned UV channel and explicit shading tangents.
    method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    if (SRC/'Sprays.json').is_file():
        method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
    option(d,'normal_import_method',method)
    task = ue.AssetImportTask()
    for key,val in [('filename',str(SRC/filename)),('destination_path',destination),
                     ('automated',True),('save',True),('replace_existing',False),
                     ('options',options),('factory',ue.FbxFactory())]:
        task.set_editor_property(key,val)
    ASSETS.import_asset_tasks([task])
    found = lookup()
    missing = [r['id'] for r in rows if r['id'] not in found]
    if missing:
        raise RuntimeError('Missing static meshes for '+filename+': '+str(missing[:12])+'. Check FBX importer flags.')
    return found

def vec3(v):
    return (v.x,v.y,v.z)

def reconcile(rows, meshes):
    # Measure how this editor version converted FBX axes and units using many
    # asymmetric objects. Never blindly place off-scale/mirrored start points.
    coords=[]
    for r in rows:
        if r['group']!='Buildings':
            continue
        box=meshes[r['id']].get_bounding_box()
        lo,hi=vec3(box.min),vec3(box.max)
        center=[(a+b)/2 for a,b in zip(lo,hi)]
        if math.hypot(*r['center'][:2])>100:
            coords.append((r['center'],center))
    ratio=statistics.median(math.hypot(*p[:2])/math.hypot(*q[:2]) for q,p in coords)
    if not .001<ratio<1.0e6:
        raise RuntimeError('Unexpected FBX pivot scaling')
    errors=[]
    for swap in (False,True):
        for sx in (-1,1):
            for sy in (-1,1):
                residuals=[math.hypot(sx*q[int(swap)]-p[0]/ratio,sy*q[1-int(swap)]-p[1]/ratio) for q,p in coords]
                errors.append((statistics.median(residuals),swap,sx,sy))
    err,swap,sx,sy=min(errors)
    if err>.5:
        raise RuntimeError('FBX reference points fail alignment. Median error '+str(err)+' metres')
    REPORT.update({'centimeters_per_imported_meter':ratio,'anchor_error_m':err,'swapped_xy':swap,'sign':[sx,sy]})
    def convert(p):
        return ue.Vector(sx*p[int(swap)]*100,sy*p[1-int(swap)]*100,p[2]*100)
    return convert,100.0/ratio

def spawn(klass,xyz,angle,label,folder='Campus'):
    a=ACTORS.spawn_actor_from_class(klass,xyz,angle)
    if not a:
        raise RuntimeError('Spawn failed: '+label)
    a.set_actor_label(label)
    a.set_folder_path(ue.Name(folder))
    return a

def collision(mesh):
    setup=mesh.get_editor_property('body_setup')
    if not setup:
        raise RuntimeError('No BodySetup on '+mesh.get_name())
    setup.set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    option(setup,'double_sided_geometry',True)
    mesh.modify()
    LIB.save_loaded_asset(mesh,False)

def assemble():
    if LIB.does_asset_exist(MAP):
        log('Existing campus preserved')
        return
    manifest=json.loads((SRC/'manifest.json').read_text(encoding='utf8'))
    rows=manifest['objects']
    for f in set(r['file'] for r in rows):
        if not (SRC/f).is_file():raise FileNotFoundError(f)
    if not LIB.does_directory_exist('/Game/Qing/Maps'):
        LIB.make_directory('/Game/Qing/Maps')
    if not LIB.does_directory_exist('/Game/Qing/Materials'):
        LIB.make_directory('/Game/Qing/Materials')
    mats={'solid':material('M_QingCampus',.74,0.0,.032),'water':material('M_Water',.22,.23,.024),
          'tree':material('M_Canopy',.88,0.0,.052),'room':material('M_Interior',.63,.025,.19),
          'lights':material('M_Glow',.24,.08,4.2),'fountain':material('M_Fountain',.11,.26,.63),
          'trim':material('M_Facade_Light',.43,.09,.72)}
    meshes={}
    for filename in sorted(set(r['file'] for r in rows)):
        log('Importing '+filename)
        ue.SystemLibrary.collect_garbage()
        selection=[r for r in rows if r['file']==filename]
        meshes.update(import_group(filename,selection))
        REPORT['batches'][filename]=len(selection)
    convert,scale=reconcile(rows,meshes)
    log('Binding vertex colors and collision')
    for row in rows:
        key=row['id'];m=meshes[key]
        matkey='tree' if key.startswith('SM_Trees') else 'water' if key.startswith('SM_Water') else 'room' if row['group'].startswith('Interiors') else 'solid'
        if key.startswith(('SM_LightLetters','SM_LightHeart','SM_JetLamps','SM_AvenueLeds')):
            matkey='lights'
        elif key.startswith('SM_Jet'):
            matkey='fountain'
        elif key in ('SM_Dial','SM_Cornice'):
            matkey='trim'
        m.set_material(0,mats[matkey])
        if row['collision']:
            collision(m)
        else:
            LIB.save_loaded_asset(m,False)
    # Build in a temporary untitled level. The final path is saved only when complete.
    if not LEVEL.new_level('/Game/Qing/Maps/Assembly_'+str(os.getpid())):
        raise RuntimeError('Could not open a clean level.')
    log('Placing '+str(len(rows))+' static meshes')
    for row in rows:
        m=meshes[row['id']]
        a=ACTORS.spawn_actor_from_object(m,ue.Vector(0,0,0),ue.Rotator())
        a.set_actor_label(row['name'])
        a.set_folder_path(ue.Name('Campus/'+row['group']))
        a.set_actor_scale3d(ue.Vector(scale,scale,scale))
        component=a.get_component_by_class(ue.StaticMeshComponent)
        component.set_collision_profile_name(ue.Name('BlockAll' if row['collision'] else 'NoCollision'))
    sun=spawn(ue.DirectionalLight,ue.Vector(0,0,9900),ue.Rotator(roll=0,pitch=-44,yaw=-39),'傍晚阳光','Sky')
    sc=sun.get_component_by_class(ue.DirectionalLightComponent);sc.set_mobility(ue.ComponentMobility.MOVABLE)
    sc.set_intensity(4.6);option(sc,'atmosphere_sun_light',True)
    spawn(ue.SkyAtmosphere,ue.Vector(),ue.Rotator(),'天空大气','Sky')
    sky=spawn(ue.SkyLight,ue.Vector(0,0,2000),ue.Rotator(),'天光','Sky')
    kc=sky.get_component_by_class(ue.SkyLightComponent);kc.set_mobility(ue.ComponentMobility.MOVABLE)
    kc.set_intensity(1.2);option(kc,'real_time_capture',True)
    for i,p in enumerate(manifest['players']):
        loc=convert(p['start']);f=convert(p['look']+[0])
        facing=ue.Rotator(roll=0,pitch=-2,yaw=math.degrees(math.atan2(f.y,f.x)))
        if i==0:spawn(ue.PlayerStart,loc,facing,'图书馆 · 出生点','Explore')
        cam=spawn(ue.CameraActor,loc+ue.Vector(0,0,63),facing,p['name']+' · 入口','Explore')
        cam.set_actor_scale3d(ue.Vector(1,1,1))
    # Convert both eye and target with the same calibration used by the meshes.
    photos=manifest.get('photoViews',{})
    for key,view in photos.items():
        eye=convert(view['eye'])
        target=convert(view['aim'])
        ray=target-eye
        facing=ue.Rotator(roll=0,pitch=math.degrees(math.atan2(ray.z,math.hypot(ray.x,ray.y))),
                          yaw=math.degrees(math.atan2(ray.y,ray.x)))
        cam=spawn(ue.CameraActor,eye,facing,view['label']+' · '+key,'Explore/PhotoViews')
        optic=cam.get_component_by_class(ue.CameraComponent)
        if optic:
            hfov=math.degrees(2*math.atan(18.0/view['lens']))
            option(optic,'field_of_view',hfov)
            option(optic,'aspect_ratio',1.5625)
            option(optic,'constrain_aspect_ratio',True)
    REPORT['photo_cameras']=len(photos)
    sub=ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    sub.set_level_viewport_camera_info(ue.Vector(-85000,-132000,129000),ue.Rotator(roll=0,pitch=-40,yaw=58))
    world=sub.get_editor_world()
    if not ue.EditorLoadingAndSavingUtils.save_map(world,MAP):
        raise RuntimeError('Could not save '+MAP)
    LIB.save_directory('/Game/Qing',only_if_is_dirty=True,recursive=True)
    REPORT['objects']=len(rows)
    log('Saved '+MAP)
    ue.log('Map attribution: '+manifest['source'])

if __name__=='__main__':
    try:
        assemble()
    except Exception as exc:
        REPORT['errors'].append(traceback.format_exc())
        log('Failed: '+str(exc))
        ue.log_error(traceback.format_exc())
        raise

