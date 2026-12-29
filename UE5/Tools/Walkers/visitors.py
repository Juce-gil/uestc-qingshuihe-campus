"""Two original seated cycles sharing the pedestrian skeleton. Metric endpoints and locked feet."""
from pathlib import Path
import sys
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder));sys.dont_write_bytecode=True
from author import *
import bpy
GRIP=vec(.048,-.220,.768)
def dishpose(t):
    a=t*tau
    g=(.5-.5*cos(a))**2
    base=from_to(BONES['HandR']['tail']-origin('HandR'),unit(vec(.123,.088,.003)))
    r=rot_z(2.37*g)@rot_y(-.096*g)@base
    # Pivot the wrist above the tray and bring the spoon back to the lips.
    p=vec(.451-.149*g,-.069+.023*g-.038*sin(pi*g),.947+.244*g+.021*sin(pi*g))
    return r,p-r@GRIP

class Seated(Person):
    def __init__(self,i,meal):
        self.dining=meal
        super().__init__(i)
    def arms(self,d,side):
        self.book=False
        super().arms(d,side)
    def accessories(self):
        b='HandR' if self.dining else 'HandL'
        a0=len(self.p)
        if self.dining:
            self.part('spoon')
            a=vec(.451,-.069,.947)
            dir=unit(vec(.109,.043,-.010))
            # The flared spoon bowl is in the same weighted mesh as the palm.
            self.tube([a+dir*x for x in [-.058,-.05,.01,.065,.103]],[.004,.006,.004,.003,.004],'C9D6D9',b,8,flat=[.0025]*5,ref=Z,caps=True)
            self.ell(a+dir*.12, (.026,.0175,.0055),'CCD7D8',b,14,6,rot_z(.379))
            self.ell(a+dir*.12+Z*.004, (.021,.014,.0035),'9DADB1',b,14,5,rot_z(.379))
        else:
            self.part('paperback')
            # Narrow paperback, two angled page blocks, gilt rule, print and ribbon.
            color=['72392D','31544D','32495C','734336','936135','604053','275953','334051'][self.idx]
            origin0=vec(.520,.017,.941)
            r=rot_y(-.89)@rot_z(-.025)
            for sign in [-1,1]:
                o=r@rot_x(sign*.14)
                def slab(ax,y,z,sz,c):
                    self.block(origin0+o@vec(ax,sign*y,z),sz,c,b,o)
                slab(0,.056,-.008,(.171,.113,.006),color)
                slab(0,.056,0,(.164,.106,.012),'FCEDCF')
                slab(.063,.056,.0067,(.006,.080,.0012),'8C5A36')
                for j in range(10):
                    w=.047+((j*7+self.idx*2+sign)%6)*.006
                    slab(.045-j*.009,.056-(.076-w)*.5,.0067,(.0023,w,.0013),'84817A')
                slab(-.065,.056,.0067,(.003,.014,.0012),'928979')
            self.block(origin0+r@vec(0,0,-.002),(.173,.009,.015),color,b,r)
            self.block(origin0+r@vec(-.069,-.008,.009),(.057,.006,.0018),'B2422B',b,r)
        # Invert one hand pose so the object stays attached throughout the cycle.
        orient,offset=sitting(0.,self.dining)[b]
        for j in range(a0,len(self.p)):
            self.p[j]=tuple(orient.T@(vec(*self.p[j])-offset))
def sitting(t,meal):
    M=rest()
    def set(n,rot,head=None):
        pr=BONES[n]['parent']
        if head is None:head=apply(M,pr,origin(n))
        M[n]=(rot,head-rot@origin(n))
    def chain(top,mid,last,target,pole):
        start=apply(M,BONES[top]['parent'],origin(top))
        r=target-start;dn=np.linalg.norm(r);u=r/dn
        aa,bb=length(top),length(mid)
        assert abs(aa-bb)<dn<aa+bb,(top,target,dn)
        along=(dn*dn+aa*aa-bb*bb)/(2*dn)
        bend=sqrt(max(0.,aa*aa-along*along))
        joint=start+u*along+bend*unit(pole-u*np.dot(u,pole))
        set(top,from_to(origin(mid)-origin(top),joint-start),start)
        set(mid,from_to(origin(last)-origin(mid),target-joint),joint)
    angle=t*tau
    reach=(.5-.5*cos(angle))**2
    z=.595 if meal else .645
    tilt=(.105 if meal else .16)+.028*sin(angle+.3)
    nod=.066*sin(angle+.66)+.042*sin(2*angle)
    set('Pelvis',rot_y(.037),vec(0.,0.,z))
    set('Spine',compose(.009*sin(angle),tilt,.041*sin(angle+.42)))
    set('Neck',compose(.018*sin(angle),tilt+.114+nod*.41,.12*sin(angle-.35)))
    set('Head',compose(-.014*sin(angle),tilt+(.18 if meal else .275)+nod,(.29 if meal else .121)*sin(angle-.19)))
    set('Hair',compose(-.018*sin(angle),.105+nod*.38,.087*sin(angle-.26)))
    for d,name in [(1,'L'),(-1,'R')]:
        ankle=vec(.381+.049*d,d*.141,.088)
        chain('Thigh'+name,'Shin'+name,'Foot'+name,ankle,vec(1.,.041*d,0.))
        set('Foot'+name,rot_z(.087*d),ankle);set('Toe'+name,rot_z(.087*d))
        wrist_z=.892 if meal else .851
        if d<0 and meal:
            right,translation=dishpose(t)
            pos=right@origin('HandR')+translation
        elif d<0:
            pos=vec(.362+.012*sin(2*angle),-.169+.018*sin(angle),wrist_z+.016+.047*reach)
            handDir=unit(vec(.14,.097+.025*cos(2*angle),-.014+.023*reach))
        else:
            pos=vec(.389+.016*cos(angle),.163+.019*sin(angle),wrist_z+.007*sin(angle)) if meal else vec(.386+.004*cos(angle),.175+.008*sin(angle),wrist_z+.004*sin(angle))
            handDir=unit(vec(.142,-.074-.013*sin(angle),-.007))
        chain('UpperArm'+name,'Forearm'+name,'Hand'+name,pos,vec(-.13,.23*d,-1.))
        set('Hand'+name,right if d<0 and meal else from_to(BONES['Hand'+name]['tail']-origin('Hand'+name),handDir),pos)
    return M
def read_pose(t):return sitting(t,False)
def meal_pose(t):return sitting(t,True)
def new_clips(cog,sc):
    return [(action(cog,name,num,fn,sc),num,fn) for name,num,fn in [('AS_Read',144,read_pose),('AS_Meal',156,meal_pose)]]
def build():
    files=[Seated(i,meal)for meal in [False,True] for i in range(8)]
    keys=[prefix+'%02d'%(i+1)for prefix in ['SK_Seated','SK_Diner']for i in range(8)]
    s=fresh();s.unit_settings.scale_length=.01
    rig=rig_unit(100.);meshes=[]
    for n,f in enumerate(files):
        key=keys[n]
        ob=skin(f,f.P*100.,key)
        bind(rig,ob,f);meshes.append(ob)
        bpy.context.view_layer.update()
        export_fbx(folder/(key+'.fbx'),[rig,ob],False)
    clips=new_clips(rig,100.)
    errors=test(rig,meshes[0],files[0],clips,100.)
    print('SEATED_SKIN_ERROR',errors,flush=True)
    archive={'meshes':keys,'clips':[],'pose_m_error':errors,'axis':'+X','fps':30}
    for a,n,fn in clips:
        rig.animation_data.action=a
        rig.animation_data.action_slot=a.slots[0]
        s.frame_end=n+1
        s.frame_set(1);bpy.context.view_layer.update()
        export_fbx(folder/(a.name+'.fbx'),[rig],True)
        archive['clips'].append(dict(name=a.name,duration=n/30.,frames=n+1))
    s=fresh();s.name='秋日 · 阅览与用餐';studio(s)
    for i,g in enumerate(files):
        group=bpy.data.collections.new('%02d · %s'%(i+1,g.label));s.collection.children.link(group)
        rig=rig_unit(1.,group);rig.name=('SeatRig%02d' if i<8 else 'MealRig%02d')%(i%8+1)
        o=skin(g,coll=group);o.name=keys[i]
        bind(rig,o,g);rig['label']=g.label
        if i==0:clips=new_clips(rig,1.)
        rig.animation_data_create();a=clips[i//8][0];rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0]
        rig.location.y=(i%8-3.5)*.79;rig.location.x=(i//8)*1.7
    s.frame_end=144;s.frame_set(1)
    view(s,1800,640,(.18,0,.734),dir=(9,2.3,1.12),span=6.5)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'CampusSeated.blend'),compress=True)
    (folder/'Seated.json').write_text(json.dumps(archive,ensure_ascii=False,indent=2),'utf8')
if __name__=='__main__':build()
