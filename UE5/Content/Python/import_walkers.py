"""Rebuild the campus pedestrian skeletal meshes and common animation assets."""
import unreal as u
import json, traceback, sys
from pathlib import Path

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0,str(root/'Content'/'Python'))
from qing_style import shader,node
src=root/'SourceAssets'/'Walkers'
data=json.loads((src/'Walkers.json').read_text(encoding='utf8'))
dst='/Game/Qing/Walkers'
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
report={'meshes':{},'clips':{},'errors':[],'warnings':[]}
def save():
    (root/'Saved'/'Walkers.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
def optional(o,k,v):
    try:o.set_editor_property(k,v)
    except Exception as exc:report['warnings'].append(str(exc))
def load_asset(name,skel=None,mesh=True):
    path=dst+'/'+name
    if assets.does_asset_exist(path):return assets.load_asset(path)
    task=u.AssetImportTask();config=u.FbxImportUI()
    typ=u.FBXImportType.FBXIT_SKELETAL_MESH if mesh else u.FBXImportType.FBXIT_ANIMATION
    for k,v in [('automated_import_should_detect_type',False),('import_as_skeletal',True),('original_import_type',typ),
                ('mesh_type_to_import',typ),('import_mesh',mesh),('import_animations',not mesh),('create_physics_asset',False),
                ('import_materials',False),('import_textures',False)]:
        config.set_editor_property(k,v)
    if skel:config.set_editor_property('skeleton',skel)
    if not mesh:optional(config,'override_animation_name',name)
    flags=config.get_editor_property('skeletal_mesh_import_data')
    for k,v in [('convert_scene',True),('convert_scene_unit',True),('force_front_x_axis',False),
                ('vertex_color_import_option',u.VertexColorImportOption.REPLACE),
                ('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
                ('import_morph_targets',False),('preserve_smoothing_groups',True),('use_t0_as_ref_pose',False)]:
        optional(flags,k,v)
    aflags=config.get_editor_property('anim_sequence_import_data')
    for k,v in [('convert_scene',True),('convert_scene_unit',True),('force_front_x_axis',False),
                ('import_bone_tracks',True),('use_default_sample_rate',False),('custom_sample_rate',data['fps']),
                ('animation_length',u.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)]:
        optional(aflags,k,v)
    for k,v in [('filename',str(src/(name+'.fbx'))),('destination_path',dst),('destination_name',name),('automated',True),
                ('save',True),('replace_existing',False),('options',config),('factory',u.FbxFactory())]:
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    results=list(task.get_editor_property('imported_object_paths'))
    u.log('[QingWalker] '+str(results))
    save()
    if not assets.does_asset_exist(path):
        possible=[v for v in results if isinstance(assets.load_asset(v),u.SkeletalMesh if mesh else u.AnimSequence)]
        if len(possible)!=1 or not assets.rename_asset(possible[0],path):raise RuntimeError(name+' could not import '+str(possible))
    return assets.load_asset(path)

def textile():
    g=u.MaterialEditingLibrary;mp=u.MaterialProperty;name='M_Walker'
    if assets.does_asset_exist(dst+'/'+name):
        m=assets.load_asset(dst+'/'+name)
        g.delete_all_material_expressions(m)
    else:m=tools.create_asset(name,dst,u.Material,u.MaterialFactoryNew())
    m.set_editor_property('two_sided',True)
    color=node(m,'VertexColor',-890,-90)
    n=node(m,'PixelNormalWS',-890,75)
    eye=node(m,'CameraVectorWS',-890,220)
    fill=shader(m,'Soft hemispherical light',"""
float3 n=normalize(QN);
float f=saturate(.44+.56*n.z);
float rim=pow(1.-saturate(abs(dot(n,normalize(QE)))),3.2);
return pow(max(QC.rgb,0.00001),.92)*lerp(float3(.026,.021,.016),float3(.055,.068,.087),f)+rim*float3(.011,.014,.017);
""",{'QC':color,'QN':n,'QE':eye},-550,41)
    assert g.connect_material_property(color,'',mp.MP_BASE_COLOR)
    assert g.connect_material_property(fill,'',mp.MP_EMISSIVE_COLOR)
    for j,(k,v) in enumerate([(mp.MP_SPECULAR,.23),(mp.MP_ROUGHNESS,.81)]):
        c=node(m,'Constant',-340,270+120*j)
        c.set_editor_property('r',v)
        assert g.connect_material_property(c,'',k)
    g.set_material_usage(m,u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    g.recompile_material(m)
    assert assets.save_loaded_asset(m,False)
    return m

def build():
    if not assets.does_directory_exist(dst):assets.make_directory(dst)
    sk=None;material=textile()
    seated=json.loads((src/'Seated.json').read_text(encoding='utf8'))
    for person in data['people']+[dict(fbx=x+'.fbx')for x in seated['meshes']]:
        name=Path(person['fbx']).stem
        obj=load_asset(name,sk)
        if not sk:sk=obj.get_editor_property('skeleton')
        assert sk and obj.get_editor_property('skeleton')==sk
        slots=list(obj.get_editor_property('materials'))
        assert len(slots)==1
        slots[0].set_editor_property('material_interface',material)
        obj.modify();obj.set_editor_property('materials',slots)
        assert assets.save_loaded_asset(obj,False)
        report['meshes'][name]=[str(slots[0].get_editor_property('material_slot_name')),sk.get_name()]
        save()
    for clip in data['clips']+seated['clips']:
        seq=load_asset(clip['name'],sk,False)
        assert seq.get_editor_property('skeleton')==sk
        report['clips'][seq.get_name()]=seq.get_play_length()
        assert abs(seq.get_play_length()-clip['duration'])<.035
        save()
    assets.save_directory(dst,only_if_is_dirty=True,recursive=True)
    assert len(report['meshes'])==24 and len(report['clips'])==4
    report['ok']=True;save()
    u.log('[QingWalker] '+str(report))
if __name__=='__main__':
    try:build()
    except Exception:
        report['errors'].append(traceback.format_exc());save();raise
