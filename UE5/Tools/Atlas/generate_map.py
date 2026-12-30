"""Map artwork from the modeled road tops, lake triangles and building polygons.
Coordinates in Blender metres. Never infer a footpath from a camera location.
"""
from pathlib import Path
import json,math,sys,numpy as np
from math import pi,cos,sin,atan2,ceil
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import geo as g,shapely
from shapely import affinity
from PIL import Image,ImageDraw
stage=root.parents[1]; src=stage/'SourceAssets'; out=stage/'Saved'/'Atlas'
out.mkdir(parents=True,exist_ok=True)
tiles=out/'PlanTiles';tiles.mkdir(exist_ok=True)
p=root/'layers'
read=lambda path:json.loads(path.read_text('utf-8-sig'))
j=read(p/'scene.json')
W=16384;S=1024;M=16;PX=W/2150.;SS=2;B=12
cells=[[] for r in range(256)]
def cmd(kind,pts,c,w=0,edge=None):
    q=[((x+1045)*PX,(1095-y)*PX)for x,y,*_ in pts]
    xs,ys=zip(*q)
    b=w*PX+B
    entry=(kind,q,c,w*PX,edge)
    for y in range(max(0,int((min(ys)-b)//S)),min(M,int((max(ys)+b)//S)+1)):
        for x in range(max(0,int((min(xs)-b)//S)),min(M,int((max(xs)+b)//S)+1)):cells[y*M+x].append(entry)
def poly(poly,c,edge=None,w=.31,hole='#314F45'):
    for piece in g.polygons(poly):
        cmd('poly',piece.exterior.coords,c,w,edge)
        for interior in piece.interiors:cmd('poly',interior.coords,hole,w,edge)
def dot(pt,r,c,edge=None,width=.13):
    x,y=pt[:2];cmd('dot',[(x-r,y+r),(x+r,y-r)],c,width,edge)
def line(pts,w,c):cmd('line',pts,c,w)
def rotate_rect(pt,l,w,angle):
    return affinity.rotate(g.box(pt[0]-l/2,pt[1]-w/2,pt[0]+l/2,pt[1]+w/2),angle,origin=pt,use_radians=True)
def data(id):
    a=np.load(p/('%03d.npz'%id))
    return a['v'][a['t']]
def layer(id,z,c,outline=None):
    v=data(id);v=v[np.ptp(v[:,:,2],axis=1)<.0002]
    if z!=None:v=v[abs(v[:,0,2]-z)<.0002]
    xy=v[:,:,:2]
    # True mesh boundaries. Unite only where a continuous outline matters.
    if outline:
        geom=shapely.union_all(shapely.polygons(xy),grid_size=.003).simplify(.022,preserve_topology=True)
        poly(geom,c,outline,.35)
    else:
        for tri in xy:cmd('poly',tri,c)
    print('Layer',id,z,len(v),flush=True)
    return len(v)
def tube(pts,w,c):
    line(pts,w,c)
    for xy in pts:dot(xy,w*.5,c)
for i in range(17):
    x=-1045+i*2150/16;y=1095-i*2150/16
    line([(x,-1055),(x,1095)],.7,'#183336');line([(-1045,y),(1105,y)],.7,'#183336')
poly(g.campus,'#325148','#91aca0',.63)
for k,poly0 in g.areas.items():
    t=g.tagsById[k]
    if not g.campus.contains(poly0.representative_point()):continue
    if t.get('landuse') in ('grass','forest','meadow') or t.get('natural') in ('grassland','wood'):poly(poly0,'#395d4d')
    if t.get('leisure') in ('track','pitch','stadium'):
        poly(poly0,'#836450' if t.get('leisure')=='track'else '#447466','#9C9F77')
    if t.get('amenity')=='parking':poly(poly0,'#435e55')
wet=layer(1,.066,'#257987','#5aa5a4')
layer(1,.118,'#247282')
layer(15,.079,'#257987','#58a5a5')
layer(2,.115,'#537e62');layer(2,.16,'#d3c9a2')
wood=read(src/'Woodland.json');trees=0
for k,row in enumerate(wood['objects']):
    if row['role']!='Canopy':continue
    for pt in row['transforms']:
        trees+=1;rad=1.52*pt[7]
        dot([pt[0]+.36,pt[1]-.52],rad,'#234638')
        dot(pt,rad,('#537355','#517a5c','#436a51','#577659','#426853')[k%5],'#345b4d')
roads=0
for z,c in [(.16,'#798f7f'),(.17,'#b3b7a0'),(.18,'#899c89'),(.205,'#dbdac2')]:roads+=layer(3,z,c)
layer(16,.349,'#ad8763')
# These two old building meshes are replaced by the octagonal gallery.
removed_footprints=0
for group in j['obstacles']:
    shape=g.Polygon(group[0],group[1:])
    if shape.centroid.distance(g.areas['806848402'].centroid)<1 and any(abs(shape.area-g.areas[code].area)<1 for code in ('806848401','806848402')):
        removed_footprints+=1
        continue
    poly(shape,'#94a491','#b8c4b2',.38)
ids='806848396 11043355 11185938 217855218 596973487 687370083 844548980 217855275 217855276 217855279 217855231 806848402'.split()
for k in ids:
    if k=='806848402':continue
    P=g.areas[k]
    poly(P,'#cda96d','#f9d99b',.57)
    for sub in g.polygons(P.buffer(-1.14)):
        for outline in (sub.exterior,*sub.interiors):line(outline.coords,.37,'#e5c78b')
assert removed_footprints==2
# Use MuseumLife's hand selected corner points, scaled parapet and timber landing.
reference=(-258.83399058,-60.89515141);angle=math.radians(8)
def contour(k,indices):
    return g.Polygon([g.ways[str(k)][n]for n in indices])
def museumxy(x,y):
    return (reference[0]+x*cos(angle)-y*sin(angle),reference[1]+x*sin(angle)+y*cos(angle))
rim=contour(806848402,[0,12,10,7,6,5,4,3])
body=contour(806848401,[3,4,5,7,8,0,1,2])
gallery=rotate_rect(museumxy(-35.913,-.115),8.378,25.241,angle)
poly(gallery,'#ac8051','#e7c79d',.31)
for n in [-38.034,-33.911]:
    line([museumxy(n,-12.4),museumxy(n,12.36)],.19,'#805d46')
poly(affinity.scale(rim,1.012,1.012,origin=reference),'#ddb77a','#f9d99b',.46)
poly(body,'#c69860','#875a41',.36)
poly(affinity.scale(body,.794,.794,origin=reference),'#dfbf81','#fbd890',.35)
for z in j['sights']:
    if '银杏' in z['name']:tube(z['path'],7.86,'#dcb25e')
# Use the three hut centres and ridge directions of photo_ginkgo.py.
axis=g.LineString(g.ways['544688571'])
for m in [148.7,158.45,168.2]:
    a=axis.interpolate(m);b=axis.interpolate(m+.36);theta=atan2(b.y-a.y,b.x-a.x)
    center=(a.x+sin(theta)*17.88,a.y-cos(theta)*17.88)
    poly(rotate_rect(center,4.43,4.53,theta-.145),'#956d4b','#eac18d',.24)
    poly(rotate_rect(center,.23,4.6,theta-.145),'#f6d598')
# A pin-prick symbol for the tree trunk and one for its crown.
v=np.load(p/'006.npz')['v'];v=v[v[:,2]<.018]
islands=shapely.union_all(shapely.buffer(shapely.points(v[:,:2]),.51,quad_segs=3))
rows=0
for part in g.polygons(islands):
    if part.area<.93:continue
    x,y=part.centroid.coords[0];rows+=1
    dot((x,y),1.47,'#a58b43','#d3b760',.14);dot((x,y),.27,'#e5cb78')
for site in read(p/'track-data.json'):
    def tr(x,y):
        return tuple(o+x*a+y*b for o,a,b in zip(site['origin'],site['right'],site['forward']))
    H=site['straight']
    A=g.LineString([tr(0,-H),tr(0,H)])
    poly(A.buffer(site['radius']+.7),'#bc7152','#f4c48e',.33)
    for idx in range(7):
        if idx<6:line(A.buffer(site['radius']-1.12*idx,quad_segs=60).exterior.coords,.102,'#f8d5b1')
    poly(A.buffer(site['radius']-6.72,quad_segs=60),'#47755a','#e6dcb4',.18)
    L=site['length']/2;W0=site['width']/2
    for i in range(-5,5,2):
        poly(g.Polygon([tr(x,y) for x,y in [(-W0,i*L/5),(W0,i*L/5),(W0,(i+1)*L/5),(-W0,(i+1)*L/5)]]),'#527e61')
    line([tr(-W0,-L),tr(W0,-L),tr(W0,L),tr(-W0,L),tr(-W0,-L)],.20,'#ede6c1')
    line([tr(-W0,0),tr(W0,0)],.19,'#ede6c1')
    line(g.Point(site['origin']).buffer(8.75).exterior.coords,.19,'#ede6c1')
    for sign in [-1,1]:
        for dx,dy in [(19,15),(8.7,5.5)]:
            line([tr(dx,sign*L),tr(dx,sign*(L-dy)),tr(-dx,sign*(L-dy)),tr(-dx,sign*L)],.19,'#ede6c1')
        dot(tr(0,sign*(L-10)),.3,'#ede6c1')
for k,wide in [('627377948',2.3),('693513891',2.3),('627377952',2.16),('988857960',2.4),('988857962',2.4),('683646721',8.32)]:
    if k not in g.ways:continue
    tube(g.ways[k],wide+.55,'#553e2f')
    tube(g.ways[k],wide,'#ecbd85' if k!='683646721' else '#e2b15f')
for r,c in [(26.04,'#b99b72'),(24.75,'#ead198'),(24.45,'#c5ab7c'),(19.3,'#f4dba2'),(19.0,'#d8b782'),(13.54,'#f5deb3'),(13.2,'#c3a277'),(4.1,'#eccd93'),(2.78,'#806047')]:dot((-52.15593,-120.19954),r,c)
poly(rotate_rect((-380.6,-40.3),2.26,3.43,.152),'#6b9461','#d9b580',.28)
dot(j['waterArt']['jet'],4.55,'#3797a3','#8bd9ce',.59)
o=j['waterArt']['origin'];u=j['waterArt']['axis'];poly(rotate_rect(o,13.7,.5,atan2(u[1],u[0])),'#f9de93')
print('render',W,'trees',trees,'ginkgos',rows,flush=True)
full=Image.new('RGB',(2048,2048),'#10272a')
for index,ls in enumerate(cells):
    ix=index%16;iy=index//16
    img=Image.new('RGB',((S+2*B)*SS,)*2,'#10272a');d=ImageDraw.Draw(img)
    for typ,pts,c,w,e in ls:
        draw=[(round((x-ix*S+B)*SS),round((y-iy*S+B)*SS))for x,y in pts]
        w=max(1,round(w*SS))
        if typ=='poly':d.polygon(draw,fill=c,outline=e,width=w)
        elif typ=='dot':d.ellipse(draw,fill=c,outline=e,width=w)
        else:d.line(draw,fill=c,width=w,joint='curve')
    tile=img.resize((S+2*B,)*2,Image.Resampling.LANCZOS).crop((B,B,B+S,B+S))
    tile.save(tiles/f'{index:03d}.png',compress_level=3)
    full.paste(tile.resize((128,128),Image.Resampling.LANCZOS),(ix*128,iy*128))
full.save(out/'plan.png')
meta=dict(tiles=256,side=1024,extent_m=2150,resolution_px=W,road_faces=roads,water_faces=wet,woodland=trees,avenue_stems=rows,landmarks=ids,version='1.5',museum_corner_count=8,landings_m2=round(gallery.area,2),retired_footprints=removed_footprints,attribution='© OpenStreetMap contributors')
(out/'Atlas15.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),'utf8')
print(meta)

