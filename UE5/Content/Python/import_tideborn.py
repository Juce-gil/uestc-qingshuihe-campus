"""Optional original flight character. Standalone editor assets, no change to free camera pawn."""
import unreal as u
import json, traceback,re, sys, os
from pathlib import Path
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(root/'Content'/'Python'))
from qing_style import shader,node
src=root/'Characters'
data=json.loads((src/'Rig.json').read_text(encoding='utf8'))
dir='/Game/Qing/Tideborn'
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
report={'source':data['character'],'clips':{},'errors':[],'warnings':[]}
path=root/'Saved'/'Tideborn.json'
def save():
    path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
def optional(o,k,v):
    try:o.set_editor_property(k,v)
    except Exception as exc:report['warnings'].append(str(exc))
def asset_names():
    return [assets.load_asset(path) for path in assets.list_assets(dir,recursive=True,include_folder=False)]
def run_import(f,anim,skel=None):
    dest=f.partition('.')[0]
    task=u.AssetImportTask();config=u.FbxImportUI()
    typ=u.FBXImportType.FBXIT_ANIMATION if skel else u.FBXImportType.FBXIT_SKELETAL_MESH
    for k,v in [('automated_import_should_detect_type',False),('import_as_skeletal',True),('original_import_type',typ),
                ('mesh_type_to_import',typ),('import_mesh',skel is None),('import_animations',True),('create_physics_asset',False),
                ('import_materials',False),('import_textures',False),('override_animation_name',anim)]:
        if k in ('original_import_type','override_animation_name'):optional(config,k,v)
        else:config.set_editor_property(k,v)
    if skel:config.set_editor_property('skeleton',skel)
    flags=config.get_editor_property('skeletal_mesh_import_data')
    for k,v in [('convert_scene',True),('convert_scene_unit',True),('force_front_x_axis',False),
                ('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                ('import_morph_targets',False),('preserve_smoothing_groups',True),('use_t0_as_ref_pose',False)]:
        optional(flags,k,v)
    aflags=config.get_editor_property('anim_sequence_import_data')
    for k,v in [('convert_scene',True),('convert_scene_unit',True),('force_front_x_axis',False),
                ('import_bone_tracks',True),('use_default_sample_rate',False),('custom_sample_rate',data['fps']),
                ('animation_length',u.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)]:
        optional(aflags,k,v)
    for k,v in [('filename',str(src/f)),('destination_path',dir),('destination_name',dest),('automated',True),
                ('save',True),('replace_existing',False),('options',config),('factory',u.FbxFactory())]:
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    u.log('[QingCharacter] '+str(task.get_editor_property('imported_object_paths')))
    save()
def norm(x):return re.sub(r'[^a-z0-9]+','',str(x).lower())
def mat(row):
    dst=dir+'/Surfaces';g=u.MaterialEditingLibrary;mp=u.MaterialProperty
    if not assets.does_directory_exist(dst):assets.make_directory(dst)
    name='M_Tide_'+row['name'].replace(' ','')
    if assets.does_asset_exist(dst+'/'+name):
        m=assets.load_asset(dst+'/'+name)
        if os.environ.get('QING_REPLACE')!='1':return m
        g.delete_all_material_expressions(m)
    else:m=tools.create_asset(name,dst,u.Material,u.MaterialFactoryNew())
    m.set_editor_property('two_sided',True)
    color=g.create_material_expression(m,u.MaterialExpressionConstant3Vector,-600,-70)
    color.set_editor_property('constant',u.LinearColor(*row['linear']))
    g.connect_material_property(color,'',mp.MP_BASE_COLOR)
    for j,(k,key) in enumerate([('metal',mp.MP_METALLIC),('roughness',mp.MP_ROUGHNESS)]):
        n=g.create_material_expression(m,u.MaterialExpressionConstant,-300,90+j*137)
        n.set_editor_property('r',float(row[k]))
        g.connect_material_property(n,'',key)
    if row['name'] in ('Eye Light','Ion Core'):
        n=g.create_material_expression(m,u.MaterialExpressionMultiply,-259,-257)
        n.set_editor_property('const_b',3.12 if row['name']=='Eye Light' else 1.26)
        g.connect_material_expressions(color,'',n,'A')
        g.connect_material_property(n,'',mp.MP_EMISSIVE_COLOR)
    else:
        # Cool sky fill, reflected warm ground and a soft edge highlight keep the silhouette readable at night.
        shade=r"""
float3 c=QSuit.rgb;
float3 n=normalize(QN.xyz);
float3 v=normalize(QV.xyz);
float key=saturate(dot(n,normalize(float3(.22,.44,.96))));
float soft=saturate(dot(n,normalize(float3(-.22,-.67,-.45))));
float fres=pow(1.-saturate(abs(dot(n,v))),3.1);
float glossy=pow(saturate(dot(reflect(-v,n),normalize(float3(.14,.67,.89)))),13.);
float3 sky=lerp(float3(.11,.14,.2),float3(.71,.87,.91),key);
float3 radiance=pow(max(c,.00001),.85)*(sky+float3(.31,.21,.12)*soft);
return radiance+fres*float3(.068,.168,.19)+glossy*float3(.099,.174,.187);
"""
        n=node(m,'PixelNormalWS',-1024,-243)
        view=node(m,'CameraVectorWS',-1024,-414)
        fill=shader(m,'Tailored ambient / edge',shade,{'QSuit':color,'QN':n,'QV':view},-340,-318)
        if not g.connect_material_property(fill,'',mp.MP_EMISSIVE_COLOR):raise RuntimeError('Invalid pilot fill')
    g.set_material_usage(m,u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    g.recompile_material(m);assets.save_loaded_asset(m,False)
    return m
def build():
    if not assets.does_directory_exist(dir):assets.make_directory(dir)
    found=asset_names()
    if not any(isinstance(k,u.SkeletalMesh) for k in found):
        run_import('SK_Tideborn.fbx','AS_Hover')
        found=asset_names()
    mesh=next(k for k in found if isinstance(k,u.SkeletalMesh))
    skel=mesh.get_editor_property('skeleton')
    if not skel:raise RuntimeError('Skeleton not imported')
    report['mesh']=mesh.get_path_name();report['skeleton']=skel.get_path_name()
    report['imported']=[a.get_name() for a in found];save()
    clips=[k for k in found if isinstance(k,u.AnimSequence)]
    if not clips:raise RuntimeError('No animation on skeleton asset')
    if len(clips)==1 and clips[0].get_name()!='AS_Hover':
        if not assets.rename_asset(clips[0].get_path_name(),dir+'/AS_Hover'):raise RuntimeError('Hover clip name')
    for clip,num in data['clips']:
        if clip!='AS_Hover' and not assets.does_asset_exist(dir+'/'+clip):run_import(clip+'.fbx',clip,skel)
    found=asset_names()
    clips=[k for k in found if isinstance(k,u.AnimSequence)]
    for k in clips:
        report['clips'][k.get_name()]=round(k.get_play_length(),4)
    # Make a real Python list. Iterating TArray yields transient copies of the slot structures.
    slots=list(mesh.get_editor_property('materials'))
    rows={norm(row['name']):row for row in data['materials']}
    names=[str(slot.get_editor_property('material_slot_name')) for slot in slots]
    report['slots']=names;save()
    for j,slot in enumerate(slots):
        source=norm(names[j]); row=rows.get(source)
        if not row:
            candidate=[r for k,r in rows.items() if source.endswith(k)]
            if len(candidate)!=1:
                raise RuntimeError('Missing slot alias for '+source)
            row=candidate[0]
        slot.set_editor_property('material_interface',mat(row))
    mesh.modify()
    mesh.set_editor_property('materials',slots)
    refs=[v.get_editor_property('material_interface') for v in mesh.get_editor_property('materials')]
    if len(refs)!=16 or not all(refs):raise RuntimeError('Not all material slots were bound')
    report['surfaces']=[v.get_name() for v in refs]
    if not assets.save_loaded_asset(mesh,False):raise RuntimeError('Pilot mesh not saved')
    assets.save_directory(dir,only_if_is_dirty=True,recursive=True)
    for name,length in data['clips']:
        if abs(report['clips'].get(name,-5)-length/data['fps'])>.052:raise RuntimeError('Unexpected clip length: '+name)
    if len(names)!=len(rows):raise RuntimeError('Unexpected material count')
    report['ok']=True
    save()
    u.log('[QingCharacter] '+str(report['clips']))
if __name__=='__main__':
    try:build()
    except Exception:
        report['errors'].append(traceback.format_exc());save();raise

