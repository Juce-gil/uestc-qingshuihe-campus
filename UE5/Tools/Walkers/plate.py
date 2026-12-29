"""CPU rendering and vertex-colour authoring for the campus pedestrians."""
import sys,os
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import bpy, math
from mathutils import Vector as V
from figure import *
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system='METRIC'
    s.render.fps=FPS;s.render.fps_base=1.
    s.frame_start=1;s.frame_end=COUNT+1
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=int(os.getenv('SAMPLES',6))
    s.cycles.use_denoising=True;s.cycles.max_bounces=3
    s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new('Open sky')
    s.world.use_nodes=True
    bg=s.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.64,.74,.88,1)
    bg.inputs[1].default_value=.62
    bpy.context.preferences.filepaths.save_version=0
    return s
def material():
    mat=bpy.data.materials.get('M_Walker')
    if mat:return mat
    mat=bpy.data.materials.new('M_Walker')
    mat.use_nodes=True
    node=mat.node_tree.nodes.new('ShaderNodeVertexColor')
    node.layer_name='Color';node.location=(-430,100)
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.72
    mat.node_tree.links.new(node.outputs[0],bs.inputs['Base Color'])
    return mat
def skin(data,P=None,name=None,coll=None):
    if P is None:P=data.P
    if not name:name='SK_Walker%02d'%(data.idx+1)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(P,[],data.F.tolist())
    mesh.validate(verbose=False)
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),'?'))
    m=mesh.color_attributes.new('Color','BYTE_COLOR','CORNER')
    # FBX and UE5 import a single sRGB color attribute per corner.
    indices=np.empty(len(mesh.loops),'i4')
    mesh.loops.foreach_get('vertex_index',indices)
    colors=np.empty((len(indices),4),'f4');colors[:,3]=1
    colors[:,:3]=np.asarray(data.C,dtype='f4')[indices]/255.
    m.data.foreach_set('color_srgb',colors.ravel())
    mesh.color_attributes.active_color=m
    uv=mesh.uv_layers.new(name='Cloth')
    uv_coords=np.empty((len(indices),2),'f4')
    uv_coords[:,0]=np.asarray(P)[indices,1]+.5
    uv_coords[:,1]=np.asarray(P)[indices,2]/1.85
    uv.data.foreach_set('uv',uv_coords.ravel())
    mesh.materials.append(material())
    obj=bpy.data.objects.new(name,mesh)
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj
def studio(s):
    col=bpy.data.collections.new('Studio')
    s.collection.children.link(col)
    def link(o):col.objects.link(o);return o
    camera=bpy.data.cameras.new('Lookbook')
    camera.type='ORTHO';camera.ortho_scale=5.95
    obj=link(bpy.data.objects.new('Lookbook',camera))
    s.camera=obj;camera.clip_end=150
    mesh=bpy.data.meshes.new('Ground')
    mesh.from_pydata([(-80,-80,-.002),(80,-80,-.002),(80,80,-.002),(-80,80,-.002)],[],[(0,1,2,3)])
    mat=bpy.data.materials.new('Parchment')
    mat.diffuse_color=(.57,.575,.56,1)
    mesh.materials.append(mat)
    ground=link(bpy.data.objects.new('Ground',mesh))
    def sun(name,loc,energy,size,color):
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.shape='DISK';lamp.energy=energy;lamp.size=size;lamp.color=color
        obj=link(bpy.data.objects.new(name,lamp));obj.location=loc
        obj.rotation_euler=(V((0,0,.89))-obj.location).to_track_quat('-Z','Y').to_euler()
    sun('Key',(4,-4,6),510,4.5,(1,.91,.81))
    sun('Fill',(5,5,2.7),285,5.,(.89,.93,1.))
    sun('Rim',(-2,1,4.2),520,3.1,(1.,.86,.75))
def view(s,width=1512,height=616,target=(0,0,.91),dir=(9.,0,1.5),span=5.95):
    s.render.resolution_x=width;s.render.resolution_y=height
    s.camera.location=V(target)+V(dir)
    s.camera.rotation_euler=(V(target)-s.camera.location).to_track_quat('-Z','Y').to_euler()
    s.camera.data.ortho_scale=span
    bpy.context.view_layer.update()
def still(s,name):
    s.render.filepath=str(base/(name+'.png'))
    bpy.ops.render.render(write_still=True)
def lineup(key):
    s=fresh();studio(s)
    d=os.getenv('INDEX','01234567')
    n=len(d)
    for j,c in enumerate(d):
        m=Person(int(c))
        scale=m.height/max(m.P[:,2])
        o=skin(m)
        o.scale=(scale,)*3
        o.location=(0,(j-(n-1)/2)*.743,0)
        o.rotation_euler.z=[-.33,-.11,.09,.325,-.31,-.1,.12,.24][j]
    if key=='faces':
        view(s,1536,648,target=(0,0,1.572),dir=(9.,0,1.2),span=.743*n)
    elif key=='heads':
        for j,c in enumerate(d):
            o=bpy.data.objects['SK_Walker%02d'%(int(c)+1)]
            o.location.y=(j-(n-1)/2)*.368
            o.location.z=1.76-max(Person(int(c)).P[:,2])*o.scale.z
        view(s,1430,650,target=(0,0,1.553),dir=(9.,0,.3),span=.368*n)
    else:
        view(s,1680 if n>4 else 1050,int((1680 if n>4 else 1050)*2.15/(.74*n+.1)),target=(0,0,1.0),dir=(9. if key!='rear' else -9.,0,1.35),span=.74*n+.1)
    still(s,key)
if __name__=='__main__':lineup(os.getenv('PLATE','lineup'))
