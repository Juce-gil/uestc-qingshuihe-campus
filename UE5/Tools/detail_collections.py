"""Append the two small prop libraries to a saved lobby scene. Blender 4.5.
Arguments following -- are the source UE5 directory and a new output file."""
import bpy,sys,json
from pathlib import Path
p,destination=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
assert not destination.exists()
s=bpy.context.scene
assert s.get('lobby_sets')==5 and not s.get('living_detail')
for j,(stem,title,expected) in enumerate((
  ('CampusLife','校园生活 · 寝室与书桌',2),
  ('Shores','主楼 · 草坪灯与装饰铺沿',3))):
    source=p/'SourceAssets'
    manifest=json.loads((source/(stem+'.json')).read_text(encoding='utf-8-sig'))
    rows={row['name']:row for row in manifest['objects']}
    with bpy.data.libraries.load(str(source/'DetailLibrary'/(stem+'.blend')),link=False) as (a,b):
        assert title in a.collections
        b.collections=[title]
    col=b.collections[0]
    s.collection.children.link(col)
    col.color_tag='COLOR_04' if j==0 else 'COLOR_02'
    meshes=[ob for ob in col.all_objects if ob.type=='MESH']
    assert len(meshes)==expected
    for ob in meshes:
        r=rows[ob.name];ob['refinement_id']=r['id']
        assert len(ob.data.polygons)==r['tri'] and ob.data.uv_layers.active and ob.data.color_attributes.active_color
        assert ob.data.materials and ob.data.materials[0].use_nodes and not ob.library
    if stem=='Shores':
        lamps=bpy.data.collections.new('主楼 · 夜间地灯')
        lamps.color_tag='COLOR_03'
        col.children.link(lamps)
        for item in manifest['lights']:
            data=bpy.data.lights.new(item['name'],type='POINT')
            actor=bpy.data.objects.new(item['name'],data)
            lamps.objects.link(actor)
            actor.location=item['point']
            actor['garden_lamp']=True
            data.color=item['rgb'];data.energy=item['power']*5.8
            data.shadow_soft_size=.11;data.use_custom_distance=True;data.cutoff_distance=item['radius']
        lamps.hide_render=True
        lamps.hide_viewport=True
s['living_detail']='校园生活与主楼夜景细部 · 1.2'
s['model_notice']='依据用户照片局部创作，房间陈设与绿植布置均属示意。'
notes=bpy.data.texts.new('清水河 · 打开模型')
notes.write("""清水河校园 · 秋日漫游
从全景相机出发。在大纲中搜索“入口”可切到五处门厅相机。选中相机后用 Ctrl + 小键盘 0 指定活动相机。
帧率为 24，每轮落叶动画 288 帧。场景中的草丛和一部分树冠使用几何节点实例。
可单独编辑“图书馆 · 中庭细部”“校园生活 · 寝室与书桌”“主楼 · 草坪灯与装饰铺沿”三个集合。
“主楼 · 夜间地灯”集合在白天默认关闭。如需夜景，请同时打开可见和参与渲染选项，再按需要调整环境亮度。
实时漫游版本由 UE5 的 Day、Dusk、Night 三张地图提供。Blender 光照、植被与水面材质采用另一套设置，画面会有差异。
地图数据 © OpenStreetMap contributors  ·  ODbL 1.0  ·  https://www.openstreetmap.org/copyright
""")
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True,copy=True,relative_remap=False)
print('SAVED DETAIL',len(s.objects),len(bpy.data.meshes),len(bpy.data.cameras),len(bpy.data.libraries))
