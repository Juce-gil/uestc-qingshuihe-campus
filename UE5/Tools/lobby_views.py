"""Add five matching lobby lenses and local fixtures to an existing editable campus.
Run with Blender 4.5 in background, -- <project_dir> <new_blend_file>.
The source .blend remains untouched. The output should be a new file.
"""
from pathlib import Path
import bpy, json, math, sys
from mathutils import Vector
folder, dest=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
source=folder/'SourceAssets'
def read(stem):
    return json.loads((source/(stem+'.json')).read_text(encoding='utf-8-sig'))
scene=bpy.context.scene
lobbies=read('Lobbies')
assert not dest.exists(),dest
for data in [lobbies,read('ReadingDetails')]:
    for row in data['objects']:
        obj=scene.objects.get(row['name'])
        assert obj and obj.type=='MESH',row['name']
        assert obj.data.uv_layers and obj.data.color_attributes,row['name']
        assert len(obj.data.polygons)==row['tri'],(row['name'],len(obj.data.polygons))
        obj['reference_id']=row['id']
lens_group=bpy.data.collections.new('门厅 · 五处视角与照明')
scene.collection.children.link(lens_group)
lens_group.color_tag='COLOR_03'
for i,v in enumerate(read('manifest')['players']):
    name='入口 %02d · %s'%(i+1,v['name'])
    data=bpy.data.cameras.new(name)
    data.angle=math.radians(90)
    data.lens_unit='FOV'
    data.clip_start=.045
    data.clip_end=5600
    data.passepartout_alpha=.93
    data.display_size=.32
    camera=bpy.data.objects.new(name,data)
    lens_group.objects.link(camera)
    camera.location=Vector(v['start'])+Vector((0,0,.63))
    look=Vector((*v['look'],0)).normalized()
    look.z=-math.tan(math.radians(2.))
    camera.rotation_euler=look.to_track_quat('-Z','Y').to_euler()
    camera['lobby_id']=v['code']
for lamp in lobbies['lights']:
    name=lamp['name']
    light=scene.objects.get(name)
    if light is None:
        data=bpy.data.lights.new(name,type='POINT')
        light=bpy.data.objects.new(name,data)
        lens_group.objects.link(light)
    light.location=lamp['point']
    light.data.color=lamp['rgb']
    light.data.energy=lamp['power']*1.28
    light.data.shadow_soft_size=.54
    light.data.use_custom_distance=True
    light.data.cutoff_distance=lamp['radius']
    light['lobby_fill']=True
scene['lobby_sets']=5
scene['edition']='清水河校园 · 秋日漫游 1.2'
scene['source_credit']='Map data © OpenStreetMap contributors | ODbL 1.0 | www.openstreetmap.org/copyright'
scene['interiors']='入口和楼层为示意场景。白石梯裙与高窗参考照片 11，银杏屏风为装饰设计。'
for ob in scene.objects:
    if ob.select_get():ob.select_set(False)
if scene.camera:
    scene.camera.select_set(True)
    bpy.context.view_layer.objects.active=scene.camera
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,copy=True,relative_remap=False)
print('CAMPUS',len(scene.objects),len(bpy.data.cameras),len(lens_group.objects),flush=True)

