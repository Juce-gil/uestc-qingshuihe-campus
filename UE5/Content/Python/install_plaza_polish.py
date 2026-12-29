"""导入时间广场与主楼前庭精修资产（PlazaPolish.fbx），并在 Day/Dusk/Night 关卡中布置模型与夜间日晷洗墙光。"""
import json, os, sys, traceback
from pathlib import Path
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
sys.path.insert(0, str(root / 'Content' / 'Python'))

from assemble_campus import ACTORS, LEVEL, LIB, ASSETS, SRC, collision, option
from build_looks import pos, rot, rgb, optional

out = root / 'Saved' / 'PlazaPolish.json'
report = {'step': 'start', 'levels': {}, 'errors': []}


def save_report(step):
    report['step'] = step
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    u.log('[QingPlaza] ' + step)


def import_fresh(source):
    dest = '/Game/Qing/Geometry/PlazaPolish'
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
        ('filename', str(SRC / 'PlazaPolish.fbx')), ('destination_path', dest),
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


def place_night_light(existing, item):
    label = item['name']
    p = pos(*item['point'])
    actor = existing.get(label)
    if actor is None:
        actor = ACTORS.spawn_actor_from_class(u.PointLight, p, rot(0, 0))
        actor.set_actor_label(label)
    actor.modify()
    actor.set_folder_path(u.Name('Sky/Plaza'))
    actor.set_actor_location(p, False, True)
    comp = actor.get_component_by_class(u.PointLightComponent)
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    comp.set_cast_shadows(False)
    comp.set_light_color(rgb(*item['rgb']), False)
    comp.set_attenuation_radius(float(item['radius']) * 100.0)
    comp.set_intensity(float(item['power']))
    comp.set_source_radius(float(item.get('source_radius_cm', 22.0)))
    optional(comp, 'max_draw_distance', float(item.get('max_draw_distance_cm', 11000.0)))
    optional(comp, 'max_distance_fade_range', 1800.0)


def setup_level(tone, source, meshes):
    if not LEVEL.load_level('/Game/Qing/Maps/' + tone):
        raise RuntimeError('Failed to load ' + tone)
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
        actor.set_folder_path(u.Name('Campus/PlazaPolish'))
        actor.set_actor_location_and_rotation(pos(0, 0, 0), rot(0, 0), False, True)
        comp = actor.get_component_by_class(u.StaticMeshComponent)
        comp.set_static_mesh(mesh)
        comp.set_material(0, mat)
        comp.set_collision_profile_name('BlockAll' if row['collision'] else 'NoCollision')
        if row['role'] in ('Amber', 'Meadow'):
            comp.set_cast_shadow(row['role'] == 'Meadow')
        placed += 1

    night_lights = 0
    for item in source.get('lights', []):
        if item.get('night_only') and not night:
            if item['name'] in existing:
                ACTORS.destroy_actor(existing[item['name']])
            continue
        place_night_light(existing, item)
        night_lights += 1

    if not LEVEL.save_current_level():
        raise RuntimeError('Failed to save ' + tone)
    report['levels'][tone] = {'actors': placed, 'lights': night_lights}
    save_report('Saved ' + tone)


if __name__ == '__main__':
    try:
        source = json.loads((root / 'SourceAssets' / 'PlazaPolish.json').read_text(encoding='utf8'))
        meshes = import_fresh(source)
        report['meshes'] = {k: v.get_num_triangles(0) for k, v in meshes.items()}
        assert len(meshes) == len(source['objects'])
        for tone in os.environ.get('QING_TONES', 'Day Dusk Night').split():
            setup_level(tone, source, meshes)
        save_report('Complete')
    except Exception:
        report['errors'].append(traceback.format_exc())
        save_report('Failed')
        raise
