"""Eight original campus pedestrians. Z up, +X walking, +Y anatomical left, metres.
The scene is built from cross sections, still-pose meshes and a 22-bone walk cycle.
Authored as reusable geometry, no downloaded meshes or photographs.
"""
from __future__ import annotations
from math import *
from pathlib import Path
import json, sys, os, random, time
import numpy as np

DEST=Path(__file__).resolve().parent
def col(c):
    if isinstance(c,str):
        return tuple(int(c[k:k+2],16) for k in (0,2,4))
    return tuple(max(0,min(255,int(round(x)))) for x in c)
def tint(c,p):return col([x*p for x in col(c)])
def mix(a,b,t):return col([x*(1.-t)+y*t for x,y in zip(col(a),col(b))])
def spow(x,k):return copysign(abs(x)**k,x)
def lerp(a,b,t):return a+(b-a)*t
def clamp(x,a=0.,b=1.):return min(b,max(a,x))
def unit(v):return v/max(np.linalg.norm(v),1.e-12)
def xform(mat,t): return np.array(mat,dtype='f8') @ np.array(t,dtype='f8')
def vec(*p):return np.asarray(p,dtype='f8')
def blend(a,b,t):return ((a,1.-clamp(t)),(b,clamp(t)))
def assign(b,p):
    v=b(p) if callable(b) else b
    return ((v,1.),) if isinstance(v,str) else tuple((n,w)for n,w in v if w>.0000001)
def rot_y(a):
    c,s=cos(a),sin(a)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rot_z(a):
    c,s=cos(a),sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def rot_x(a):
    c,s=cos(a),sin(a)
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def compose(x=0.,y=0.,z=0.):return rot_z(z)@rot_y(y)@rot_x(x)
def from_to(v,w):
    a,b=unit(v),unit(w)
    cr=np.cross(a,b)
    x,y,z=cr
    m=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    return np.eye(3)+m+m@m/max((1.+np.dot(a,b)),1.e-9)
X=vec(1.,0.,0.);Y=vec(0.,1.,0.);Z=vec(0.,0.,1.)
class Mesh:
    def __init__(self):
        self.p=[];self.f=[];self.w=[];self.c=[];self.parts=[]
    def part(self,n):
        self.parts.append([n,len(self.p),len(self.f)])
    def add(self,p,c,b):
        v=len(self.p)
        p=tuple(p)
        self.p.append(p);self.w.append(assign(b,p));self.c.append(col(c))
        return v
    def tri(self,i,j,k):
        self.f.append((i,j,k))
    def connect(self,a,b,loop=True,flip=False):
        assert len(a)==len(b)
        for i in range(0,len(a) if loop else len(a)-1):
            j=(i+1)%len(a)
            if flip:
                self.tri(a[i],b[j],a[j]);self.tri(a[i],b[i],b[j])
            else:self.tri(a[i],a[j],b[j]);self.tri(a[i],b[j],b[i])
    def cap(self,r,invert=False,sharp=True):
        if sharp:
            r=[self.add(self.p[i],self.c[i],self.w[i]) for i in r]
        if invert:r=list(reversed(r))
        # Convex rings are triangulated as a fan. Derive the centre from the end.
        p=[sum(self.p[i][j] for i in r)/len(r) for j in range(3)]
        c=self.add(p,self.c[r[0]],self.w[r[0]])
        for i,v in enumerate(r):self.tri(c,v,r[(i+1)%len(r)])
    def loft(self,rows,c,b,n=12,k=1.,deform=None,cap=True,sharp=True,angles=None):
        # Rows go bottom to top, each (z,xc,yc,rx,ry[,sRGB[,exponent]]).
        rings=[]
        for j,row in enumerate(rows):
            z,x,y,a,d=row[:5];cl=row[5]if len(row)>5 else c
            q=row[6]if len(row)>6 else k
            r=[]
            for i in range(n):
                h=angles[i] if angles is not None else tau*i/n
                u,v=spow(cos(h),q),spow(sin(h),q)
                p=(x+a*u,y+d*v,z)
                if deform is not None:p=deform(j,i,h,p)
                cp=cl(j,i,h,p)if callable(cl)else cl
                r.append(self.add(p,cp,b))
            if j:self.connect(rings[-1],r)
            rings.append(r)
        if cap:self.cap(rings[0],True,sharp);self.cap(rings[-1],False,sharp)
        return rings
    def ell(self,p,r,c,b,n=8,m=5,rot=None):
        # Ellipsoid with arc-length sampling; narrow triaxial forms give fine details.
        rings=[]
        def transform(t):
            v=vec(*(x*y for x,y in zip(t,r)))
            if rot is not None:v=rot@v
            return v+np.asarray(p)
        bot=self.add(transform((0,0,-1)),c,b)
        for l in range(1,m):
            h=pi*(l/m-.5)
            row=[]
            for i in range(n):
                a=tau*i/n
                row.append(self.add(transform((cos(h)*cos(a),cos(h)*sin(a),sin(h))),c,b))
            if not rings:
                for i in range(n):self.tri(bot,row[(i+1)%n],row[i])
            else:self.connect(rings[-1],row)
            rings.append(row)
        top=self.add(transform((0,0,1)),c,b)
        for i in range(n):self.tri(top,row[i],row[(i+1)%n])
    def tube(self,pts,width,c,b,n=6,flat=None,ref=(1,0,0),closed=False,caps=False):
        pts=np.asarray(pts,'f8');nr=len(pts);rings=[]
        old=None
        for i,p in enumerate(pts):
            a=pts[(i+1)%nr] if closed or i<nr-1 else p
            z=pts[(i-1)%nr] if closed or i else p
            t=unit(a-z)
            r=np.asarray(ref)if old is None else old
            n1=r-np.dot(r,t)*t
            if np.linalg.norm(n1)<.08:n1=np.cross(t,Y if abs(t[1])<.95 else Z)
            n1=unit(n1)
            n2=unit(np.cross(t,n1));old=n1
            w=width[i] if isinstance(width,(list,tuple,np.ndarray)) else width
            h=flat[i] if isinstance(flat,(list,tuple,np.ndarray)) else (flat if flat is not None else w)
            row=[]
            for j in range(n):
                angle=tau*j/n
                v=p+w*cos(angle)*n1+h*sin(angle)*n2
                row.append(self.add(v,c,b))
            if rings:self.connect(rings[-1],row)
            rings.append(row)
        if closed:self.connect(rings[-1],rings[0])
        elif caps:
            self.cap(rings[0],True,False);self.cap(rings[-1],False,False)
        return rings
    def block(self,p,s,c,b,rot=None):
        # Hard edges use independent copies, keeping split normals packed with the colours.
        p=np.asarray(p)
        vv=[]
        for h in [-1,1]:
            for x,y in [(1,1),(-1,1),(-1,-1),(1,-1)]:
                a=.5*np.asarray(s)*vec(x,y,h)
                vv.append(tuple(p+(rot@a if rot is not None else a)))
        for indices in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            i,j,k,l=[self.add(vv[v],c,b)for v in indices]
            self.tri(i,j,k);self.tri(i,k,l)
    def ribbon(self,pairs,c,b,flip=False):
        prev=None
        for a,d in pairs:
            q=[self.add(a,c,b),self.add(d,c,b)]
            if prev is not None:self.connect(prev,q,False,flip)
            prev=q
    def data(self):
        self.P=np.array(self.p,'f8');self.F=np.array(self.f,'i4');self.C=np.array(self.c,'u1')
        self.parts.append(['End',len(self.P),len(self.F)])
        self.groups={k:dict(nv=j-i,nt=g-f) for ((k,i,f),(_,j,g)) in zip(self.parts,self.parts[1:])}
        self.parts.pop()
        return self

# Each rig uses the same joint locations; changes in stature are object scale.
def skeleton():
    bones={}
    def add(n,p,q,parent):bones[n]={'parent':parent,'head':np.array(p,'f8'),'tail':np.array(q,'f8')}
    add('Root',(0,0,0),(0,.12,0),None)
    add('Pelvis',(0,0,.924),(0,0,1.065),'Root')
    add('Spine',(0,0,1.065),(0,0,1.475),'Pelvis')
    add('Neck',(0,0,1.475),(.008,0,1.535),'Spine')
    add('Head',(.008,0,1.535),(.008,0,1.765),'Neck')
    add('Hair',(-.075,0,1.613),(-.115,0,1.433),'Head')
    for s,side in [(1,'L'),(-1,'R')]:
        def point(x,y,z):return (x,s*y,z)
        add('UpperArm'+side,point(0,.19,1.407),point(-.022,.244,1.116),'Spine')
        add('Forearm'+side,point(-.022,.244,1.116),point(.024,.248,.868),'UpperArm'+side)
        add('Hand'+side,point(.024,.248,.868),point(.042,.241,.70),'Forearm'+side)
        add('Thigh'+side,point(0,.093,.924),point(.019,.103,.506),'Pelvis')
        add('Shin'+side,point(.019,.103,.506),point(0,.104,.088),'Thigh'+side)
        add('Foot'+side,point(0,.104,.088),point(.143,.104,.042),'Shin'+side)
        add('Toe'+side,point(.143,.104,.042),point(.195,.104,.034),'Foot'+side)
    return bones
BONES=skeleton()
STATURE=1.769
FPS=30
COUNT=32
DURATION=COUNT/FPS
STRIDE=1.26
TARGET_SPEED=STRIDE/DURATION
# Filename, Chinese short label, height, top, sleeve, under, trousers, shoes, bag, skin, hair, hair type, garment, detail.
STYLES=[
('Cypress','青松',1.81,'165953','195D58','F0EADF','273644','F1E9D4','91805E','D39A76','231E20','side','coach','specs'),
('Apricot','杏叶',1.66,'E7A13F','E39A36','F7EACF','715444','E7DFD1','834844','EDB99A','322323','high','hood','books'),
('Marine','晴海',1.78,'263E66','E7DEC8','F1EEE3','9A886E','D5DBE0','42576C','D69C78','201E23','short','varsity','cap'),
('Cloud','白露',1.695,'D9CBB8','D9CBB8','E7E1CE','597B94','F8EAD8','333F43','DEAB88','312123','bob','knit','scarf'),
('Denim','远山',1.76,'46667D','46667D','E8DCD1','655D56','F3EBDF','A5693F','E8B68C','1E1B19','part','denim','books'),
('Maple','枫红',1.64,'AE4449','A74046','E7D2B7','42556B','E2E1D7','DFCE9F','E7AD8B','302125','low','sweat','tote'),
('Graphite','稜线',1.845,'CACBC6','333D46','28313F','28313A','A64538','7B342D','BF845F','191719','short','track','phones'),
('Sage','秋禾',1.70,'789580','789580','E7E2D2','CFBF9F','E2DECA','664435','E7B69B','492D25','longbob','coach','satchel')]
class Person(Mesh):
    def __init__(self,idx):
        super().__init__();self.idx=idx
        (self.name,self.label,self.height,self.top,self.sleeve,self.under,self.pant,self.shoe,self.bag,self.skin,self.hair,self.cut,self.style,self.item)=STYLES[idx]
        self.fem=bool(idx%2)
        self.hascap=idx in (2,6);self.skin=tint(self.skin,.97);self.specs=idx in (0,4,7)
        self.pack=idx not in (4,5,7)
        self.book=idx in (1,4,7)
        self.dark='332F31'
        self.accent=['F4B954','A54135','CA453D','A23D36','E5B35D','FCE6CB','D28637','F4E8CE'][idx]
        self.bw=[1.04,.935,1.,.947,.974,.96,1.065,.935][idx]
        self.build_head()
        self.build_hair()
        self.build_body()
        for sign,side in [(1,'L'),(-1,'R')]:
            self.arms(sign,side)
            self.legs(sign,side)
            self.shoes(sign,side)
        self.accessories()
        self.data()

    def build_head(self):
        self.part('face')
        b='Head';s=self.skin
        width=[1.02,.94,1.01,.96,.975,.95,1.04,.94][self.idx]
        # Anatomical rows follow chin, lower lip, upper lip, nostril, bridge, orbital rim and skull.
        d=.003 if self.fem else .0
        src=[(1.517,.058,.025,.025,.0),(1.526,.044,.058,.044,.0),(1.543,.024,.084,.059,.0),
             (1.559,.018,.089,.067,.000),(1.571,.015,.094,.071,.001),
             (1.581,.013,.094,.073,.004),(1.592,.012,.094,.076,.017),
             (1.602,.011,.095,.077,.022-d),(1.615,.010,.096,.079,.014),
             (1.629,.009,.094,.078,.010),(1.641,.007,.098,.077,.007),
             (1.652,.006,.102,.078,.004),(1.670,.002,.105,.078,.0),
             (1.696,-.003,.103,.076,.0),(1.722,-.006,.087,.070,.0),
             (1.744,-.008,.061,.049,.0),(1.755,-.011,.033,.022,.0)]
        rows=[(z,x,0,rx,ry*width)for z,x,rx,ry,nose in src]
        self.skull=rows
        def bump(j,y):
            return src[j][-1]*exp(-((y/.0098)**2)) + (.008 if j in (6,7) else .0)*exp(-((abs(y)-.0115)/.005)**2)
        def mod(j,i,t,p):
            x,y,z=p
            if x>src[j][1]:
                x+=bump(j,y)
                if j==9:x-=.0025*exp(-((abs(y)-.032)/.016)**2)
                if j==11:x+=.0018*exp(-((abs(y)-.033)/.019)**2)
            return (x,y,z)
        def front(z,y):
            for j in range(1,len(rows)):
                if rows[j][0]>=z:
                    def at(k):
                        p=rows[k]
                        return p[1]+p[3]*sqrt(max(0,1-(y/p[4])**2))+bump(k,y)
                    return lerp(at(j-1),at(j),clamp((z-rows[j-1][0])/(rows[j][0]-rows[j-1][0])))
            return .053
        self.front=front
        tint_ear=mix(s,'AE5343',.16)
        def color(j,i,t,p):
            y=p[1]
            if j in (0,1):return tint(s,.84)
            if cos(t)<-.2:return tint(s,.92)
            if j==6 and abs(y)<.018:return tint(s,.78)
            if j in (7,8):return mix(s,'BE6357',.2*exp(-((abs(y)-.047)/.018)**2))
            if j in (9,10) and .015<abs(y)<.052:return mix(s,'78564B',.14)
            if j in (3,4,5)and abs(y)<.023:return mix(s,'AE5846',.16)
            return s
        angles=[radians(t)for t in (0,5.8,10,15,22.5,30,40,54,70,90,115,143,180,217,245,270,290,306,320,330,337.5,345,350,354.2)]
        self.loft(rows,color,b,n=len(angles),deform=mod,angles=angles,sharp=False)
        # Neck sits under the jaw with shadow from the chin.
        self.loft([(1.402,0,0,.074,.078,tint(s,.81)),(1.482,.001,0,.057,.057,tint(s,.94)),(1.537,.009,0,.057,.055,tint(s,.82)),(1.578,.014,0,.061,.060,tint(s,.78))],s,lambda p:blend('Neck','Head',(p[2]-1.494)/.067),n=12)
        # Helix and earlobes
        for d in [1,-1]:
            self.ell((.007,d*.075*width,1.608),(.017,.011,.028),tint_ear,b,n=8,m=5)
            self.ell((.010,d*(.075*width+.0085),1.610),(.009,.003,.015),tint(tint_ear,.81),b,n=6,m=4)
            if self.fem:
                self.ell((.012,d*(.075*width+.008),1.589),(.0036,.0025,.0038),'F1CF87',b,n=5,m=3)
            # Almond-shaped eyes, upper lash, soft eyelid fold and limbal ring.
            center=.031*width;ze=1.633+(.0013 if self.fem else 0)
            span=.0141 if self.fem else .0136
            def eye(u,k,lift=.0):
                y=d*(center+span*u)
                z=ze+.0017*u+(.0045+.0005*sin(self.idx) if k>0 else .0036)*k*sqrt(max(.0001,1-u*u))
                return (front(z,y)+.0022+lift,y,z)
            ct=self.add(eye(0,0,.00025),'D8C7B6',b)
            lid=[self.add(eye(cos(tau*j/12),copysign(1,sin(tau*j/12))),'E6D7C6',b)for j in range(12)]
            if d<0:lid.reverse()
            for i,v in enumerate(lid):self.tri(ct,v,lid[(i+1)%len(lid)])
            pos=eye(.01,.02,.0023)
            self.ell(pos,(.0019,.0057,.0046),'37282B',b,n=8,m=4,rot=rot_z(d*.455))
            self.ell((pos[0]+.0013,pos[1],pos[2]+.0005),(.0011,.0034,.0032),'201D1B',b,n=7,m=3,rot=rot_z(d*.455))
            self.ell((pos[0]+.0023,pos[1]+.001,pos[2]+.0013),(.00072,.00079,.00077),'F7EEDD',b,n=5,m=3)
            self.tube([eye(i,.95,.0014)for i in (-.96,-.66,-.3,0,.4,.78,.99)], [.0004,.0008,.0011,.0012,.0013,.0013,.00032],mix(self.hair,'392A26',.35),b,n=4)
            brow=[]
            for u,z in [(-.99,.016),(-.5,.0178),(.25,.019),(.86,.018),(1.43,.013)]:
                y=(center+.017*u)*d
                brow.append((front(ze+z,y)+.0025,y,ze+z))
            self.tube(brow,[.0009,.0018,.0021,.0013,.00035],mix(self.hair,s,.12),b,n=5,flat=[.0018,.003,.0036,.0027,.00055],ref=X)
            self.ell((.119,d*.0085,1.593),(.0013,.0036,.0014),tint(s,.52),b,n=6,m=3)
        lip=mix(s,'A84944',.61 if self.fem else .42)
        path=[]
        for v in (-1,-.71,-.36,0,.36,.71,1):
            y=(.0213+(.00125*cos(self.idx*1.5)))*v;z=1.566+(.003+.0020*sin(self.idx*1.6+.32))*v*v
            path.append((front(z,y)+.0029,y,z))
        self.tube(path,[.0004,.0016,.002,.0024,.002,.0016,.0004],lip,b,n=6,flat=[.0004,.0027,.004,.0035,.004,.0027,.0004])
        self.tube([(x+.0014,y,z+.0018-abs(y)*.055)for x,y,z in path],[.00025,.00054,.00085,.00096,.00085,.00054,.00025],tint(lip,.75),b,n=4)
        if self.specs:
            frm=['23292C','443428','2C2627'][[0,4,7].index(self.idx)]
            for d in [-1,1]:
                loop=[]
                for i in range(14):
                    t=tau*i/14
                    y=d*(.0348+.0282*spow(cos(t),.82));z=1.633+.0195*spow(sin(t),.89)
                    loop.append((.127-.299*abs(y),y,z))
                self.tube(loop,.0018,frm,b,n=4,closed=True)
                self.tube([(.108,.063*d,1.641),(.098,.072*d,1.642),(.073,d*.078,1.64),(.008,d*.078,1.63),(-.005,d*.079,1.608)],.0022,frm,b,n=5)
            self.tube([(.124,-.009,1.638),(.126,0,1.641),(.124,.009,1.638)],.0019,frm,b,n=5)

    def build_hair(self):
        self.part('hair')
        b='Head';hc=self.hair
        hi=mix(hc,'AC7E61',.14)
        chin=self.cut in ('bob','longbob')
        n=24
        def scalp(a,t):
            front=max(cos(a),0.)
            if chin:
                line=1.504+.183*clamp((cos(a)-.29)/.53)+.009*cos(5*a)
                if self.cut=='longbob':line-=.087*(1-clamp((cos(a)-.27)/.5))
            else:
                line=1.557+.093*clamp(cos(a)+.68)+.038*front+.009*sin(4*a+self.idx*.9)
                if self.fem:line+=.007*front+.013*exp(-(cos(a)/.34)**2)
                else:line-=.012*exp(-((cos(a)-.27)/.18)**2)
            gap=clamp((1.666-line)/.12)
            if t<=.24:
                z=lerp(line,max(line+.025,1.652),t/.24)
                rx=.116-.003*gap+.008*sin(3*a)*gap
                ry=.087+(.018 if chin else -.001)*gap
                if chin:rx+=.009*gap
            else:
                q=(t-.24)/.76*pi*.5
                z=lerp(max(line+.025,1.65),1.767,sin(q))
                rx=.116*cos(q);ry=(.087+(.018 if chin else -.001)*gap)*cos(q)
            x=-.006+rx*cos(a)
            y=ry*sin(a)
            if line<1.56 and front>.05 and not chin:x-=.004
            if t<.13:x-=.005+.006*gap
            # Prevent hair-to-skin clipping at the crown and temples.
            if not chin and t<=.24 and cos(a)<.25:
                w=clamp((1.663-z)/.12)
                x+=.024*w*max(0,-cos(a)); y*=1.-.134*w
            for idx in range(1,len(self.skull)):
                p=self.skull[idx-1];q=self.skull[idx]
                if z>q[0]:continue
                s=clamp((z-p[0])/(q[0]-p[0]))
                xc,_,rx,ry=[lerp(p[i],q[i],s)for i in range(1,5)]
                f=sqrt(((x-xc)/(rx+.006))**2+(y/(ry+.006))**2)
                if f<1:
                    x=xc+(x-xc)/f; y=y/f
                break
            if not chin and not self.fem:
                x+=.005*(front**2)*sin(3.8*t)
                z+=.0049*(.5+.5*sin(2*a+.72))*sin(3*t)
            return (x,y,z)
        rings=[]
        for j,t in enumerate([0,.065,.24,.39,.57,.75,.90,.977]):
            r=[self.add(scalp(tau*i/n,t),mix(hc,hi,.24+.25*cos(i*2.55)),b)for i in range(n)]
            if j:self.connect(rings[-1],r)
            rings.append(r)
        self.cap(rings[-1],False,False)
        inside=[self.add((self.p[i][0]*.86,self.p[i][1]*.86,self.p[i][2]+.008),tint(hc,.8),b)for i in rings[0]]
        self.connect(inside,rings[0])
        if self.cut in ('part','side','short') and not self.hascap:
            d=-1 if self.idx==4 else 1
            # Overlapping cast locks, each follows a short swept path across the crown.
            for i in range(6):
                f=i/5
                p=[(.011+f*.045,-.033*d,1.757-.013*f),(.043+.031*f,-.030*d,1.754-.013*f),
                   (.071+.021*f,(-.009-.022*f)*d,1.743-.026*f),(.086+.016*f,(.024-.032*f)*d,1.725-.023*f),
                   (.082+.028*f,(.051-.038*f)*d,1.697-.018*f),(.077+.030*f,(.056-.028*f)*d,1.682-.016*f)]
                self.tube(p,[.008,.010,.014,.014,.012,.001],mix(hc,hi,.12+.55*f),b,n=6,flat=[.010,.014,.020,.016,.011,.001],ref=X,caps=True)
            for d in [1,-1]:
                self.tube([(.041,d*.069,1.681),(.050,d*.069,1.655),(.038,d*.076,1.619)], [.016,.014,.004],hc,b,n=6,flat=[.008,.009,.003])
        elif self.cut in ('high','low'):
            high=self.cut=='high';z0=1.695 if high else 1.581
            x0=-.114 if high else -.101
            self.ell((x0,0,z0),(.025,.034,.028),self.accent,b,n=10,m=5)
            self.tube([(x0-.006,0,z0),(-.144,0,z0+.022),(-.166,.006,z0-.004),(-.18,.008,z0-.065),(-.177,.022,z0-.139),(-.164,.047,z0-.205),(-.157,.051,z0-.228)], [.020,.028,.037,.038,.034,.026,.006],hc,'Hair',n=10,caps=True)
            for d in [-1,1]:
                self.tube([(.039,d*.071,1.688),(.064,d*.061,1.666),(.054,d*.068,1.625),(.062,d*.069,1.585)], [.012,.009,.006,.0008],hi,b,n=6,flat=[.008,.006,.004,.0004])
        elif chin:
            for d in [-1,1]:
                for j in range(3):
                    bot=1.45+(0 if self.cut=='longbob' else .072)+.006*j
                    pts=[(.018,.071*d,1.715),(.049,d*(.070+j*.006),1.663),(.057,d*(.074+j*.007),1.59),(.059,d*(.074+j*.007),1.535),(.047,d*(.068+j*.01),bot)]
                    self.tube(pts,[.024,.014,.011,.01,.001],mix(hc,hi,.19*j),b,n=7,flat=[.008,.012,.007,.006,.001])
        if self.hascap:
            c=['EEE6D2','677856'][0 if self.idx==2 else 1]
            self.loft([(1.689,-.003,0,.123,.091,tint(c,.87)),(1.701,-.003,0,.124,.092),(1.743,.000,0,.116,.083),(1.769,-.001,0,.085,.069),(1.782,-.003,0,.044,.045),(1.784,0,0,.019,.022)],c,b,n=16)
            self.ell((0,0,1.785),(.009,.009,.004),tint(c,.83),b)
            cap=[]
            for j in range(3):
                ring=[]
                for i in range(15):
                    t=(i-7)/7
                    x=.110-.082*t*t+j*.042*(1-.96*t*t)
                    y=.089*t
                    z=1.697-.015*t*t-j*.008*(1-t*t)
                    ring.append(self.add((x,y,z),c,b))
                if cap:self.connect(cap[-1],ring,False,True)
                cap.append(ring)
            rim=[self.p[i]for i in cap[-1]]
            self.tube(rim,.0024,tint(c,.83),b,n=5)
            self.ell((.120,0,1.724),(.004,.015,.013),self.top,b,n=8,m=4)
        if self.item=='phones':
            self.tube([(-.01,.099*cos(i*pi/14),1.625+.173*sin(i*pi/14))for i in range(15)],.015,'232629',b,n=8,flat=.007)
            for d in [-1,1]:
                self.ell((.0,.094*d,1.617),(.039,.026,.045),'292829',b,n=10,m=6)
                self.ell((.0,.112*d,1.617),(.032,.008,.037),'676864',b,n=10,m=4)
                self.ell((.0,.119*d,1.617),(.016,.003,.022),'413D39',b,n=8,m=4)


    def build_body(self):
        self.part('coat')
        tight=self.style in ('track','denim','knit')
        thick=self.style in ('hood','sweat','varsity')
        zipper=self.style in ('coach','track','denim','knit')
        hem=[.886,.942,.906,.901,.917,.89,.897,.943][self.idx];self.hem=hem
        c=self.top;mid=tint(c,.91);rib=tint(c,.80)
        b=lambda p:blend('Pelvis','Spine',(p[2]-.934)/.219)
        self.coat_bind=b
        def r(rx):return rx*(.976 if tight else (1.041 if thick else 1.0))
        def w(w):return self.bw*w
        rows=[(hem,-.008,0,r(.125),max(w(.182),.178),rib),
              (hem+.011,-.007,0,r(.127),max(w(.184),.179),mid),
              (hem+.057,-.004,0,r(.128),w(.185),rib if thick else c),
              (hem+.069,-.005,0,r(.131),w(.188),c),
              (1.048,-.004,0,r(.13),w(.182),mid),
              (1.073,-.007,0,r(.124),w(.171),c),
              (1.146,-.006,0,r(.117),w(.159 if self.fem else .167),c),
              (1.23,-.002,0,r(.119),w(.168 if self.fem else .176),c),
              (1.301,.003 if self.fem else 0,0,r(.132 if self.fem else .126),w(.181),c),
              (1.371,-.003,0,r(.124),w(.189),c),
              (1.405,-.007,0,r(.110),w(.196),c),
              (1.433,-.011,0,r(.094),w(.172),c),
              (1.466,-.010,0,r(.081),w(.099),mid),
              (1.477,-.005,0,r(.069),w(.074),mid)]
        rows.sort(key=lambda v:v[0])
        def shape(k,i,a,p):
            x,y,z=p
            if 2<=k<=6:
                wave=.004*sin(a*6.1+k*.46)+.002*sin(a*11+k*1.26)
                x+=wave*cos(a);y+=wave*sin(a)
                if k==4:z+=.012*sin(2*a+.4)
            if k==8 and self.fem:x-=.006*exp(-(y/.038)**2)
            if k==0:z-=.017*(max(-cos(a),0.)+.19*sin(3*a))
            return x,y,z
        k=.905
        self.loft(rows,c,b,n=20,k=k,deform=shape)
        def front(z,y=0.,extra=.004):
            def at(row):
                _,x,yc,rx,ry,color=row
                return x+rx*max(0.,1.-(abs(y)/ry)**(2/k))**(k/2)
            for i in range(1,len(rows)):
                if z<=rows[i][0]:
                    t=clamp((z-rows[i-1][0])/(rows[i][0]-rows[i-1][0]))
                    return lerp(at(rows[i-1]),at(rows[i]),t)+extra
            return at(rows[-1])+extra
        self.bodyfront=front
        if zipper:
            offset=.06 if self.style=='knit' else (.035 if self.style!='track' else .0)
            opening=[]
            for r in rows[1:]:
                z=r[0];gap=offset*(.74+.48*clamp((z-1.15)/.21))+.002
                if z>=1.41:gap+=.012
                if z>1.445:gap=min(gap,.053)
                opening.append((z,gap))
            if self.style!='track':
                for s in [-1,1]:
                    pairs=[((front(z,0,.005),0,z),(front(z,s*y,.006),s*y,z))for z,y in opening]
                    self.ribbon(pairs,self.under,b,flip=s<0)
                if self.style in ('denim','knit'):
                    for z in np.arange(1.02,1.423,.053):
                        half=offset*.70
                        self.ribbon([((front(h,-half,.007),-half,h),(front(h,half,.007),half,h))for h in [z,z+.013]],tint(self.under,.68)if self.style=='knit'else '3E454B',b)
            for d in [-1,1]:
                pts=[(front(z,d*y,.007),d*y,z) for z,y in opening]
                self.tube(pts,.0046,tint(c,.62),b,n=5,flat=.0064,ref=X)
                if self.style in ('coach','denim'):
                    self.tube([(front(z,d*y,.010),d*y,z)for z,y in [(1.316,.047),(1.371,.054),(1.424,.085),(1.463,.071)]],[.003,.007,.011,.008],mix(c,'FDF3CD',.11),b,n=6,flat=[.001,.018,.026,.011],ref=X)
                if self.style=='denim':
                    p=[((front(z,.062,.007),d*.062,z),(front(z,.116,.006),d*.116,z))for z in [1.254,1.31,1.33]]
                    self.ribbon(p,tint(c,.91),b,d<0)
                    self.tube([(front(1.31,y,.012),y*d,1.31)for y in (.062,.085,.111)],.0028,tint(c,.69),b,n=4)
                    self.ell((front(1.302,.086,.011),d*.086,1.302),(.0032,.0054,.0054),'DEC18F',b,n=6,m=3)
                if self.style!='denim':
                    line=[(1.084+.079*t,.119-.048*t)for t in (0,.5,1.)]
                    self.tube([(front(z,d*y,.005),d*y,z)for z,y in line],.004,tint(c,.65),b,n=5,flat=.006)
            if self.style=='track':
                self.tube([(front(z,0,.007),0.,z)for z,y in opening],.004,'262F35',b,n=5)
                self.block((front(1.373,0,.012),0,1.373),(.008,.010,.033),'9EABAB',b)
        if self.style in ('coach','denim','knit') and self.item!='scarf':
            self.loft([(1.44,-.008,0,.085,.087),(1.464,.002,0,.085,.077),(1.483,.003,0,.074,.068),(1.487,.006,0,.061,.062)],self.under,b,n=12)
            if self.style in ('coach','denim'):
                for d in [-1,1]:
                    self.tube([(-.081,.015*d,1.48),(-.04,.067*d,1.494),(.013,.077*d,1.482),(.062,.071*d,1.457),(.10,.057*d,1.404)], [.012,.012,.014,.017,.002],mix(c,'F1E6D6',.11),b,n=6,flat=[.025,.031,.034,.022,.001],ref=X)
        if self.style in ('varsity','hood','track','sweat'):
            self.loft([(1.44,-.009,0,.090,.088),(1.47,0,0,.081,.081),(1.49,.003,0,.066,.067),(1.492,.003,0,.061,.063)],mid,b,n=12)
        if self.style=='varsity':
            for z in [hem+.014,hem+.033]:
                self.loft([(z,-.008,0,.129,.185),(z+.009,-.008,0,.131,.186)],self.under,b,n=16,k=k,cap=False)
            for z in np.arange(.99,1.419,.078):
                self.ell((front(z,0,.006),0.,z),(.004,.007,.007),'F2E1B7',b,n=7,m=3)
            for s in [-1,1]:
                self.tube([(front(z,s*y,.007),s*y,z)for z,y in [(1.015,.14),(1.06,.112),(1.111,.076)]],.005,self.under,b,n=5,flat=.009)
        if self.style in ('hood','sweat'):
            if self.style=='hood':
                self.loft([(1.26,-.133,0,.022,.04),(1.305,-.128,0,.047,.099),(1.375,-.113,0,.061,.14),(1.451,-.077,0,.089,.143),(1.491,-.044,0,.125,.114),(1.497,-.035,0,.099,.099)],mid,b,n=16)
                for s in [-1,1]:
                    pts=[(front(z,s*y,.013),s*y,z)for z,y in [(1.486,.034),(1.434,.033),(1.38,.042),(1.302,.047)]]
                    self.tube(pts,.0023,'F2E4C7',b,n=5)
                    self.block((pts[-1][0],pts[-1][1],1.296),(.006,.005,.017),self.dark,b)
            for s in [-1,1]:
                self.ribbon([((front(z,0,.006),0,z),(front(z,s*y,.006),s*y,z))for z,y in [(1.008,.105),(1.066,.119),(1.122,.064),(1.157,.058)]],tint(c,.936),b,s<0)
                self.tube([(front(z,s*y,.008),s*y,z)for z,y in [(1.066,.118),(1.115,.075),(1.124,.062)]],.004,rib,b,n=4)
        if self.style!='denim':
            # Embroidered pennant on the chest, kept readable from a walkway.
            y=.079;z=1.323;theta=.39
            x=front(z,y,.011)
            self.block((x,y,z),(.006,.034,.031),self.accent,b,rot_z(theta))
            self.block((x+.004,y+.001,z+.003),(.006,.020,.005),self.under,b,rot_z(theta))
        if self.item=='scarf':
            c='A24740'
            self.loft([(1.393,0,0,.131,.089,tint(c,.84)),(1.433,-.003,0,.139,.120),(1.465,-.011,0,.107,.109,tint(c,.8)),(1.49,0,0,.107,.095),(1.51,.012,0,.085,.089,tint(c,.91))],c,b,n=15)
            self.tube([(front(z,.047,.028),-.048-.027*sin(6*z),z)for z in (1.485,1.426,1.38,1.317,1.255,1.196,1.173)],.012,c,b,n=8,flat=.04,ref=X,caps=True)
            self.tube([(front(z,.047,.03),-.048-.027*sin(6*z),z)for z in (1.203,1.214)],.013,'E7D1B0',b,n=8,flat=.0404,ref=X)
    def arms(self,d,side):
        self.part('arm'+side)
        u,f,h='UpperArm'+side,'Forearm'+side,'Hand'+side
        def bind(p):
            z=p[2]
            if z<.908:return blend(h,f,(z-.823)/.085)
            if z<1.225:return blend(f,u,(z-1.016)/.185)
            if z>1.361:return blend(u,'Spine',.57*clamp((z-1.36)/.105))
            return u
        c=self.sleeve;dark=tint(c,.91)
        w=.954 if self.fem else (1.04 if self.style in ('varsity','track') else 1.)
        rib=self.top if self.style=='varsity'else dark
        pts=[(.86,.024,.249,.039,.036,rib),(.875,.025,.249,.045,.04,rib),(.913,.015,.249,.046,.042,rib),
             (.924,.01,.247,.061,.051,c),(.955,.006,.245,.057,.049,c),(1.019,-.002,.246,.061,.055,c),
             (1.075,-.012,.245,.061,.056,c),(1.103,-.023,.244,.068,.059,dark),
             (1.12,-.023,.243,.061,.055,c),(1.137,-.021,.242,.069,.060,c),
             (1.199,-.016,.23,.075,.062,c),(1.283,-.011,.215,.076,.066,c),
             (1.352,-.003,.202,.082,.069,c),(1.393,-.007,.193,.078,.067,c),(1.422,-.012,.182,.062,.053,c),(1.438,-.015,.16,.038,.029,c)]
        self.loft([(z,x,y*d,a*w,b*w,col)for z,x,y,a,b,col in pts],c,bind,n=10)
        if self.style in ('track','varsity'):
            if self.style=='track':
                self.tube([(x,d*(y+ry*w),z)for z,x,y,rx,ry,cl in pts[3:-1]],.010,'E6E6E2',bind,n=4,flat=.003,ref=X)
            else:
                self.loft([(.884,.021,.249*d,.046,.042),(.893,.021,.249*d,.047,.043)],self.under,bind,n=10,cap=False)
        self.part('hand'+side)
        s=self.skin
        # Relaxed metacarpal slope, separate thumb and four tapered digits.
        self.loft([(.761,.035,.248*d,.032,.013,tint(s,.91)),(.784,.033,.249*d,.038,.019),(.815,.031,.247*d,.037,.021),(.841,.026,.248*d,.029,.022),(.869,.022,.248*d,.031,.024,tint(s,.84)),(.901,.014,.248*d,.036,.024,tint(s,.76))],s,h,n=9)
        for idx,(x,sz) in enumerate([(.006,.056),(.023,.070),(.041,.079),(.058,.071)]):
            y=d*(.250+.001*sin(idx))
            r=.0091 if idx else .0074
            self.tube([(x,y,.787),(x+.003,y,.757),(x+.008,y-.008*d,.769-.7*sz),(x+.012,y-.021*d,.77-sz),(x+.012,y-.024*d,.769-sz)], [r*.82,r,.90*r,r*.83,r*.39],tint(s,.974),h,n=6,caps=True)
        self.tube([(.045,d*.248,.824),(.06,d*.237,.803),(.072,d*.232,.778),(.077,d*.221,.762),(.075,d*.219,.759)],[.013,.015,.012,.009,.005],s,h,n=7,caps=True)
        if self.idx in (0,2,6) and d==1:
            self.loft([(.844,.025,.249,.033,.026),(.865,.025,.249,.034,.027)],'282F35',h,n=10)
            self.ell((.026,.274,.855),(.017,.005,.017),'909C9A',h,n=8,m=4)
            self.ell((.026,.277,.855),(.014,.003,.014),'1D3038',h,n=8,m=4)
        if self.book and d<0:
            # Book is grasped by its upper spine and carried outside the thigh.
            tone='366573'if self.idx==1 else('C89D55'if self.idx==4 else'924637')
            p=vec(.063,-.215,.647)
            rot=rot_y(-.09)
            self.block(p,(.207,.021,.242),'EAD9B2',h,rot)
            for sgn in [-1,1]:
                self.block(p+vec(0,.011*sgn,0),(.217,.003,.251),tone,h,rot)
            self.block(p+rot@vec(-.105,0,0),(.01,.022,.25),tone,h,rot)
            for z,l in [(.069,.119),(.05,.087),(-.077,.04)]:
                self.block(p+rot@vec(-.076+l*.5,-.014,z),(l,.002,.009),'ECD093',h,rot)


    def legs(self,d,side):
        self.part('leg'+side)
        c=self.pant;shadow=tint(c,.81);wash=tint(c,1.12)
        t,s,f='Thigh'+side,'Shin'+side,'Foot'+side
        def bind(p):
            x,y,z=p
            if z<.16:return blend(f,s,(z-.046)/.10)
            if z<.659:
                # Fabric behind the knee follows the nearest segment.
                return blend(s,t,(z-.421)/.17)
            if z>.796:return blend(t,'Pelvis',(z-.796)/.178)
            return t
        if d==1:
            self.loft([(.796,-.006,0,.034,.045),(.821,-.012,0,.084,.139),(.856,-.012,0,.096,.157),(.929,-.008,0,.086,.147),(.98,-.007,0,.074,.125)],c,'Pelvis',n=16,k=.82)
        baggy=self.idx in (1,3,5)
        ankle=.155 if self.idx in (0,4)else (.101 if baggy else .136)
        wide=1.18 if baggy else (.896 if self.style=='track'else 1.)
        rows=[(ankle,-.002,.103,.058*wide,.055*wide,shadow),(ankle+.023,.001,.102,.059*wide,.054*wide,wash),
              (ankle+.046,-.004,.104,.061*wide,.056*wide,c),(.229,-.005,.103,.058*wide,.055*wide,c),
              (.314,-.013,.103,.069*wide,.061*wide,c),(.384,-.004,.102,.075*wide,.065*wide,c),
              (.465,.012,.103,.068*wide,.061*wide,shadow),(.49,.014,.102,.075*wide,.066*wide,c),
              (.517,.021,.102,.068*wide,.062*wide,c),(.546,.017,.101,.077*wide,.069*wide,wash),
              (.601,.016,.099,.082,.071,c),(.69,.009,.097,.093,.078,c),(.765,-.005,.094,.101,.084,c),
              (.835,-.009,.086,.102,.085,c),(.864,-.005,.082,.095,.078,c),(.884,-.005,.076,.079,.065,c),(.946,-.001,.068,.067,.065,shadow)]
        def creases(j,i,a,p):
            x,y,z=p
            if j in (2,3,6,7,8,9):
                q=sin(a*3.+j*1.56)*.005
                x+=q*cos(a);y+=q*sin(a)
                z+=.009*cos(a+j*.71)
            return x,y,z
        self.loft([(z,x,d*y,a,b,v)for z,x,y,a,b,v in rows],c,bind,n=12,k=.933,deform=creases)
        self.loft([(.061,.001,d*.104,.041,.034),(.091,.0,d*.104,.043,.036),(.19,.0,.103*d,.049,.038)],'D4D2BD'if self.idx!=6 else'25272B',s,n=8)
        seam='DFDDD2'if self.idx==6 else shadow
        self.tube([(x-.011,d*(y+ry),z)for z,x,y,rx,ry,j in rows[1:-3]],.011 if self.idx==6 else .0029,seam,bind,n=4,flat=.002,ref=X)
        if self.idx in (0,2,3,5,7) and self.hem>.92:
            # Muted contrast topstitch along cuff and side pockets.
            self.tube([(.057,.143*d,.818),(.04,.16*d,.855),(.027,.157*d,.868)],.0036,shadow,bind,n=4)
    def shoes(self,d,side):
        self.part('shoe'+side)
        c=self.shoe;edge=tint(c,.75);sole='E1DDCE';bottom='3A3A37'if self.idx not in (1,3,7)else '907353'
        trim=self.accent if self.idx in (0,1,5)else self.top
        if self.idx==2:trim='233958'
        if self.idx==6:trim='F1E6DA'
        s='Foot'+side
        def bind(p):
            x,y,z=p
            return blend(s,'Toe'+side,(x-.105)/.072)
        # Transverse shape of sole and upper, narrow midfoot and rounded toe box.
        h=self.fem
        v=.956 if h else 1.
        y0=d*.104
        base=[(-.075,.029),(-.072,.042),(-.018,.043),(.028,.041),(.082,.047),(.131,.052),(.166,.049),(.193,.023),(.196,.009)]
        def belt(rows,c):
            rings=[]
            for xx,ww,z1,z2,i in rows:
                r=[]
                for j in range(10):
                    t=tau*j/10
                    z=(z1+z2)*.5+spow(sin(t),.52)*(z2-z1)*.5
                    y=y0+ww*spow(cos(t),.65)+d*.023*xx
                    # +x axis ring with normal toward +x.
                    r.append(self.add((xx,y,z),i or c,bind))
                if rings:self.connect(rings[-1],r)
                rings.append(r)
            self.cap(rings[0],True);self.cap(rings[-1])
        def floor(x):return .020*max(0.,(x-.15)/.046)**1.45+.006*max(0.,(-x-.058)/.017)**1.5
        belt([(x*v,w*v,floor(x),floor(x)+.009,None)for x,w in base],bottom)
        belt([(x*v,w*v*1.025,floor(x)+.009,floor(x)+.031-.004*clamp((x-.099)/.09),None)for x,w in base],sole)
        roof=[.097,.109,.118,.112,.086,.071,.066,.058,.054]
        belt([(x*v,w*v*.94,floor(x)+.028,roof[j],edge if j==0 else c)for j,(x,w) in enumerate(base[:-1])],c)
        for turn in [1,-1]:
            self.tube([(-.058,y0+.039*turn,.045),(-.021,y0+.042*turn,.067),(.022,y0+.041*turn,.082),(.05,y0+.042*turn,.074),(.11,y0+.047*turn,.055)],.008 if self.idx!=3 else .004,trim,s,n=5,flat=.0029,ref=Z)
        self.ell((.001,y0,.103),(.057,.042,.015),edge,s,n=10,m=4)
        self.ell((.054,y0,.097),(.05,.024,.008),tint(c,.90),s,n=8,m=3,rot=rot_y(.442))
        self.block((-.074*v,y0,.086),(.008,.023,.044),trim,s)
        for i in range(4):
            x=.029+.017*i
            z=.12-.0081*i
            self.tube([(x+.004,y0-.024,z-.006),(x,y0,z),(x-.003,y0+.024,z-.006)],.0029,'EAE4D4',s,n=4)
    def accessories(self):
        self.part('bag')
        c=self.bag;a=tint(c,.81);dark=tint(c,.66);high=mix(c,'FDF4D9',.15)
        b='Spine';outside=self.bodyfront
        if self.pack:
            h=.357 if self.fem else .420;w=.138 if self.fem else .157
            base=1.412-h
            rows=[(base,-.178,0,.05,w*.86,dark),(base+.026,-.18,0,.077,w*.993,a),(base+.068,-.184,0,.082,w,c),(base+h*.68,-.176,0,.072,w,c),(1.374,-.171,0,.065,w*.882,c),(1.397,-.165,0,.057,w*.693,high),(1.409,-.164,0,.041,w*.47,a)]
            self.loft(rows,c,b,n=14,k=.627)
            self.loft([(base+.044,-.254,0,.025,w*.70,a),(base+.06,-.258,0,.038,w*.789,c),(base+.158,-.254,0,.035,w*.773,c),(base+.173,-.25,0,.027,w*.74,a)],c,b,n=12,k=.59)
            self.tube([(-.280,-.1,base+.158),(-.292,0,base+.158),(-.28,.1,base+.158)],.0037,dark,b,n=4)
            self.tube([(-.159,-.042,1.389),(-.172,-.035,1.445),(-.177,0,1.45),(-.172,.035,1.445),(-.159,.042,1.389)],.008,c,b,n=6)
            self.block((-.252,0,1.318),(.009,.053,.035),self.accent,b)
            self.block((-.258,0,1.32),(.004,.036,.007),self.under,b)
            for d in [-1,1]:
                # Variable-width padded straps with buckles.
                p=[(-.176,.092*d,base+.058),(-.100,.157*d,1.18),(-.025,.166*d,1.2),
                    (.063,.146*d,1.226),(outside(1.297,d*.128,.009),.128*d,1.297),(outside(1.368,d*.123,.012),.123*d,1.368),
                    (.076,.115*d,1.427),(.035,.118*d,1.449),(-.014,.123*d,1.46),(-.074,.119*d,1.448),
                    (-.119,.116*d,1.431),(-.157,.108*d,1.368)]
                self.tube(p,[.014,.013,.014,.016,.022,.024,.026,.024,.025,.024,.023,.019],a,b,n=6,flat=.007,ref=Z)
                self.block((outside(1.27,d*.133,.016),.133*d,1.27),(.015,.041,.014),'363A3D',b,rot_z(d*.41))
                self.tube([(-.211,d*(w*.98),base+.119),(-.208,d*w,1.284),(-.208,d*w*.873,1.368),(-.203,d*w*.68,1.399),(-.2,d*w*.30,1.409)],.0033,dark,b,n=4)
                self.block((-.213,d*w,1.292),(.009,.013,.036),'A7A894',b)
        else:
            # Cross-body bag on the left back hip, away from the swinging hand.
            fg=[]
            for i in range(10):
                t=i/9.
                z=1.441-.373*t;y=-.112+.263*t
                fg.append((outside(z,y,.01),y,z))
            p=[(-.182,.086,.992),(-.139,.139,1.037),(-.050,.17,1.063),(.031,.168,1.081)]+list(reversed(fg))+[(.037,-.116,1.453),(-.048,-.116,1.45),(-.114,-.118,1.412),(-.145,-.087,1.339),(-.139,-.019,1.225),(-.144,.072,1.116),(-.159,.117,1.038)]
            self.tube(p,.013 if self.idx!=5 else .017,dark,b,n=6,flat=.004,ref=Z)
            self.loft([(.781,-.164,.106,.032,.077,a),(.798,-.17,.106,.043,.096,c),(.955,-.158,.106,.054,.107,c),(1.036,-.158,.106,.044,.101,a)],c,b,n=12,k=.54)
            self.loft([(.931,-.201,.106,.022,.091,a),(.947,-.206,.106,.020,.103,c),(1.032,-.188,.106,.028,.105,c)],c,b,n=12,k=.56)
            self.block((-.224,.106,.936),(.008,.035,.042),'D9B36C',b)
            if self.idx==5:
                self.block((-.209,.106,.855),(.01,.074,.045),self.top,b)
