import numpy as np, subprocess, json, struct, base64, sys
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates
nz_=lambda v: np.array(v,float)/np.linalg.norm(v)

# ---------- SDF helpers (millimetres) ----------
def smin(a,b,k):
    h=np.clip(0.5+0.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def ellipsoid(x,y,z,r):
    k0=np.sqrt((x/r[0])**2+(y/r[1])**2+(z/r[2])**2)
    k1=np.sqrt((x/r[0]**2)**2+(y/r[1]**2)**2+(z/r[2]**2)**2)
    return k0*(k0-1)/np.maximum(k1,1e-6)
def capcyl(x,y,z,a,d,l,r,rnd=0.4):
    px,py,pz=x-a[0],y-a[1],z-a[2]
    t=px*d[0]+py*d[1]+pz*d[2]
    q=np.sqrt(np.maximum(px*px+py*py+pz*pz-t*t,0))
    dx=q-(r-rnd); dy=np.abs(t-l/2)-(l/2-rnd)
    return np.minimum(np.maximum(dx,dy),0)+np.hypot(np.maximum(dx,0),np.maximum(dy,0))-rnd

# ---------- earbud (right; local origin = head centre) ----------
NOZ=nz_([-0.78,0.18,0.60]); VENT=nz_([0.42,0.52,0.74])
HR=(7.6,8.0,7.4); STX,STZ,SA,SC,SBOT,CAPY=1.2,-1.0,3.55,3.85,-26.0,-22.0
VU=nz_(np.cross([0,1,0],VENT)); VV=np.cross(VENT,VU)
def stem(x,y,z):
    e=ellipsoid(x-STX,np.zeros_like(x),z-STZ,(SA,1e3,SC))
    top,rnd=-1.0,1.3
    dx=e+rnd; dy=np.abs(y-(top+SBOT)/2)-((top-SBOT)/2-rnd)
    return np.minimum(np.maximum(dx,dy),0)+np.hypot(np.maximum(dx,0),np.maximum(dy,0))-rnd
def body(x,y,z):
    h=ellipsoid(x,y,z,HR)
    h=smin(h,capcyl(x,y,z,NOZ*3,NOZ,6.7,3.3),2.2)
    return smin(h,stem(x,y,z),3.2)
def vent_slot(x,y,z,g=0.0):
    u=x*VU[0]+y*VU[1]+z*VU[2]; v=x*VV[0]+y*VV[1]+z*VV[2]; w=x*VENT[0]+y*VENT[1]+z*VENT[2]
    return np.maximum((np.sqrt((u/(3.3+g))**2+(v/(1.9+g))**2)-1)*1.9, 3.0-w)
MIC=np.array([STX,-17.0,STZ+SC])
def body_cut(x,y,z):
    b=body(x,y,z)
    b=np.maximum(b,-np.maximum(vent_slot(x,y,z),-(b+0.7)))
    b=np.maximum(b,-(np.sqrt((x-MIC[0])**2+(y-MIC[1])**2+(z-MIC[2])**2)-0.55))
    return np.maximum(b,-capcyl(x,y,z,NOZ*8.9,NOZ,3,2.35,0.1))
TIP=[(7.2,3.35),(7.4,4.35),(8.3,5.05),(9.6,5.2),(11.0,4.8),(12.2,3.95),(12.85,3.15),(12.95,2.7),(12.7,2.4),(12.0,2.3),(9.75,2.3),(9.55,2.9),(9.3,3.25),(7.2,3.25)]
def tip_env(x,y,z):  # solid envelope of the silicone tip, for sockets
    return np.minimum(capcyl(x,y,z,NOZ*7.2,NOZ,5.8,5.15,2.6),capcyl(x,y,z,NOZ*7.2,NOZ,3.4,4.6,0.8))

# ---------- case ----------
A,B,C,CY=32.0,25.0,16.5,25.0; SPLIT=30.0; BX=13.6; BY=32.0
PIV=np.array([0.0,SPLIT,-16.2])
def pebble(x,y,z,off=0.0):
    yy=y-CY
    m=np.where(yy<0,3.6,2.7)
    def f(x,yy,z,m):
        r=(np.abs(x/A)**2.5+np.abs(z/C)**2.5)**(1/2.5)
        return (r**m+np.abs(yy/B)**m)**(1/m)
    F=f(x,yy,z,m); e=0.05
    gx=(f(x+e,yy,z,m)-F)/e; gy=(f(x,yy+e,z,m)-F)/e; gz=(f(x,yy,z+e,m)-F)/e
    g=np.sqrt(gx*gx+gy*gy+gz*gz)
    d=(F-1)/np.maximum(g,0.02)
    return np.maximum(d,-14)-off
def surf_z(x,y):
    lo,hi=0.0,30.0
    for _ in range(40):
        m=(lo+hi)/2
        if pebble(np.array(x,float),np.array(y,float),np.array(m,float))<0: lo=m
        else: hi=m
    return lo
def usb_slot(x,z,hw,hh):
    return np.hypot(np.maximum(np.abs(x)-(hw-hh),0),z)-hh
def hinge_cut(x,y,z):
    return capcyl(x,y,z,(-9.3,PIV[1],PIV[2]),(1,0,0),18.6,1.75,0.15)

class Grid:
    def __init__(s,lo,hi,h):
        s.lo=np.array(lo,float); s.h=h
        s.ax=[np.arange(lo[i],hi[i]+h,h,dtype=np.float32) for i in range(3)]
        s.X,s.Y,s.Z=np.meshgrid(*s.ax,indexing='ij')
    def sample(s,v,p): return map_coordinates(v,((p-s.lo)/s.h).T,order=1,mode='nearest')

def normals_split(P,F,crease=42):
    fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
    fu=fn/np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12)
    vf=[[] for _ in P]
    for i,t in enumerate(F):
        for k in t: vf[k].append(i)
    NP=[];NN=[];NF=F.copy();cos=np.cos(np.radians(crease))
    for v,fs in enumerate(vf):
        groups=[]
        for i in sorted(fs,key=lambda i:-np.dot(fn[i],fn[i])):
            for g in groups:
                if fu[i]@fu[g[0]]>cos: g.append(i);break
            else: groups.append([i])
        for g in groups:
            n=fn[g].sum(0); n/=max(np.linalg.norm(n),1e-12)
            idx=len(NP); NP.append(P[v]); NN.append(n)
            for i in g: NF[i][F[i]==v]=idx
    return np.array(NP),np.array(NN),NF

def mesh(grid,vol,tris):
    P,F,_,_=marching_cubes(vol,0.0,spacing=(grid.h,)*3,gradient_direction='ascent')
    P=P+grid.lo
    with open('/tmp_in.bin' if False else 'in.bin','wb') as f:
        f.write(struct.pack('ii',len(P),len(F))); f.write(P.astype('<f4').tobytes()); f.write(F.astype('<i4').tobytes())
    subprocess.run(['./dec','in.bin','out.bin',str(tris)],check=True)
    d=open('out.bin','rb').read(); nv,nf=struct.unpack('ii',d[:8])
    P=np.frombuffer(d,'<f4',nv*3,8).reshape(-1,3).astype(float); F=np.frombuffer(d,'<i4',nf*3,8+nv*12).reshape(-1,3).copy()
    # outward winding
    if np.einsum('ij,ij->i',P[F[:,0]],np.cross(P[F[:,1]],P[F[:,2]])).sum()<0: F=F[:,::-1].copy()
    return P,F

def ao(grid,vol,P,N,strength=0.55):
    occ=0
    for d,w in ((0.5,.3),(1.2,.3),(2.6,.25),(5.0,.15)):
        s=grid.sample(vol,P+N*d); occ=occ+w*np.clip((d-s)/d,0,1)
    return np.clip(1-strength*occ,0.45,1)

# parts: node -> list of (material, P, N, F, ao)
parts={k:[] for k in ['base','lid','budR','budL']}
def add(node,mat,P,N,F,a=None):
    parts[node].append((mat,P,N,F,np.ones(len(P)) if a is None else a))
def add_mesh(node,mat,P,F,g=None,vol=None,crease=42):
    P2,N,F2=normals_split(P,F,crease)
    add(node,mat,P2,N,F2,None if g is None else ao(g,vol,P2,N))

# ---------- primitive builders ----------
def loft(rings,closed_u=True,flip=False,crease=42):
    rings=np.array(rings); m,n,_=rings.shape
    P=rings.reshape(-1,3); F=[]
    for i in range(m-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n;c=a+n;d=b+n
            F+= [(a,b,d),(a,d,c)]
    F=np.array(F)
    if flip: F=F[:,::-1]
    return normals_split(P,F,crease)
def frame(d):
    d=nz_(d); u=nz_(np.cross([0,1,0] if abs(d[1])<0.9 else [0,0,1],d)); return u,np.cross(d,u),d
def revolve(origin,d,prof,n=40,sx=1,sy=1,crease=42):
    u,v,w=frame(d); t=np.linspace(0,2*np.pi,n,endpoint=False)
    rings=[np.array(origin)+w*s+np.outer(np.cos(t),u)*r*sx+np.outer(np.sin(t),v)*r*sy for s,r in prof]
    return loft(rings,crease=crease)
def disc(origin,d,r,h,n=28,sx=1,sy=1):
    return revolve(origin,d,[(0,0.001),(0,r*0.96),(h*0.25,r),(h*0.75,r),(h,r*0.88),(h,0.001)],n,sx,sy)
def lattice(project,rx,ry,pitch=0.52,wall=0.13):
    P=[];F=[]
    R=pitch/np.sqrt(3); Ri=R-wall/np.sqrt(3)
    for j in range(-12,13):
        for i in range(-12,13):
            cx=(i+0.5*(j&1))*pitch; cy=j*pitch*np.sqrt(3)/2
            if (cx/rx)**2+(cy/ry)**2>1: continue
            k=len(P)
            for rad in (R,Ri):
                for s in range(6):
                    a=np.pi/6+s*np.pi/3
                    P.append(project(cx+rad*np.cos(a),cy+rad*np.sin(a)))
            for s in range(6):
                a,b=k+s,k+(s+1)%6; F+=[(a,b,b+6),(a,b+6,a+6)]
    return np.array(P),np.array(F)
def orient(P,F,d):
    n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]).sum(0)
    return F if n@d>0 else F[:,::-1]
def tube(pts,r,n=8):
    pts=np.array(pts,float); out=[]
    for i in range(len(pts)-1):
        a,b=pts[i],pts[i+1]; L=np.linalg.norm(b-a)
        out.append(revolve(a,b-a,[(-r*.7,0.001),(-r*.5,r*.8),(0,r),(L,r),(L+r*.5,r*.8),(L+r*.7,0.001)],n,crease=70))
    return out

# ---------- build earbud ----------
print('earbud');
g=Grid((-14,-28,-10),(11,10,13),0.17)
bc=body_cut(g.X,g.Y,g.Z)
shell=np.maximum(bc,CAPY+0.12-g.Y)
P,F=mesh(g,shell,15000); add_mesh('budR','body',P,F,g,bc,50)
cap=np.maximum(bc,g.Y-CAPY)
P,F=mesh(g,cap,2600); add_mesh('budR','chrome',P,F,None,None,45)
add('budR','tip',*revolve((0,0,0),NOZ,TIP+[TIP[0]],48,crease=55))
# nozzle grille
u,v,w=frame(NOZ)
def prj(a,b,off): return NOZ*off+u*a+v*b
add('budR','dark',*disc(NOZ*8.95,NOZ,2.35,0.15))
P,F=lattice(lambda a,b:prj(a,b,9.55),2.05,2.05); add_mesh('budR','mesh',P,orient(P,F,NOZ))
add('budR','chrome',*revolve((0,0,0),NOZ,[(9.4,2.36),(9.7,2.36),(9.7,2.1),(9.4,2.1)],40))
# outer vent grille
def surface_r(d,f,hi=14.0):
    lo=0.0
    for _ in range(36):
        m=(lo+hi)/2
        if f(*[np.array(c) for c in d*m])<0: lo=m
        else: hi=m
    return lo
def vproj(depth):
    def p(a,b):
        c=VENT*HR[0]+VU*a+VV*b; d=nz_(c); return d*(surface_r(d,body)-depth)
    return p
P,F=lattice(vproj(0.35),3.05,1.7); add_mesh('budR','mesh',P,orient(P,F,VENT))
def patch(proj,rx,ry,n=36):
    t=np.linspace(0,2*np.pi,n,endpoint=False)
    rings=[[proj(rx*s*np.cos(a),ry*s*np.sin(a)) for a in t] for s in (0.01,0.34,0.67,1.0)]
    P,N,F=loft(rings)
    if (N@VENT).mean()<0: F=F[:,::-1];N=-N
    return P,N,F
add('budR','dark',*patch(vproj(0.55),3.25,1.88))
add('budR','dark',*disc(MIC-[0,0,0.55],(0,0,1),0.55,0.1,16))
# status light on the front of the stem
add('budR','led',*disc((STX,-6.0,STZ+SC-0.22),(0,0,1),1.0,0.34,24,sx=0.55,sy=1.9))
# charging contacts
for dx in (-1.55,1.55):
    add('budR','gold',*disc((STX+dx,SBOT+0.08,STZ),(0,-1,0),1.05,0.28))
    add('budR','dark',*revolve((STX+dx,SBOT+0.02,STZ),(0,-1,0),[(0,1.38),(0.14,1.34),(0.14,1.06),(0,1.06)],28))
# mirror for the left bud
for mat,P,N,F,a in list(parts['budR']):
    m=np.array([-1,1,1]); add('budL',mat,P*m,N*m,F[:,::-1].copy(),a)
# L / R marks on the inner face of each stem
def inner(side,y,dz):  # side +1 right bud, -1 left bud
    x=STX-SA*np.sqrt(1-(dz/SC)**2)-0.03
    return (side*x,y,STZ+dz)
def letter(node,side,strokes):
    for s in strokes:
        pts=[]
        for (a0,b0),(a1,b1) in zip(s[:-1],s[1:]):
            for t in np.linspace(0,1,5): pts.append(inner(side,-16+b0+(b1-b0)*t,side*(a0+(a1-a0)*t)))
        pts=[p for i,p in enumerate(pts) if i==0 or np.linalg.norm(np.subtract(p,pts[i-1]))>1e-6]
        for t in tube(pts,0.13,6): add(node,'mark',*t)
# viewed from the inner face, screen-right is +z for the right bud and -z for the left bud
letter('budR',1,[[(-0.7,-1.2),(-0.7,1.2),(0.25,1.2),(0.7,0.75),(0.7,0.45),(0.25,0),(-0.7,0)],[(0.0,0),(0.75,-1.2)]])
letter('budL',-1,[[(-0.6,1.2),(-0.6,-1.2),(0.7,-1.2)]])

# ---------- build case ----------
print('case')
g=Grid((-34,-1.2,-19),(34,52,19),0.28)
X,Y,Z=g.X,g.Y,g.Z
def budfield(side):
    x=(X-side*BX)*side; y=Y-BY
    return np.minimum(body(x,y,Z),tip_env(x,y,Z)).astype(np.float32)
buds=np.minimum(budfield(1),budfield(-1))
sock=np.minimum.accumulate(buds,axis=1)-0.45            # swept upwards: buds lift straight out
lidsw=np.minimum.accumulate(buds[:,::-1,:],axis=1)[:,::-1,:]-0.7
peb=pebble(X,Y,Z).astype(np.float32)
usb=np.maximum(usb_slot(X,Z,4.6,1.75),Y-6.8)
hc=hinge_cut(X,Y,Z)
base=np.maximum.reduce([peb,Y-(SPLIT-0.14),-sock,-usb,-hc]).astype(np.float32)
P,F=mesh(g,base,34000)
Pn,N,Fn=normals_split(P,F,38)
cen=Pn[Fn].mean(1)
isl=(g.sample(-sock,cen)>-0.12)&(g.sample(peb,cen)<-0.5)
a=ao(g,base,Pn,N)
add('base','body',Pn,N,Fn[~isl],a); add('base','liner',Pn,N,Fn[isl],a)
scoop=np.minimum(ellipsoid(X-BX,Y-SPLIT,Z-0.6,(13.2,15.6,12.8)),ellipsoid(X+BX,Y-SPLIT,Z-0.6,(13.2,15.6,12.8)))
cav=np.minimum(np.maximum(scoop,peb+2.0),lidsw).astype(np.float32)
groove=ellipsoid(X,Y-SPLIT,Z-surf_z(0,SPLIT),(6.5,0.8,0.65))
lid=np.maximum.reduce([peb,(SPLIT+0.14)-Y,-cav,-hc,-groove]).astype(np.float32)
P,F=mesh(g,lid,28000)
Pn,N,Fn=normals_split(P,F,38)
cen=Pn[Fn].mean(1)
isl=(g.sample(-cav,cen)>-0.12)&(g.sample(peb,cen)<-1.2)
a=ao(g,lid,Pn,N)
add('lid','body',Pn,N,Fn[~isl],a); add('lid','liner',Pn,N,Fn[isl],a)
# hinge: three knuckles; the centre one turns with the lid
for node,x0,l in (('base',-9.1,4.9),('lid',-4.0,8.0),('base',4.2,4.9)):
    add(node,'chrome',*revolve((x0,PIV[1],PIV[2]),(1,0,0),[(0,0.001),(0,1.2),(0.25,1.5),(l-0.25,1.5),(l,1.2),(l,0.001)],32))
# pogo pins
for side in (1,-1):
    for dx in (-1.55,1.55):
        px=side*(BX+STX+dx); fy=BY+SBOT-0.5
        add('base','chrome',*disc((px,fy-0.1,STZ),(0,1,0),0.95,0.22,24))
        add('base','gold',*disc((px,fy,STZ),(0,1,0),0.55,0.46,20))
# indicator light, flush with the front face
def front(a,b,lift):
    x,y=a,13+b; return (x,y,surf_z(x,y)+lift)
t=np.linspace(0,2*np.pi,48,endpoint=False)
def stad(s):
    out=[]
    for q in t:
        c,sn=np.cos(q),np.sin(q); out.append((s*(np.sign(c)*2.8+0.75*c),s*0.75*sn))
    return out
def ring(s,l): return [front(a,b,l) for a,b in stad(s)]
P,N,F=loft([ring(1.0,-0.05),ring(0.8,0.12),ring(0.4,0.16),ring(0.01,0.16)])
if N[:,2].mean()<0: N=-N;F=F[:,::-1]
add('base','led',P,N,F)
# USB-C receptacle underneath
def rr(hw,hh,y,n=64):
    out=[]
    for q in np.linspace(0,2*np.pi,n,endpoint=False):
        c,s=np.cos(q),np.sin(q); out.append((np.sign(c)*(hw-hh)+hh*c if abs(c)>1e-9 else 0,y,hh*s))
    return out
add('base','chrome',*loft([rr(4.55,1.7,6.2),rr(4.55,1.7,0.22),rr(4.42,1.6,0.08),rr(4.2,1.38,0.12),rr(4.12,1.3,0.5),rr(4.12,1.3,6.2)]))
add('base','dark',*loft([rr(4.12,1.3,6.1),rr(0.02,0.01,6.1)]))
def box(c,s):
    c=np.array(c,float);s=np.array(s,float)/2
    V=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)])*s+c
    q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    F=np.array([t for a,b,cc,d in q for t in((a,b,cc),(a,cc,d))])
    return normals_split(V,F,30)
add('base','dark',*box((0,3.6,0),(6.7,5.0,0.7)))
for i in range(12):
    for sz in (-1,1): add('base','gold',*box((-2.75+i*0.5,3.3,sz*0.36),(0.24,3.9,0.07)))

# ---------- fit checks ----------
def solid(vol,p): return g.sample(vol,p)
report={}
budpts=np.vstack([np.vstack([p for m,p,*_ in parts[k] if m in('body','tip','chrome','gold')])+[s*BX,BY,0] for k,s in (('budR',1),('budL',-1))])
report['bud_into_base_mm']=float(max(0,-solid(base,budpts).min()))
report['bud_into_lid_mm']=float(max(0,-solid(lid,budpts).min()))
lidpts=np.vstack([p for m,p,*_ in parts['lid'] if m!='chrome'])
def rotx(p,deg,c):
    t=np.radians(deg); q=p-c; y=q[:,1]*np.cos(t)-q[:,2]*np.sin(t); z=q[:,1]*np.sin(t)+q[:,2]*np.cos(t)
    return np.stack([q[:,0],y,z],1)+c
worst_b=worst_e=0
bf=buds
for deg in range(3,113,3):
    r=rotx(lidpts,-deg,PIV)
    inb=np.all((r>g.lo)&(r<g.lo+g.h*(np.array(base.shape)-1)),1)
    worst_b=max(worst_b,-solid(base,r[inb]).min()); worst_e=max(worst_e,-solid(bf,r[inb]).min())
report['opening_lid_into_base_mm']=float(worst_b); report['opening_lid_into_buds_mm']=float(worst_e)
print(report)
allp=np.vstack([p for k in('base','lid') for m,p,*_ in parts[k]])
report['case_size_mm']=[round(float(v),1) for v in allp.max(0)-allp.min(0)]
bp=np.vstack([p for m,p,*_ in parts['budR']]); report['earbud_size_mm']=[round(float(v),1) for v in bp.max(0)-bp.min(0)]

# merge by material
merged={}
for node,lst in parts.items():
    d={}
    for mat,P,N,F,a in lst:
        e=d.setdefault(mat,[[],[],[],[],0]); e[0].append(P);e[1].append(N);e[2].append(F+e[4]);e[3].append(a);e[4]+=len(P)
    merged[node]={}
    for mat,e in d.items():
        P=np.vstack(e[0]);N=np.vstack(e[1]);F=np.vstack(e[2]);a=np.concatenate(e[3])
        used=np.unique(F); rm=np.zeros(len(P),int); rm[used]=np.arange(len(used))
        merged[node][mat]=(P[used],N[used],rm[F],a[used])
import pickle
pickle.dump((merged,report,dict(PIV=PIV.tolist(),BX=BX,BY=BY)),open('mesh.pkl','wb'))
print(report,'tris',sum(len(v[2]) for n in merged.values() for v in n.values()))
