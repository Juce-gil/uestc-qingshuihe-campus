"""Procedural surfaces for Qing Campus. All material functions are stored in UE assets.
No source photo is projected onto the scene. Position-based detail is in metres.
"""
import unreal as u
from math import pi
G=u.MaterialEditingLibrary
MP=u.MaterialProperty
AL=u.EditorAssetLibrary
A=u.AssetToolsHelpers.get_asset_tools()
DIR='/Game/Qing/Surfaces'

NOISE=r"""
struct QingField {
    float Hash(float2 q) {
        float3 r=frac(q.xyx*float3(.1031,.1030,.0973));
        r+=dot(r,r.yzx+33.33);
        return frac((r.x+r.y)*r.z);
    }
    float Field(float2 q) {
        float2 j=floor(q),p=frac(q);
        p=p*p*(3.-2.*p);
        return lerp(lerp(Hash(j),Hash(j+float2(1,0)),p.x),
                    lerp(Hash(j+float2(0,1)),Hash(j+1.),p.x),p.y);
    }
};
QingField n;
float3 pt=QPos.xyz*.01;
float2 q=pt.xy+pt.zz*float2(.736,.459);
float3 v=saturate(QCol.rgb);
float3 paint=pow(max(.0001,v),1.42);
"""
GROUNDS=NOISE+r"""
float inFocus=1.-smoothstep(.024,.23,max(length(ddx(q)),length(ddy(q))));
float broad=.51*n.Field(.26*q)+.32*n.Field(.91*q)+.17*n.Field(3.7*q);
float grit=(n.Field(q*70.)-.5)*inFocus;
float grass=smoothstep(.02,.10,v.g-v.r)*step(v.b,v.g);
float fine=n.Field(27.*q+float2(5.11,0.))-.5;
float tone=(.59+.72*broad)+grit*.52+fine*(.31+.24*grass)*inFocus;
float3 lawn=paint*float3(.514,.589,.338)*tone*(.83+.29*n.Field(q*.22));
lawn+=float3(.054,.034,.005)*pow(saturate(2.*broad-.4),2.);

float2 off=pt.xy-float2(-133.8973,404.445);
float2 gardens=float2(dot(off,float2(.594,-.804)),dot(off,float2(.804,.594)));
float edge=1.-smoothstep(43.,60.,abs(gardens.y));
float zoned=edge*(1.-smoothstep(66.,104.,abs(gardens.x-20.)));
float worn=n.Field(q*.452)+.15*(n.Field(q*4.63)-.5);
float gauze=.91+.18*n.Field(q*3.41)+.13*n.Field(q*12.52)+grit*.31;
float3 autumn=lerp(float3(.727,.67,.391),float3(1.01,.857,.39),smoothstep(.25,.887,worn));
lawn=lerp(lawn,lawn*autumn*gauze,zoned*.81);
return lerp(paint*(.85+.18*broad+grit*.35),lawn,grass);

"""
ROADS=NOISE+r"""
float d=max(length(ddx(q)),length(ddy(q)));
float broad=.53*n.Field(.49*q)+.30*n.Field(q*1.81)+.17*n.Field(q*4.);
float grit=(n.Field(q*73.)-.5)*(1.-smoothstep(.015,.105,d));
float stone=smoothstep(.54,.79,v.r);
float sub=.86+.2*broad+.49*grit+.09*n.Field(q*17.);
float2 uv=float2(dot(pt.xy,float2(-.81,-.586)),dot(pt.xy,float2(.586,-.81)))*float2(.73,1.23);
float2 l=abs(frac(uv)-.5);
float seams=smoothstep(.487,.499,max(l.x,l.y))*(1.-smoothstep(.018,.179,d));
float tile=.927+.144*n.Hash(floor(uv))-.38*seams;
float chip=grit*(1.-smoothstep(.006,.032,d));
float3 bitumen=paint*float3(.679,.536,.391)*(.854+.253*broad+.32*chip);

float2 delta=pt.xy-float2(-133.8973,404.445);
float2 f=float2(dot(delta,float2(.594,-.804)),dot(delta,float2(.804,.594)))+float2(0.,.201);
float zone=(1.-smoothstep(4.08,4.24,abs(f.y)))*(1.-smoothstep(78.,109.,abs(f.x-19.)));
float trails=abs(abs(f.y)-2.056);
float stain=.72+.37*n.Field(f*float2(.061,1.54))+.104*n.Field(f*float2(4.13,9.29));
float edge=smoothstep(2.89,4.32,abs(f.y));
float grain=.94+.12*n.Field(q*29.)+.087*(n.Field(q*7.61)-.45);
float scuff=1.-.081*(1.-smoothstep(.041,.336,trails));
bitumen*=lerp(float3(1.,1.,1.),float3(.992,.98,.954)*scuff*stain*grain+edge*float3(.054,-.012,-.098),zone);
float3 paving=paint*float3(.938,.905,.848)*tile;
return lerp(bitumen,paving,stone)*sub;

"""
TREE=NOISE+r"""
float crown=step(1.36,pt.z)*max(step(v.r*1.025,v.g),step(v.b*1.77,v.g)*step(v.r*.44,v.g));
float pix=max(length(ddx(pt)),length(ddy(pt)));
float3 colour=paint;
[branch] if(crown>.5){
  float mottled=.55*n.Field(3.57*q)+.32*n.Field(9.*q)+.13*n.Field(23.*q);
  float gold=smoothstep(.82,1.16,v.r/max(.028,v.g));
  float3 leafCol=paint*lerp(float3(.662,.829,.542),float3(1.21,.994,.52),gold);
  colour=leafCol*(.41+1.16*mottled);
}else{
float chalk=smoothstep(.575,.8,v.r);
float closeUp=1.-smoothstep(.010,.047,pix);
float2 along=float2(dot(pt.xy,float2( .818,.575)),dot(pt.xy,float2(-.575,.818)));
float knots=n.Field(q*float2(5.2,4.7));
float splinter=n.Field(q*float2(18.3,24.7))-.5;
float2 grainUV=along*35.+float2(knots*.84,splinter*.55)+pt.zz*float2(.72,-1.09);
float fibre=.59*n.Field(grainUV)+.41*n.Field(grainUV*2.21+pt.zz*float2(-4.7,2.5));
float split=1.-smoothstep(.15,.39,fibre+.12*splinter);
float highlight=smoothstep(.48,.77,fibre-.12*splinter);
float broken=.91+.16*knots+.27*splinter-.53*split+.28*highlight;
float detail=(n.Hash(floor(q*138.+knots))-.5)*(1.-smoothstep(.0025,.009,pix));
float ridge=lerp(.84+.30*knots,broken+.33*detail,closeUp);
ridge=lerp(ridge,lerp(1.,ridge,.60),chalk);
float baseShade=lerp(.58+.18*knots,1.,smoothstep(.016,.29,pt.z));

float2 seen=.37*along+pt.zz*float2(.026,.016);
float grooves=.53*n.Field(61.*seen+knots)+.47*n.Field(111.*seen+splinter*.45);
float seam=smoothstep(.6,.87,grooves);
float streak=.94+.18*n.Field(seen*79.)-.46*seam;
ridge*=lerp(1.,streak,closeUp);
float3 bark=paint*lerp(float3(.855,.791,.665),float3(1.,.992,.91),chalk)*ridge;
colour=bark*baseShade;
}
return colour;
"""
TREE_MASK=NOISE+r"""
float crown=step(1.36,pt.z)*max(step(v.r*1.025,v.g),step(v.b*1.77,v.g)*step(v.r*.44,v.g));
float2 p1=pt.xz+pt.yy*float2(.264,.84);
float r=.36*n.Field(7.*q)+.31*n.Field(9.1*p1)+.33*n.Field(q*23.);
float farAway=.297*smoothstep(5400.,13900.,QDistance)+.591*smoothstep(14800.,27000.,QDistance);
return lerp(1.,smoothstep(.469,.559,r)+farAway,crown);
"""
WALL=NOISE+r"""
float glass=step(v.r*1.05,v.b)*step(.14,v.r)*step(v.r,.91);
float flecks=(n.Field(5.1*q)-.5)*.044+(n.Field(26.*q)-.5)*.077;
float z=pt.z+.002;
float horizontal=abs(frac(z/.62)-.5);
float joint=(1.-smoothstep(.003,.018,horizontal))*smoothstep(.2,.027,fwidth(z));
float3 normalSurf=normalize(cross(ddx(pt.xyz),ddy(pt.xyz)));
float2 cut=abs(normalSurf.x)>abs(normalSurf.y)?pt.yz:pt.xz;
float sideJoint=1.-smoothstep(.001,.011,abs(frac(cut.x/1.18)-.5));
sideJoint*=1.-smoothstep(.027,.184,fwidth(cut.x));
float slabVariation=(n.Hash(floor(cut*float2(.84746,1.6129)+.5))-.5)*.046;
float3 stone=paint*float3(1.03,.995,.957)*(.98+flecks-.087*joint-.081*sideJoint+slabVariation);
float roof=smoothstep(.91,.995,abs(normalSurf.z))*smoothstep(5.7,10.5,pt.z);
float2 gridRoof=abs(frac(pt.xy*float2(.238,.374))-.5);
float rib=smoothstep(.477,.5,max(gridRoof.x,gridRoof.y))*(1.-smoothstep(.12,.94,max(length(ddx(pt.xy)),length(ddy(pt.xy)))));
float dust=n.Field(pt.xy*.087)*.55+n.Field(pt.xy*.76)*.45;
float3 roofColor=paint*float3(.735,.776,.817)*(.79+.275*dust-.24*rib);
stone=lerp(stone,roofColor,roof);
float3 pane=paint*float3(.46,.59,.71)*(.84+.28*n.Field(q*float2(.2,.06)));
float ribbon=1.-smoothstep(.018,.16,abs(frac(z*.33+.11)-.34));
pane+=float3(.024,.048,.082)*smoothstep(.7,7.,z)*(.22+.26*dot(abs(normalSurf.xy),float2(.54,.31))+.42*ribbon);
return lerp(stone,pane,glass);
""".replace('smoothstep(.2,.027,fwidth(z))','(1.-smoothstep(.027,.2,fwidth(z)))')
ROOM=NOISE+r"""
float timber=smoothstep(.075,.17,v.r-v.b)*smoothstep(.3,.58,v.r);
float strip=.855+.29*n.Field(float2(dot(q,float2(1.41,2.7)),pt.z*73.));
float3 wood=paint*float3(.86,.74,.60)*strip;
float3 N=normalize(cross(ddx(pt.xyz),ddy(pt.xyz)));
float floorFace=smoothstep(.88,.986,abs(N.z))*step(.48,min(v.r,v.b))*(1.-step(.94,v.r));
float2 uv=pt.xy*1.12;
float2 grid=abs(frac(uv)-.5);
float grout=smoothstep(.489,.499,max(grid.x,grid.y))*(1.-smoothstep(.024,.145,length(fwidth(uv))));
float marble=.45*n.Field(pt.xy*2.4)+.55*n.Field(pt.xy*9.8);
float tone=1.+floorFace*((n.Hash(floor(uv))-.5)*.068+(marble-.5)*.082-grout*.28);
return lerp(paint*float3(1.015,.988,.942)*tone,wood,timber);
"""
LAKE=r"""
float3 v=QCol.rgb;
float2 m=QPos.xy*.01;
float a=sin(.365*m.x+.082*m.y+QSecond*.25)+cos(.31*m.y+.124*m.x+QSecond*.13);
float lit=.78+.08*a;
return float3(.009,.047,.055)*lit + pow(max(.0001,v),2.2)*.047;
"""
WAVE=r"""
float2 p=QPos.xy*.01;
float t=QSecond;
float2 turn=sin(float2(dot(p,float2(.452,.319))-.24*t,dot(p,float2(.163,-.691))+.17*t));
float2 gust=cos(float2(dot(p,float2(-.816,.588))+.49*t,dot(p,float2(.839,.306))-.28*t));
float2 bend=p+.365*turn+.128*gust;
float2 cap=bend+.047*sin(float2(dot(bend,float2(2.86,1.05))+.46*t,dot(bend,float2(-.94,2.11))-.39*t));
float3 a=float3(dot(bend,float2(2.78,1.71))+1.27*t,dot(bend,float2(-1.16,4.03))-.86*t,dot(bend,float2(5.19,-.87))+.97*t);
float3 b=float3(dot(cap,float2(4.18,8.73))-.98*t,dot(cap,float2(-8.38,3.29))+1.04*t,dot(cap,float2(5.43,-13.24))-1.28*t);
float3 c=float3(dot(cap,float2(23.48,16.87))+.74*t,dot(cap,float2(-11.53,26.11))-1.69*t,dot(cap,float2(28.37,-24.18))-.93*t);
a=sin(a)*(1.-smoothstep(1.15,3.45,fwidth(a)));
b=cos(b)*(1.-smoothstep(1.08,3.31,fwidth(b)));
c=sin(c)*(1.-smoothstep(1.03,3.18,fwidth(c)));
float2 swell=float2(dot(a,float3(.0031,-.0018,.0022)),dot(a,float3(.0020,.0043,-.0009)));
float2 chop=float2(dot(b,float3(.0019,-.0038,.0021)),dot(b,float3(.0053,.0021,-.0049)));
float2 tips=float2(dot(c,float3(.0024,-.0017,.0023)),dot(c,float3(.0023,.0035,-.0024)));
float gustAmp=.97+.19*gust.x+.12*turn.y;
float2 tinyWake=0.;
if(all(abs(p-float2(122.,436.))<float2(16.,20.))){
    float2 centers[6]={float2(110,429),float2(115,433.6),float2(113,434.4),float2(123,419.6),float2(135,453.7),float2(129,442.2)};
    [unroll] for(int it=0;it<6;it++){
        float2 d=p-centers[it];
        float r=length(d);
        float theta=atan2(d.y,d.x);
        float w=r+.029*sin(theta*3.+t*.63+it)+.012*sin(theta*7.-t*1.14);
        float weight=(1.-smoothstep(.38,1.334,r))*smoothstep(.119,.238,r);
        float rings=.018*sin(w*29.-t*3.06)+.007*cos(w*48.-t*3.96);
        tinyWake+=d/max(r,.014)*weight*rings;
    }
}
return normalize(float3(swell+(chop+tips)*gustAmp+tinyWake,1.));
"""
ROOM_LIGHT=r"""
float3 p=QCol.rgb;
float skylight=step(.545,p.r)*step(.735,p.b)*step(p.r+.029,p.b);
float led=step(.907,min(p.g,p.r))*step(.785,p.b);
float3 c=pow(max(.0001,p),1.63);
return c*(.188+skylight*.64+led*.39);
"""
NIGHT_LIGHT=NOISE+r"""
float glass=step(v.r*1.05,v.b)*step(.14,v.r)*step(v.r,.91);
float stone=step(v.b*.995,v.r)*step(.41,v.r)*smoothstep(-.02,.62,pt.z);
float floorIndex=floor((pt.z+1.83)/3.9);
float2 panels=floor((pt.xy+float2(.57,.32))/3.2)+floorIndex*float2(1,71);
float random=n.Hash(panels);
float3 fromRooms=lerp(float3(1.,.756,.425),float3(.45,.84,1.),smoothstep(.955,1.,random));
float3 light=fromRooms*glass*step(.957,random)*.063;
float d=length(pt.xy-float2(-289.18,451.1));
float x=dot(pt.xy-float2(-289.18,451.1),float2(-.81,-.586));
float front=dot(pt.xy-float2(-289.18,451.1),float2(.586,-.81));
float litPiers=.5+.5*cos((abs(x)-3.41)*1.829);
float cornice=.65*exp(-abs(pt.z-11.81)*.37)+.49*exp(-abs(pt.z-27.87)*.68)+.36*exp(-abs(pt.z-31.3)*1.2);
float spot=.088+.38*pow(saturate(litPiers),3.)*exp(-abs(pt.z-12.6)*.158)+cornice;
float3 wash=paint*float3(1.,.647,.231)*stone;
float3 base=paint*float3(.059,.078,.139);
float plaza=smoothstep(9.,26.,front);
float main=(1.-smoothstep(88.,108.,d));
float lake=1.-smoothstep(76.,122.,length(pt.xy-float2(-164.99,34.46)));
light+=wash*((1.-.96*plaza)*spot*main+.37*lake+.016);
float courtThird=(1.-smoothstep(42.5,44.4,abs(x)))*smoothstep(6.,13.,front)*(1.-smoothstep(76.,84.,front));
float paving=courtThird*(1.-smoothstep(.013,.044,abs(pt.z-.237)));
[branch] if(paving>.001){
  float2 course=float2(x,front-3.)/4.13;
  float tile=.95+.105*n.Hash(floor(course));
  float grain=.89+.22*n.Field(pt.xy*.72);
  float nearLobby=exp(-max(0.,front-15.)*.036);
  float litOnAxis=.63+.37*exp(-abs(x)*.065);
  float spill=(.021+.091*nearLobby)*litOnAxis;
  float3 diffuseLight=paint*float3(.084,.061,.048)+paint*float3(1.,.544,.146)*spill;
  base=lerp(base,diffuseLight*tile*grain,paving);
}
return light+base;
"""
def props(o,**kw):
    for name,x in kw.items():
        o.set_editor_property(name,x)
    return o
def node(m,typ,x,y):
    return G.create_material_expression(m,getattr(u,'MaterialExpression'+typ),x,y)
def connect(a,b,name):
    if not G.connect_material_expressions(a,'',b,name):
        raise RuntimeError('Could not connect input '+name)
def bind(n,key):
    if not G.connect_material_property(n,'',getattr(MP,'MP_'+key)):
        raise RuntimeError('Could not connect '+key)
def scalar(m,value,y):
    return props(node(m,'Constant',-300,y),r=float(value))
def times(m,a,value,y):
    k=props(node(m,'Multiply',-280,y),const_b=float(value))
    connect(a,k,'A')
    return k
def shader(m,description,code,items,pos,y,scalar_output=False):
    q=node(m,'Custom',pos,y)
    ins=[]
    for name,n in items.items():
        w=u.CustomInput()
        w.set_editor_property('input_name',u.Name(name))
        ins.append(w)
    typ=u.CustomMaterialOutputType.CMOT_FLOAT1 if scalar_output else u.CustomMaterialOutputType.CMOT_FLOAT3
    props(q,description=description,code=code,output_type=typ,inputs=ins)
    for name,n in items.items():connect(n,q,name)
    return q


SILVERGRASS=NOISE+r"""
float tint=.69+.27*n.Field(q*1.61)+.19*n.Field(q*8.31);
float stem=saturate((pt.z-.049)*15.);
return paint*tint*lerp(float3(.48,.59,.32),float3(1.062,1.133,.62),stem);
"""
BORDER=NOISE+r"""
float grass=1.-smoothstep(.046,.051,pt.z);
float ground=smoothstep(.019,.039,pt.z);
float x=.47*n.Field(.53*q)+.28*n.Field(2.772*q)+.25*n.Field(8.71*q);
float grit=.82+.42*n.Field(q*95.);
float shade=(.36+.87*x)*(.83+.28*n.Field(q*.17));
float3 floor=lerp(float3(.114,.068,.018),float3(.208,.229,.054),smoothstep(.26,.64,x))*shade*grit;
float3 material=paint*float3(.914,.965,.627)*(.84+.27*x);
return lerp(material,floor,grass*ground*step(.34,v.r));
"""
CROWNS=NOISE+r"""
float bark=step(v.g*1.04,v.r)*step(.82*v.g,v.b);
float2 branch=pt.xz+pt.yy*float2(.52,.58);
float rich=.31*n.Field(q*.82)+.41*n.Field(q*3.784)+.28*n.Field(branch*15.);
float gold=smoothstep(.81,1.214,v.r/max(.013,v.g));
float3 leaves=paint*lerp(float3(.66,.895,.56),float3(.91,.849,.446),gold);
float3 twig=paint*float3(.69,.692,.48)*(.78+.31*n.Field(q*22.));
return lerp(leaves*(.22+1.36*rich),twig,bark);
"""
CUTOUT=NOISE+r"""
float bark=step(v.g*1.04,v.r)*step(.82*v.g,v.b);
float2 p1=pt.xz+pt.yy*float2(.455,.738);
float sway=(1.-smoothstep(3400.,7210.,QDistance))*smoothstep(2.1,6.5,pt.z);
float phase=dot(pt.xy,float2(.397,.231))+.114*pt.z-QTime*1.26;
float offset=(.065*sin(phase)+.014*sin(phase*2.8))*sway;
q+=float2(1.,.38)*offset;
p1+=float2(.73,.135)*offset;
float a=.26*n.Field(q*2.5)+.29*n.Field(p1*4.62)+.21*n.Field(q*12.4)+.24*n.Field(p1*20.);
float dist=1.-smoothstep(19000.,25500.,QDistance);
float mist=1.-smoothstep(14500.,27500.,QDistance);
return max(bark*dist,smoothstep(.439,.501,a-(1.-mist)*.37));
"""
COURT=NOISE+r"""
float tile=.96+.062*n.Field(q*1.52);
float gold=step(.91,v.r)*step(.62,v.g)*(1.-step(.706,v.b))*smoothstep(8.2,8.72,pt.z);
float red=step(v.g*1.53,v.r)*step(v.b*1.34,v.r)*step(.29,v.r);
float yellow=smoothstep(.76,1.0,v.r)*step(.73,v.g)*(1.-step(.89,v.b))*step(pt.z,5.);
float3 col=paint*tile*float3(1.08,.971,.82);
col=lerp(col,float3(.678,.051,.014),red*.69);
col=lerp(col,float3(1.,.663,.095),gold);
col=lerp(col,float3(1.,.891,.52),yellow);
float3 lit=gold*float3(.63,.37,.041)+yellow*float3(.263,.171,.065)+red*float3(.109,.012,.003);
return MODE;
"""


# Fan-shaped leaf sprays, the four surfaces are retained as independent editable graphs.
FAN_SURFACE=NOISE+r"""
float sun=.79+.27*n.Field(pt.xy*1.59)+.14*n.Field(q*8.66);
float veins=n.Field(q*54.)-.5;
float tip=1.-smoothstep(.005,.054,max(length(ddx(pt)),length(ddy(pt))));
float3 base=pow(max(.0001,v),1.56)*float3(1.13,1.109,.654);
float flicker=.976+.042*sin(dot(pt,float3(1.281,.63,.47))-QClock*1.56)+.026*sin(dot(pt,float3(3.31,-1.71,.936))+QClock*2.633);
return base*(sun+veins*tip*.38)*flicker;
"""
CEDAR=NOISE+r"""
float3 pos=pt.xyz;
float2 xy=float2(dot(pos.xy,float2(.7056,-.70857)),dot(pos.xy,float2(.70857,.7056)));
float2 r=float2(xy.x+.33*xy.y,pos.z);
float knots=n.Field(r*float2(17.4,7.5))-.5;
float fibre=n.Field(float2(39.*r.x+knots*1.07,3.41*r.y))-.5;
float groove=n.Field(float2(133.*r.x+fibre+knots*1.52,4.39*r.y))-.5;
float fine=1.-smoothstep(.004,.044,max(length(ddx(q)),length(ddy(q))));
float wood=smoothstep(.01,.11,v.r-v.b);
float3 col=paint*lerp(float3(.65,.648,.588),float3(.857,.653,.486),wood);
return col*(.94+.21*knots+(.45*fibre+.4*groove)*fine);
"""
LANTERN=NOISE+r"""
float cloth=.865+.18*n.Field(float2(pt.x*37.+pt.y*57.,pt.z*2.8));

return paint*float3(1.,.867,.661)*cloth;
"""
GARDEN=NOISE+r"""
float leaf=smoothstep(.025,.135,v.r-v.g);
float bias=.704+.319*n.Field(q*5.16)+.146*n.Field(q*28.);
float3 dry=paint*float3(1.149,.931,.612);
float3 green=paint*float3(.607,.679,.394)*(.94+.17*n.Field(q*3.78));
return lerp(green,dry,leaf)*bias;
"""

FIELD_COORDS=r"""
bool secondary=pt.x>380.;
float2 delta=pt.xy-(secondary?float2(600.89966,192.79919):float2(119.49180,756.10119));
float2 axis=secondary?float2(.99992065,-.01259766):float2(.98840103,-.15186637);
float2 xy=float2(dot(axis,delta),dot(float2(axis.y,-axis.x),delta));
float nearFilm=1.-smoothstep(.022,.092,max(length(ddx(pt)),length(ddy(pt))));
"""
SPORTS={
'Track':FIELD_COORDS+r"""
float d=length(float2(xy.x,max(0.,abs(xy.y)-42.8)));
float radius=secondary?45.25:44.70;
float ring=d-radius;
float alternating=step(.5,frac((ring+6.72)/2.24));
float amp=.929+.129*n.Field(q*.69)+.051*n.Field(q*4.24)+nearFilm*.42*(n.Field(q*110.)-.5);
float3 running=lerp(float3(.45,.064,.036),float3(.366,.046,.027),alternating);
float3 outside=float3(.30,.071,.046);
float3 shade=ring<.02?running:outside;
shade=ring< -6.72?float3(.098,.241,.125):shade;
shade=ring< -6.94 && ring> -7.069?float3(.104,.105,.097):shade;
shade=pt.z<.207?float3(.268,.071,.04):shade;
return shade*amp;
""",
'Pitch':FIELD_COORDS+r"""
float width=secondary?109.6926:109.3696;
float rows=step(.5,frac((xy.y+width*.5)*9./width));
float3 colour=lerp(float3(.071,.226,.066),float3(.089,.286,.081),rows);
float fibre=n.Field(xy*float2(85.,37.))-.5;
float trim=.907+n.Field(xy*.36)*.121+n.Field(xy*1.87)*.063+nearFilm*fibre*.46;
return colour*trim;
""",
'Chalk':r"""
float weather=.936+.058*n.Field(q*4.99);
return pow(max(.0001,v),2.07)*weather;
""",
'SportsLight':r"""
return pow(max(.0001,v),1.91)*.847;
"""
}
def material(role,night=False):
    name='M_Q_'+role+('_Night' if night else '')
    folder=DIR
    if not AL.does_directory_exist(folder):AL.make_directory(folder)
    key=folder+'/'+name
    if AL.does_asset_exist(key):
        m=AL.load_asset(key)
        G.delete_all_material_expressions(m)
    else:m=A.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    if not m:raise RuntimeError('Missing material '+key)
    props(m,two_sided=True)
    vc=node(m,'VertexColor',-1200,0)
    pt=node(m,'WorldPosition',-1200,220)
    inp={'QCol':vc,'QPos':pt}
    funcs={'Cladding':WALL,'Stone':WALL,'Atrium':ROOM,'Grass':GROUNDS,'Tarmac':ROADS,
           'Foliage':TREE,'Lake':LAKE,'Leaf':NOISE+'return paint*float3(1.07,.98,.72);'}
    funcs.update({'Distance':LAND,'District':DISTRICT,'Bronze':BRONZE,
                  'Heart':NOISE+'return paint*float3(1.,.19,.09);',
                  'Amber':NOISE+'return paint*float3(1.,.94,.72);',
                  'Canopy':CROWNS,'Court':COURT.replace('MODE','col'),'Meadow':SILVERGRASS,'Litter':BORDER})
    funcs.update({'Fans':FAN_SURFACE,'Cedar':CEDAR,'Lantern':LANTERN,'Herbarium':GARDEN})
    # Sports surfacing is keyed to each pitch in world metres. Separate it from campus stone and lettering.
    if role in ('Track','Pitch','Chalk','SportsLight'):
        funcs[role]=NOISE+SPORTS[role]
    # Gable shade in this small scenic area. Original triangular ridge faces are retained.
    if role=='Stone':
        funcs['Stone']=WALL.replace('return lerp(stone,pane,glass);',r'''
float2 dxy=pt.xy-float2(-105.,395.);
float inside=1.-smoothstep(17.,24.,length(dxy));
float face=1.-smoothstep(.034,.157,abs(abs(normalSurf.z)-.446));
float tiles=face*inside*step(.265,pt.z)*(1.-smoothstep(4.55,5.,pt.z))*smoothstep(.012,.108,v.g-v.b)*step(v.r-.044,v.g);
float pepper=.87+.15*n.Field(pt.xy*9.4)+.14*n.Field(q*23.);
float3 slate=paint*float3(.469,.521,.308)*pepper;
return lerp(lerp(stone,pane,glass),slate,tiles);
''')
    if role=='Drift':
        props(m,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.5)
        bind(shader(m,'Replace painted rings with live water',r"return 1.-step(.47,QCol.b);",{'QCol':vc},-601,518,True),'OPACITY_MASK')
    if role=='Plumage':
        funcs['Plumage']=NOISE+r"""
float details=1.-smoothstep(.006,.047,max(length(ddx(pt)),length(ddy(pt))));
float ridge=.78+.27*n.Field(q*float2(63.,195.));
return pow(max(.0001,v),1.9)*lerp(.94,ridge,details);"""
    if role=='Orchard':
        funcs['Orchard']=NOISE+r"""
float2 uv=pt.yz+pt.xx*float2(.439,.655);
float f=.34*n.Field(uv*.98)+.28*n.Field(q*6.87)+.38*n.Field(q*15.);
float amber=smoothstep(.008,.093,v.r-v.g);
float3 pigment=pow(max(.0001,v),1.692)*lerp(float3(.569,.78,.454),float3(.985,.819,.467),amber);
return pigment*(.341+f*1.289);
"""
        props(m,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.418)
        t=node(m,'Time',-1231,504)
        b=shader(m,'Crisp garden foliage',NOISE+r"""
float2 uv=pt.yz+pt.xx*float2(.439,.655);
float drift=.053*sin(QTime*1.93+pt.z*.58+pt.x*.714)*smoothstep(1.62,7.28,pt.z);
uv+=float2(drift*.872,drift*.462);
q+=float2(drift,-drift*.369);
float f=.36*n.Field(q*3.05)+.28*n.Field(uv*7.87)+.15*n.Field(q*15.)+.21*n.Field(uv*25.1);
return lerp(.773,smoothstep(.425,.482,f),smoothstep(1.03,2.922,pt.z));
""",{**inp,'QTime':t},-675,628,True)
        bind(b,'OPACITY_MASK')
    if role=='Print':
        funcs['Print']=NOISE+r"""
float ink=1.-smoothstep(.56,.91,max(max(v.r,v.b),v.g));
float3 pigment=pow(max(.0001,v),1.83);
return pigment*lerp(float3(.978,.956,.916),float3(.425,.497,.541),ink);"""
    if role=='Pool':
        props(m,tangent_space_normal=False)
        runtime=node(m,'Time',-1200,430)
        inp['QRunoff']=runtime
        funcs['Pool']=NOISE+r"""
float cascade=smoothstep(.39,.67,v.r);
float moving=.63+.45*n.Field(float2((pt.x+pt.y)*6.,pt.z*12.+QRunoff*8.3));
float3 tint=lerp(float3(.013,.061,.058),paint*.73,cascade);
return tint*moving;"""
        spray=shader(m,'Micro-ripples',r"""
float3 q=.01*QPos.xyz;
float a=.033*sin(q.x*22.+q.y*9.2+QTime*2.615);
float b=.023*cos(-q.x*12.+q.y*14.2-QTime*3.917);
float3 sn=normalize(cross(ddy(q),ddx(q)));
if(abs(sn.z)>.8)sn=float3(0.,0.,1.);
return normalize(sn+float3(a,b,0.));""",{'QPos':pt,'QTime':runtime},-621,373)
        bind(spray,'NORMAL')
    if role=='Fans':
        inp['QClock']=node(m,'Time',-1217,561)
    if role=='Lake':
        props(m,tangent_space_normal=False)
        time=node(m,'Time',-1200,430)
        inp['QSecond']=time
        wave=shader(m,'Ripples in world space',WAVE,{'QPos':pt,'QSecond':time},-621,373)
        bind(wave,'NORMAL')
    if role=='Jet':
        # The height cycle is a separate editable Level Sequence.
        sec=node(m,'Time',-1288,530)
    if role in ('Foliage','Canopy'):
        props(m,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.405)
        cam=node(m,'CameraPositionWS',-1510,740)
        dist=node(m,'Distance',-997,704)
        connect(cam,dist,'A');connect(pt,dist,'B')
        mask_args={**inp,'QDistance':dist}
        if role=='Canopy':mask_args['QTime']=node(m,'Time',-1231,500)
        bind(shader(m,'Wind through boughs' if role=='Canopy' else 'Canopy openings',CUTOUT if role=='Canopy' else TREE_MASK,mask_args,-677,601,True),'OPACITY_MASK')
    base=shader(m,role,funcs.get(role,NOISE+'return paint;'),inp,-640,-140)
    bind(base,'BASE_COLOR')
    if role in ['Cladding','Stone','Atrium']:
        if role=='Cladding' and night:
            rough=shader(m,'Polished entrance slabs',r'''
float3 c=QCol.rgb;
float3 worldP=QPos.xyz*.01;
float2 delta=worldP.xy-float2(-289.18,451.1);
float2 frameP=float2(dot(delta,float2(-.81,-.586)),dot(delta,float2(.586,-.81)));
float zone=(1.-smoothstep(42.5,44.4,abs(frameP.x)))*smoothstep(6.,13.,frameP.y)*(1.-smoothstep(76.,84.,frameP.y));
float surface=zone*(1.-smoothstep(.013,.044,abs(worldP.z-.237)));
return lerp(lerp(.56,.249,step(c.r*1.05,c.b)),.397,surface);
''',inp,-645,460,True)
        else:
            rough=shader(m,'Glass and stone','float3 c=QCol.rgb;return lerp(.56,.249,step(c.r*1.05,c.b));',{'QCol':vc},-645,460,True)
    else:
        rough=scalar(m,{'Pool':.135,'Print':.57,'Lake':.092,'Bronze':.351,'Amber':.24,'Foliage':.92,'Grass':.87,'Leaf':.89,'Tarmac':.83,'Jet':.22,'Light':.27}.get(role,.68),303)
    bind(rough,'ROUGHNESS')
    bind(scalar(m,{'Pool':.108,'Lake':.30,'Bronze':.51,'Light':.13,'Jet':.19}.get(role,.0),481),'METALLIC')
    strength={'Leaf':.29,'Foliage':.19,'Grass':.059,'Tarmac':.128,'Stone':.059,'Cladding':.036,'Light':2.35,'Jet':.35,'Trim':.14,'Dial':.59,'Lake':.001}.get(role,.021)
    if night:
        strength={'Leaf':.049,'Foliage':.054,'Grass':.026,'Tarmac':.041,'Light':4.1,'Jet':1.43,'Trim':1.54,'Dial':1.55,'Lake':.005}.get(role,.059)
    strength={'Distance':.005,'District':.006,'Bronze':.096,'Amber':1.04,'Letter':.49,
              'SignRed':.27,'Heart':2.33 if night else .36,'Litter':.095 if night else .28}.get(role,strength)
    strength={'Meadow':.019 if night else .105,'Canopy':.039 if night else .188,'Litter':.049 if night else .138}.get(role,strength)
    strength={'Fans':.052 if night else .269,'Herbarium':.035 if night else .122,
              'Cedar':.069 if night else .127,'Lantern':1.56 if night else .21}.get(role,strength)
    strength={'Orchard':.039 if night else .124,'Plumage':.108 if night else .173,'Print':.33 if night else .24, 'Pool':.246 if night else .075}.get(role,strength)
    if role in ('Track','Pitch','Chalk'):
        if night:
            light=FIELD_COORDS+r"""
float2 gap=abs(xy)-float2(28.,44.);
float flood=.10+.255*exp(-.00112*dot(gap,gap))+.08*exp(-.00062*dot(xy,xy));
return GamePaint*flood*float3(.87,.96,1.);"""
            emit=shader(m,'Soft stadium lighting',NOISE+light,{**inp,'GamePaint':base},-675,-441)
        else:emit=times(m,base,.052,-346)
    elif role=='SportsLight':
        code=NOISE+r"""
float bank=step(17.1,pt.z)*step(.66,min(v.r,min(v.g,v.b)));
return pow(v,1.83)*.054+float3(.89,.95,1.)*bank*LIT;"""
        emit=shader(m,'Floodlight apertures',code.replace('LIT','6.1' if night else '.012'),inp,-687,-470)
    elif role=='Court':
        emit=shader(m,'Warm limestone and relief lettering',COURT.replace('MODE','col*.177+lit*1.14' if night else 'col*.126+lit*.92'),inp,-675,-476)
    elif role=='Atrium':
        lighting=ROOM_LIGHT
        if night:
            lighting=lighting.replace("return c*","""float r=length(QPos.xy*.01-float2(-164.84,34.56));
float land=smoothstep(37.,46.,r)*step(.45,p.r)*step(p.b*.93,p.r);
float fade=1.-smoothstep(60.,79.,r);
float strip=.72+.31*pow(.5+.5*cos(dot(QPos.xy,float2(.0091,.007))),3.);
return c*float3(1.05,.411,.092)*land*fade*strip+c*""")
        emit=shader(m,'Lightwells',lighting,inp,-672,-488)
    elif role=='Jet':
        flux=r'''
float2 p=QPos.xy*.01-float2(-298.50894,-33.572945);
float phase=atan2(p.y,p.x)+QSecond*.58;
float3 tint=float3(.69+.31*sin(phase),.78+.22*cos(phase*2.13),.84+.16*cos(phase+.42));
float hot=.87+.28*cos(5.8*QSecond-dot(p,float2(1.14,1.45))+QPos.z*.187);
return QCol.rgb*hot*tint*POWER;
'''.replace('POWER','1.71' if night else '.41')
        emit=shader(m,'Water / illuminated tips',flux,{**inp,'QSecond':sec},-621,-470)
    elif role=='Cladding' and night:emit=shader(m,'Apertures and grazing light',NIGHT_LIGHT,inp,-684,-483)
    else:emit=times(m,base,strength,-346)
    bind(emit,'EMISSIVE_COLOR')
    if role in ('Leaf','Canopy','Meadow'):
        try:G.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
        except Exception as ex:u.log_warning('Instancing usage '+str(ex))
    G.recompile_material(m)
    if not AL.save_loaded_asset(m,False):raise RuntimeError('Did not save material '+name)
    return m
def category(key,group):
    if key=='SM_Wildfowl':return 'Drift'
    if key=='SM_Roads_LeafLitter':return 'Litter'
    if key=='SM_LightHeart':return 'Heart'
    if key.startswith('SM_Trees'):return 'Foliage'
    if key in ('SM_Terrain','SM_Lakeside','SM_Garden'):return 'Grass'
    if key=='SM_Roads':return 'Tarmac'
    if key=='SM_Water':return 'Lake'
    if key in ('SM_LightLetters','SM_LightHeart','SM_JetLamps','SM_AvenueLeds'):return 'Light'
    if key.startswith('SM_Jet'):return 'Jet'
    if key=='SM_Cornice':return 'Trim'
    if key=='SM_Dial':return 'Dial'
    if group.startswith('Interiors'):return 'Atrium'
    if key=='SM_Motto':return 'Court'
    if group=='Buildings':return 'Cladding'
    return 'Stone'
def make_all(night=False):
    return {r:material(r,night) for r in ('Pool','Print','Orchard','Plumage','Drift','Cedar','Herbarium','Lantern','Fans','Stone','Cladding','Grass','Tarmac','Lake','Foliage','Leaf','Atrium','Light','Jet','Trim','Dial','Amber','SignRed','Letter','Bronze','Distance','District','Litter','Heart','Court','Meadow','Canopy')}


# World directions, so a reflection capture and a moving player see the same sky.
DOME=NOISE.split('float3 pt=')[0]+r"""
float3 d=normalize(-Ray.xyz);
float z=max(d.z,0.);
float2 uv=(d.xy/float2(.27+z,.27+z))*float2(2.45,3.89)+float2(27.4,9.7);
float2x2 tilt=float2x2(.906,-.422,.422,.906);
float clouds=.48*n.Field(uv);
uv=mul(uv,tilt)*2.21+12.74;
clouds+=.248*n.Field(uv);
uv=mul(uv,tilt)*2.04+3.12;
clouds+=.16*n.Field(uv);
uv=mul(uv,tilt)*2.02+1.49;
clouds+=.074*n.Field(uv);
clouds+=.038*n.Field(uv*2.63);
float veil=smoothstep(.405,.727,clouds)*smoothstep(.004,.064,z);
float g=pow(saturate(dot(d,normalize(SOLAR))),8.);
float halo=pow(saturate(dot(d,normalize(SOLAR))),97.);
float3 horizon=HORIZON;
float3 zenith=ZENITH;
float3 sky=lerp(horizon,zenith,1.-exp(-FALLOFF*z));
sky+=SUNSET*g+SUNBURST*halo;
float3 silver=lerp(CLOUD1,CLOUD2,saturate((clouds-.46)*4.65));
sky=lerp(sky,silver,veil*OPACITY);
ADDSTARS
return sky;
"""
def skyline(tone):
    name='M_Q_Sky_'+tone
    k=DIR+'/'+name
    if AL.does_asset_exist(k):
        m=AL.load_asset(k)
        G.delete_all_material_expressions(m)
    else:m=A.create_asset(name,DIR,u.Material,u.MaterialFactoryNew())
    props(m,two_sided=True,shading_model=u.MaterialShadingModel.MSM_UNLIT)
    try:props(m,is_sky=True)
    except Exception as exc:u.log_warning('Dome capture: '+str(exc))
    ray=node(m,'CameraVectorWS',-1080,0)
    options={
      'Day':[(.58,.35,.73),(1.01,1.18,1.47),(.088,.342,.926),3.78,(.29,.23,.13),(1.36,1.3,1.21),
             (.677,.872,1.07),(1.68,1.74,1.8),.60],
      'Dusk':[(-.65,-.699,.31),(1.59,.897,.614),(.118,.193,.448),4.97,(.47,.285,.16),(1.98,1.2,.71),
             (.414,.394,.531),(1.39,.822,.575),.814],
      'Night':[(.852,-.37,.36),(.073,.094,.175),(.0032,.008,.034),6.57,(.008,.01,.022),(.027,.042,.071),
               (.037,.047,.096),(.054,.074,.14),.34]}[tone]
    code=DOME
    for token,value in zip(['SOLAR','HORIZON','ZENITH','FALLOFF','SUNSET','SUNBURST','CLOUD1','CLOUD2','OPACITY'],options):
        code=code.replace(token,('float3' if isinstance(value,tuple) else '')+str(value))
    stars=r"""
float2 patch=d.xy/max(.18,z+.21)*201.;
float2 id=floor(patch);
float sel=n.Hash(id);
float lum=step(.99865,sel)*smoothstep(.12,.46,z)*(1.-veil);
sky+=lum*(1.-smoothstep(.018,.174,length(frac(patch)-.5)))*.62;
"""
    code=code.replace('ADDSTARS',stars if tone=='Night' else '')
    bind(shader(m,'Cloud strata / '+tone,code,{'Ray':ray},-580,-90),'EMISSIVE_COLOR')
    G.recompile_material(m)
    if not AL.save_loaded_asset(m,False):raise RuntimeError('Saving '+name)
    return m



# Small surface details in world metres, attenuated with screen derivatives to avoid shimmer.
LAND=NOISE+r"""
// Illustration only outside the campus polygon: blocks, planted verges, cross streets and a hazy ridge.
float2 x=pt.xy;
float radius=length(x);
float aa=max(.28,max(length(ddx(x)),length(ddy(x))));
float detail=1.-smoothstep(1.4,4.9,aa);
float2 lot=floor(x/117.+.5);
float2 localPos=x-117.*lot;
float2 d=58.50-abs(localPos);
float edge=min(d.x,d.y);
float a=n.Field(x*.012);
float b=n.Field(x*.071);
float small=n.Field(x*.27);
float weather=n.Hash(lot+18.);
float lawn=(.54+.51*b+.47*a+.22*small);
float3 verge=lerp(float3(.075,.128,.078),float3(.19,.248,.127),n.Field(x*.044))*lawn;
float3 paving=lerp(float3(.228,.261,.251),float3(.337,.39,.385),weather)*(.93+.11*b);
float green=smoothstep(.49,.66,.39*a+.41*b+.24*weather);
float3 yard=lerp(paving*float3(.85,.88,.88),verge,green);
float service=1.-smoothstep(1.35,2.3+aa*.5,min(abs(localPos.x),abs(localPos.y)));
yard=lerp(yard,paving*.779,service*detail);
float boulevard=step(.68,n.Hash(float2(d.x<d.y?lot.x+step(0.,localPos.x):lot.y+step(0.,localPos.y),d.x<d.y?5.:7.)));
float walkWidth=3.7+1.99*boulevard;
float3 sidewalk=paving*1.17;
float3 street=float3(.068,.078,.086)*(.72+.32*b+.51*a);
float dashPos=d.x<d.y?x.y:x.x;
street+=.19*detail*(1.-smoothstep(.12,.44+aa,edge))*step(.41,frac(dashPos*.119));
float3 lane=lerp(street,sidewalk,smoothstep(walkWidth-.53,walkWidth+.27+aa,edge));
float3 park=lerp(verge,yard,smoothstep(walkWidth+7.,walkWidth+9.+aa,edge));
float3 plot=lerp(lane,park,smoothstep(walkWidth+2.,walkWidth+3.+aa,edge));
float3 low=lerp(plot,verge*1.08,smoothstep(1660.,2180.,radius));
float3 woods=paint*float3(.613,.717,.578)*(.59+.37*b+.18*small);
float3 ridge=lerp(float3(.142,.232,.212),float3(.345,.438,.468),smoothstep(4.,136.,pt.z)*.63+.34*smoothstep(1900.,2980.,radius));
ridge*=.91+.09*a+.033*b;
float3 land=lerp(low,woods,smoothstep(.022,1.34,pt.z));
return lerp(land,ridge,smoothstep(1760.,2180.,radius)*smoothstep(.15,5.5,pt.z));
"""
DISTRICT=NOISE+r"""
float angle=pt.x>0.?-.145:.337;
float2 ax=float2(cos(angle),sin(angle));
float2 p=float2(dot(pt.xy,ax),dot(pt.xy,ax.yx*float2(-1.,1.)));
float3 ns=normalize(cross(ddx(pt.xyz),ddy(pt.xyz)));
float fy=abs(dot(ns.xy,ax));
float l=fy>.65?p.y:p.x;
float2 uv=float2(l*.294,pt.z*.288);
float2 grid=abs(frac(uv)-.5);
float glass=(1.-smoothstep(.26,.33,grid.x))*(1.-smoothstep(.27,.32,grid.y))*(1.-step(.7,abs(ns.z)));
float farFade=1.-smoothstep(.24,1.11,length(fwidth(uv)));
float3 tint=lerp(float3(.50,.65,.79),float3(.78,.86,.94),n.Hash(floor(uv)));
float facade=1.-step(.74,abs(ns.z));
float rows=smoothstep(.291,.456,abs(frac(pt.z*.115)-.5));
float3 distant=lerp(float3(.515,.585,.644),float3(.803,.851,.901),rows);
float3 color=lerp(distant,tint,glass*farFade);
return paint*lerp(float3(.619,.694,.748),color,facade)*.827;
"""
BRONZE=NOISE+r"""
float grime=.35*n.Field(q*1.67)+.45*n.Field(q*12.)+.2*n.Field(q*87.);
return paint*float3(1.02,.92,.79)*(.655+grime*.64)+float3(.021,.053,.037)*smoothstep(.61,.74,grime);
"""
def additions():
    filename='Accents.fbx'
    from assemble_campus import SRC,import_group,ACTORS,collision
    import json
    data=json.loads((SRC/'Accents.json').read_text('utf8'))
    meshes=import_group(filename,data['objects'])
    return data,meshes

