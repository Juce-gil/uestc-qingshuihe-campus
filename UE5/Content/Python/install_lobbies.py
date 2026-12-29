"""导入五大门厅精装资产、更新材质与树冠远距剔除，并在 Day/Dusk/Night 关卡中布置室内暖光。"""
import json, os, sys, traceback
from pathlib import Path
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0, str(root / 'Content' / 'Python'))

from assemble_campus import ACTORS, LEVEL, LIB, ASSETS, SRC, import_group, collision, option
from build_looks import pos, rot, rgb, optional
import qing_style as surf


def import_lobbies_fresh(source):
    """强制覆盖导入最新的 Lobbies.fbx，确保精修后的网格与顶点色实时落盘。"""
    dest = '/Game/Qing/Geometry/Lobbies'
    if not LIB.does_directory_exist(dest):
        LIB.make_directory(dest)
    options = u.FbxImportUI()
    options.set_editor_property('import_as_skeletal', False)
    options.set_editor_property('mesh_type_to_import', u.FBXImportType.FBXIT_STATIC_MESH)
    options.set_editor_property('automated_import_should_detect_type', False)
    options.set_editor_property('import_mesh', True)
    options.set_editor_property('import_materials', False)
    options.set_editor_property('import_textures', False)
    options.set_editor_property('import_animations', False)
    d = options.get_editor_property('static_mesh_import_data')
    for key, val in [
        ('combine_meshes', False), ('transform_vertex_to_absolute', True),
        ('convert_scene', True), ('convert_scene_unit', True),
        ('force_front_x_axis', False), ('generate_lightmap_u_vs', False),
        ('auto_generate_collision', False), ('import_uniform_scale', 1.0),
        ('build_nanite', False), ('remove_degenerates', True),
    ]:
        option(d, key, val)
    d.set_editor_property('vertex_color_import_option', u.VertexColorImportOption.REPLACE)
    option(d, 'normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
    task = u.AssetImportTask()
    for key, val in [
        ('filename', str(SRC / 'Lobbies.fbx')), ('destination_path', dest),
        ('automated', True), ('save', True), ('replace_existing', True),
        ('options', options), ('factory', u.FbxFactory()),
    ]:
        task.set_editor_property(key, val)
    ASSETS.import_asset_tasks([task])
    ids = {r['id'] for r in source['objects']}
    found = {}
    for path in LIB.list_assets(dest, recursive=True, include_folder=False):
        asset = LIB.load_asset(path)
        if not isinstance(asset, u.StaticMesh):
            continue
        short = asset.get_name()
        cands = [name for name in ids if short == name or short.endswith('_' + name)]
        if len(cands) == 1:
            found[cands[0]] = asset
    return found

out = root / 'Saved' / 'Lobbies.json'
report = {'step': 'start', 'levels': {}, 'materials': [], 'errors': []}


def save_report(step):
    report['step'] = step
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    u.log('[QingLobbies] ' + step)


def rebuild_materials():
    """重建本轮优化的着色器材质（白昼与夜间两套）。"""
    roles = ('Cladding', 'Stone', 'Atrium', 'Canopy', 'Distance')
    for night in (False, True):
        for role in roles:
            m = surf.material(role, night)
            report['materials'].append(m.get_name())
    save_report('Materials updated')


def place_lobby_light(existing, item, night):
    """在门厅内放置柔和暖色点光源（关闭实时投影、带近距剔除，零室外开销）。"""
    label = item['name']
    p = pos(*item['point'])
    actor = existing.get(label)
    if actor is None:
        actor = ACTORS.spawn_actor_from_class(u.PointLight, p, rot(0, 0))
        actor.set_actor_label(label)
    actor.modify()
    actor.set_folder_path(u.Name('Sky/Lobbies'))
    actor.set_actor_location(p, False, True)
    comp = actor.get_component_by_class(u.PointLightComponent)
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    comp.set_cast_shadows(False)
    comp.set_light_color(rgb(*item['rgb']), False)
    comp.set_attenuation_radius(float(item['radius']) * 100.0)
    # 夜间略微提升门厅暖光存在感，白昼与黄昏保持温和自然
    scale = 1.25 if night else 1.0
    comp.set_intensity(float(item['power']) * scale)
    comp.set_source_radius(62.0)
    optional(comp, 'max_draw_distance', 5600.0)
    optional(comp, 'max_distance_fade_range', 1200.0)


def update_woodland_cull(actors):
    """同步更新关卡中已有 Woodland 枝叶树冠与边缘草丛的剔除视距，消除湖对岸过早退化。"""
    updated = 0
    for a in actors:
        for h in a.get_components_by_class(u.InstancedStaticMeshComponent):
            m = h.get_editor_property('static_mesh')
            if not m or not m.get_name().startswith('Woodland_'):
                continue
            is_canopy = 'GroveFringe' in m.get_name()
            start_d = 20000 if is_canopy else 2200
            end_d = 26000 if is_canopy else 4200
            h.modify()
            h.set_cull_distances(start_d, end_d)
            updated += 1
    # 同步更新资产文件夹里的 FoliageType 定义，保持与关卡实例一致
    for path in LIB.list_assets('/Game/Qing/Foliage', recursive=True):
        if 'FT_SM_GroveFringe' in path or 'FT_SM_VergeGrass' in path:
            ft = LIB.load_asset(path)
            if not ft:
                continue
            is_canopy = 'GroveFringe' in path
            interval = u.Int32Interval()
            interval.set_editor_property('min', 20000 if is_canopy else 2200)
            interval.set_editor_property('max', 26000 if is_canopy else 4200)
            ft.set_editor_property('cull_distance', interval)
            LIB.save_loaded_asset(ft, False)
    return updated


def setup_level(tone, source, meshes):
    if not LEVEL.load_level('/Game/Qing/Maps/' + tone):
        raise RuntimeError('Failed to load map ' + tone)
    night = (tone == 'Night')
    actors = ACTORS.get_all_level_actors()
    existing = {a.get_actor_label(): a for a in actors}

    placed = 0
    for row in source['objects']:
        key = row['id']
        mesh = meshes[key]
        mat_path = '/Game/Qing/Surfaces/M_Q_' + row['role'] + ('_Night' if night else '')
        mat = LIB.load_asset(mat_path)
        if not mat:
            raise RuntimeError('Missing material ' + mat_path)
        if tone == 'Day':
            mesh.set_material(0, mat)
            if row['collision']:
                collision(mesh)
            else:
                LIB.save_loaded_asset(mesh, False)
        label = row['name']
        actor = existing.get(label)
        if actor is None:
            actor = ACTORS.spawn_actor_from_object(mesh, pos(0, 0, 0), rot(0, 0))
            if not actor:
                raise RuntimeError('Failed to spawn ' + label)
            actor.set_actor_label(label)
        actor.modify()
        actor.set_folder_path(u.Name('Campus/Lobbies'))
        actor.set_actor_location_and_rotation(pos(0, 0, 0), rot(0, 0), False, True)
        comp = actor.get_component_by_class(u.StaticMeshComponent)
        comp.set_static_mesh(mesh)
        comp.set_material(0, mat)
        comp.set_collision_profile_name('BlockAll' if row['collision'] else 'NoCollision')
        if row['role'] in ('Amber', 'Letter'):
            comp.set_cast_shadow(False)
        placed += 1

    for item in source.get('lights', []):
        place_lobby_light(existing, item, night)

    cull_updated = update_woodland_cull(actors)

    if not LEVEL.save_current_level():
        raise RuntimeError('Failed to save level ' + tone)
    report['levels'][tone] = {
        'lobby_actors': placed,
        'lobby_lights': len(source.get('lights', [])),
        'woodland_components_updated': cull_updated,
    }
    save_report('Saved ' + tone)


if __name__ == '__main__':
    try:
        rebuild_materials()
        source = json.loads((root / 'SourceAssets' / 'Lobbies.json').read_text(encoding='utf8'))
        meshes = import_lobbies_fresh(source)
        report['meshes'] = {k: v.get_num_triangles(0) for k, v in meshes.items()}
        assert len(meshes) == len(source['objects'])
        for tone in os.environ.get('QING_TONES', 'Day Dusk Night').split():
            setup_level(tone, source, meshes)
        save_report('Complete')
    except Exception:
        report['errors'].append(traceback.format_exc())
        save_report('Failed')
        raise
