"""Foot-target and upper-body solve for a looped collegiate walk.
Bone transforms convert authored vertex positions directly to pose space.
"""
from figure import *
def mixset(x,a,b):return clamp((x-a)/(b-a))
def smooth(t):
    t=clamp(t)
    return t*t*(3.-2*t)
def herm(x,a,b,u,v,du,dv):
    t=clamp((x-a)/(b-a))
    return ((2*t**3-3*t**2+1)*u+(-2*t**3+3*t**2)*v+
          (t**3-2*t**2+t)*du*(b-a)+(t**3-t**2)*dv*(b-a))
def piecewise(x,rows):
    for left,right in zip(rows,rows[1:]):
        if x<=right[0]:
            a,v,d=left;b,w,t=right
            return herm(x,a,b,v,w,d,t)
    return rows[-1][1]
def anchor(t):
    # Slightly shorter double support and moderate calf rise.
    p=.309-STRIDE*t
    if t<=.078:
        a=radians(-11.)*(1.-smooth(t/.078))
        heel=-.063
        return np.array([p+heel*(1.-cos(a))+.088*sin(a),heel*sin(a)+.088*cos(a),a,a])
    if t<=.418:
        return np.array([p,.088,0.,0.])
    # Pivot at the last metatarsal. Forefoot remains grounded until toe release.
    a=radians(47.)*smooth((t-.418)/.196)
    flat=.143
    return np.array([p+flat*(1.-cos(a))+.046*sin(a),.042+.046*cos(a)+flat*sin(a),a,0.])
def foot_at(t):
    t=t%1.
    if t<.58:return anchor(t)
    a=.58
    x0,h0,p0,b0=anchor(a)
    vx,vh,vp,vb=(anchor(a+.0001)-anchor(a-.0001))/.0002
    x1,h1,p1,b1=anchor(0.)
    x=piecewise(t,[(a,x0,vx),(.615,-.34,.01),(.75,-.030,3.25),(.85,.239,1.84),(.94,.342,.0),(1.,x1,-STRIDE)])
    h=piecewise(t,[(a,h0,vh),(.635,.254,.0),(.716,.191,-1.),(.83,.133,-.26),(.932,.119,-.21),(1.,h1,0)])
    p=piecewise(t,[(a,p0,vp),(.628,radians(52),0.),(.785,radians(7.),-3.9),(.91,radians(-13),0.),(1.,p1,0)])
    b=piecewise(t,[(a,b0,0.),(.625,radians(22.),6.7),(.697,radians(31.),-2.7),(.785,radians(7.),-3.9),(.91,radians(-13),0.),(1.,b1,0)])
    return np.array([x,h,p,b])
def rest():return {k:(np.eye(3),np.zeros(3))for k in BONES}
def origin(n):return BONES[n]['head']
def length(n):return np.linalg.norm(BONES[n]['tail']-origin(n))
def posed_joint(M,n):
    r,p=M[n]
    return r@origin(n)+p
def apply(M,n,point):
    r,p=M[n]
    return r@point+p
def pose(t,style=0):
    M=rest()
    def set(n,rot,head=None):
        pr=BONES[n]['parent']
        if head is None:head=apply(M,pr,origin(n))
        M[n]=(rot,head-rot@origin(n))
    # Shift weight towards the supporting foot and counter-rotate chest and hips.
    u=(t%1.)*tau
    pel=vec(.0018*cos(2*u+.6),.026*sin(u-.23),.881-.014*cos(2*u-.47))
    hipRot=compose(-.041*sin(u-.47),.012+.012*sin(2*u),-.078*cos(u-.06))
    set('Pelvis',hipRot,pel)
    trunkRot=compose(.032*sin(u-.08),.068+.014*sin(2*u-.63),.090*cos(u-.19))
    set('Spine',trunkRot)
    set('Neck',compose(.017*sin(u),.057+.012*sin(2*u-.88),.039*cos(u)))
    set('Head',compose(.011*sin(u+.15),.028+.014*sin(2*u-1.18),-.024*sin(u+.4)))
    set('Hair',compose(.073*sin(u-.3),.036+.082*sin(2*u-.42),-.021*cos(u)))
    for d,s in [(1,'L'),(-1,'R')]:
        # Uneven, slightly flexed arm swing. The elbow suppresses a pendulum silhouette.
        a=cos(u-.22)*d
        shoulder=compose(d*(.041+.014*sin(2*u)),.056+.224*a,.046*cos(u-.24))
        forearm=compose(.009*d,-.093+.254*a-.045*d*sin(u-.34),-.063*d+.016*cos(u))
        hand=compose(.011*d,-.043+.197*a-.028*d*sin(u-.4),-.136*d+.045*sin(u))
        set('UpperArm'+s,shoulder)
        set('Forearm'+s,forearm)
        set('Hand'+s,hand)
        # Two-link leg IK, forward knee pole. Pose transforms are per bone and remove twist.
        tf=(t+(0. if d>0 else .5))%1.
        x,z,p,b=foot_at(tf)
        ankle=vec(x,d*(.101+.014*sin(pi*clamp((tf-.58)/.42))-.008*sin(tau*tf+.3)),z)
        thigh,shin,foot='Thigh'+s,'Shin'+s,'Foot'+s
        hip=apply(M,'Pelvis',origin(thigh))
        r=ankle-hip;dn=np.linalg.norm(r);q=r/dn
        l1,l2=length(thigh),length(shin)
        if dn>l1+l2+1.e-7:raise ValueError((tf,round(dn,5),round(l1+l2,5)))
        along=(dn**2+l1**2-l2**2)/(2.*dn)
        ridge=sqrt(max(0.,l1*l1-along*along))
        pole=vec(1.,d*.093,0.)
        knee=hip+q*along+ridge*unit(pole-q*np.dot(pole,q))
        set(thigh,from_to(origin(shin)-origin(thigh),knee-hip),hip)
        set(shin,from_to(origin(foot)-origin(shin),ankle-knee),knee)
        footYaw=rot_z(.033*d)
        set(foot,footYaw@rot_y(p),ankle)
        set('Toe'+s,footYaw@rot_y(b))
    return M
def idle(t):
    a=(t%1.)*tau
    M=rest()
    def set(n,rot):
        pr=BONES[n]['parent']
        head=apply(M,pr,origin(n))
        M[n]=(rot,head-rot@origin(n))
    set('Spine',compose(.011*sin(a),.012+.012*sin(2*a-.41),.021*sin(a+.31)))
    set('Neck',compose(-.007*sin(a),.021+.012*sin(2*a-.59),.015*sin(a+.03)))
    set('Head',compose(-.018*sin(a-.1),.011+.025*sin(2*a+.62),.138*sin(a-.31)-.027))
    set('Hair',compose(-.021*sin(a-.13),.015*sin(2*a+.56),.064*sin(a-.46)))
    for d,s in [(1,'L'),(-1,'R')]:
        set('UpperArm'+s,compose(d*.031,.025+.011*d*sin(a),.0))
        set('Forearm'+s,compose(d*.0,-.031-.034*d*sin(a),-.02*d))
        set('Hand'+s,compose(.002*d,.004+.009*d*cos(a),-.08*d))
    return M
def weight_matrix(g):
    arr=np.zeros((len(g.p),len(BONES)),dtype='f8')
    names=list(BONES)
    for i,w in enumerate(g.w):
        for n,f in w:arr[i,names.index(n)]=f
    assert abs(arr.sum(1)-1).max()<.0001
    return arr
def deform(g,M):
    w=getattr(g,'weights',None)
    if w is None:g.weights=w=weight_matrix(g)
    xyz=np.zeros_like(g.P)
    for idx,name in enumerate(BONES):
        r,o=M[name];s=w[:,idx]>1.e-7
        xyz[s]+=(g.P[s]@r.T+o)*w[s,idx,None]
    return xyz
def normals(P,F):
    a,b,c=P[F[:,0]],P[F[:,1]],P[F[:,2]]
    n=np.cross(b-a,c-a)
    ln=np.linalg.norm(n,axis=1)
    if np.min(ln)<1.e-12:
        raise ValueError('Degenerate face '+str((ln<1.e-12).nonzero()))
    fn=n/ln[:,None]
    q=np.zeros_like(P)
    # Corner-angle weighting keeps small cap facets from biasing the result.
    for i,pt,v,w in [(0,a,b,c),(1,b,c,a),(2,c,a,b)]:
        k=np.arctan2(ln,np.sum((v-pt)*(w-pt),axis=1))
        np.add.at(q,F[:,i],fn*k[:,None])
    ll=np.linalg.norm(q,axis=1)
    assert np.min(ll)>1e-6
    return q/ll[:,None]
if __name__=='__main__':
    for i in range(8):
        g=Person(i);g.N=normals(g.P,g.F)
        low=[];high=[];fslip=[]
        for j in range(64):
            t=j/64
            ps=pose(t);v=deform(g,ps)
            low.append(v[:,2].min());high.append(v[:,2].max())
            if i==0 and j%4==0:print(j,np.round(foot_at(t),4).tolist(),'ankle/knee',np.round(posed_joint(ps,'ShinL'),4).tolist(),round(low[-1],5))
        print(i,round(min(low),5),round(max(low),5),round(max(high),5))
