"""Source geometry for 幕末・愛宕山遠望. Z up, X north, Y west."""
from pathlib import Path
import json, hashlib, math, random, subprocess
from math import sin, cos, pi, tau
from pines import grove_tree
from west import build_west,YAW,WEST_EYE
from hill import build_hill,ink_pine
from atago import PLAIN,district,anchor
import numpy as np


ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent / 'web/public/landscape.webp'
PIN = '7f3a76239d491c4449cd833abd1d2b599fd5176cbc4f39806c852d98831f770d'
assert hashlib.sha256(SRC.read_bytes()).hexdigest() == PIN
out = ROOT/'build'
(out/'mesh').mkdir(parents=True, exist_ok=True)
rng = random.Random(1918)
R = rng.uniform
INK=(23,51,78)
DARK=(33,65,94)
BLUE=(64,96,123)
SLATE=(91,121,145)
PALE=(163,178,179)
PAPER=(252,234,204)
IVORY=(240,221,189)
RED=(176,69,43)
H=8.
def mix(a,b,u):
    return tuple(round(i+(j-i)*max(0,min(1,u))) for i,j in zip(a,b))
def site(x,y,z,scale=1,yaw=0):
    return dict(position=[x,y,z],scale=scale,yaw_degrees=yaw)

objects={}
class Mesh:
    def __init__(self):
        self.v,self.f,self.c=[],[],[]
    def add(self,p,c):
        self.v.append(p)
        self.c.append(c)
        return len(self.v)-1
    def quad(self,a,b,c,d):
        self.f.extend([(a,b,c),(a,c,d)])
    def grid(self,rows):
        for a,b in zip(rows,rows[1:]):
            for j in range(len(a)-1):
                self.quad(a[j],a[j+1],b[j+1],b[j])
    def loft(self,rings,c,cap=True):
        rows=[]
        for i,ring in enumerate(rings):
            ids=[self.add(p,c(i,j) if callable(c) else c) for j,p in enumerate(ring)]
            rows.append(ids+[ids[0]])
        self.grid(rows)
        if cap:
            for ids in (rows[0][-2::-1],rows[-1][:-1]):
                for j in range(1,len(ids)-1):
                    self.f.append((ids[0],ids[j],ids[j+1]))
    def box(self,x,y,z,w,d,h,c):
        self.loft([[(x+i*w/2,y+j*d/2,k) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                   for k in (z,z+h)],c)
    def pole(self,a,b,r,c,r2=None,n=6):
        a,b=np.array(a),np.array(b)
        u=b-a
        u=u/np.linalg.norm(u)
        v=np.cross(u,[1,0,0] if abs(u[0])<.8 else [0,1,0])
        v/=np.linalg.norm(v)
        w=np.cross(u,v)
        self.loft([[p+s*(v*cos(tau*j/n)+w*sin(tau*j/n)) for j in range(n)]
                   for p,s in [(a,r),(b,r2 or r)]],c)
    def save(self,name,sites=None,smooth=False):
        assert name not in objects
        if sites==[]: return
        verts=np.array(self.v).round(6)
        faces=np.array(self.f)
        a,b,c=verts[faces].transpose(1,0,2)
        assert np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-11),name
        if sites is None:
            origin=((verts.min(0)+verts.max(0))/2).round(5)
            verts=(verts-origin).round(6)
            sites=[site(*origin)]
        packet=dict(version='astrally.world-mesh/1',vertices=verts.tolist(),
                    faces=faces.tolist(),colors_srgb=np.clip(self.c,0,255).astype(int).tolist())
        raw=json.dumps(packet,separators=(',',':'),allow_nan=False).encode()
        file='mesh/'+name+'.json'
        (out/file).write_bytes(raw)
        objects[name]=dict(type='geometry.mesh',source=dict(file=file,sha256=hashlib.sha256(raw).hexdigest()),
                           smooth=smooth,sites=sites,roughness=.87)
        print(name,len(verts),len(faces),len(sites),flush=True)

def roof(m,x,y,z,w,d,h,col,detail=True):
    # Concave roof planes overhanging the plaster. Upturned hips and a capped ridge.
    def p(u,v):
        return x+u*w*.5*(1-.31*v),y+d*.5*(1-v),z+h*(.85*v+.15*v*v+.115*u**4)
    def at(u,v,side):
        X,Y,Z=p(u,v)
        return X,y+side*(Y-y),Z
    for side in (-1,1):
        rows=[]
        for v in [0,.4,1]:
            rows.append([m.add(at(u,v,side),mix(col,PALE,.24*v+(side+1)*.04)) for u in [-1,-.6,0,.6,1]])
        m.grid(rows)
        for a,b in zip([-1,-.6,0,.6],[-.6,0,.6,1]):
            m.pole(at(a,0,side),at(b,0,side),.119,INK,n=4)
        if detail:
            for u in np.linspace(-.93,.93,max(7,int(w*1.7))):
                for a,b in [(0,.4),(.4,1)]:
                    m.pole(at(u,a,side),at(u,b,side),.033,mix(col,PALE,.47),n=3)
    for side in [-1,1]:
        t=[m.add(at(side,v,s),DARK) for s,v in [(-1,0),(1,0),(1,1)]]
        m.f.append(t)
        m.pole(at(side,0,1),at(side,0,-1),.11,INK,n=4)
        for i in [-1,1]:m.pole(at(side,0,i),at(side,1,i),.1,INK,n=4)
    for a,b in zip([-1,-.6,0,.6],[-.6,0,.6,1]):
        m.pole(p(a,1),p(b,1),.17,INK,n=5)

def house(k):
    m=Mesh()
    w,d,h=[(9.5,6,4.5),(9.4,6.4,5.15),(9,6.5,3.2),(9.8,6,4)][k]
    m.box(0,0,-1.28,w,d,h+1.28,[IVORY,(223,203,172),PAPER,PALE][k])
    for z in [.1,h*.48,h-.14]:m.box(0,0,z,w+.13,d+.13,.15,DARK)
    for x in np.linspace(-w/2,w/2,6):
        m.box(x,0,0,.18,d+.2,h,DARK)
    for side in [-1,1]:
        # End bays need their own timber and shoji rather than a solid post.
        end=side*(w/2+.107)
        m.box(end,0,h*.12,.05,d-.17,h*.82,mix(IVORY,PALE,k*.18))
        for t in (-1.85,0,1.85):
            m.box(end+side*.05,t,h*.57,.08,1.48,h*.28,BLUE)
            for q in (-.41,.0,.41):
                m.box(end+side*.102,t+q,h*.6,.055,.29,h*.21,IVORY)
        for t in (-2.8,-.92,.92,2.8):
            m.box(end+side*.05,t,0,.14,.14,h,DARK)
        m.box(end+side*.07,0,h*.45,.16,d,.21,BLUE)
        y=side*(d/2+.01)
        for x in np.linspace(-w*.4,w*.4,5):
            m.box(x,y,h*.59,w*.148,.08,h*.28,DARK)
            for j in [-.53,0,.53]:
                m.box(x+j,y+side*.05,h*.62,.29,.05,h*.2,IVORY if k==1 else SLATE)
        if k in (0,3):
            m.box(0,y,h*.435,w+1,1.8,.2,BLUE)
            for j in range(6):
                m.box((j-2.5)*1.39,y+side*.85,h*.435-.62,1.33,.08,.63,RED if k==0 else BLUE)
        for j in range(11):
            m.box((j-5)*.78,y+side*.084,.13,.095,.15,h*.42,BLUE)
        m.box(0,y+side*.12,.07,1.56,.12,h*.41,DARK)
        m.box(.06,y+side*.195,.08,.09,.06,h*.4,IVORY)
    roof(m,0,0,h,w+1.55,d+1.55,2.18,[DARK,BLUE,SLATE,(58,82,109)][k])
    return m

def town():
    trees=[[] for _ in range(3)]
    district(Mesh,site,roof,house,trees)
    rocks=[]
    stands=build_hill(Mesh,site,trees,rocks)
    build_west(Mesh,site,roof,house,trees,stands,rocks)
    rock=Mesh()
    rock.loft([[(cos(j*tau/13)*w*R(.9,1.09),sin(j*tau/13)*w*.87*R(.88,1.12),h+R(-.38,.38))
               for j in range(13)] for w,h in [(7,-3),(6,.4),(4,3.5),(1.5,5)]],
              lambda i,j:mix(INK,PALE,R(.04,.65)+.065*i))
    rock.save('boulders',rocks)
    for i,sites in enumerate(trees):grove_tree(i,Mesh).save('pine-'+str(i),sites)
    for k,sites in enumerate(stands):
        ink_pine(Mesh,k).save('black-pine-'+str(k),sites)
def write_recipe():
    cameras={
        'main':(WEST_EYE,[-10+sin(math.radians(YAW))*100,32+cos(math.radians(YAW))*100,5.4],45),
        'fuji':(WEST_EYE,[-10+sin(math.radians(YAW))*100,32+cos(math.radians(YAW))*100,9.7],110),
        'tentokuji':(WEST_EYE,[-66,148,-4],57),
        'edo':([0,-6,H],[0,-220,PLAIN+7],29),
        'katagiri':([-2,-5,H],[*anchor('4-329'),PLAIN+5],59),
        'makino':([0,-6,H],[*anchor('4-330'),PLAIN+6],59)}
    recipe=dict(version='astrally.world/2',seed=1918,duration=1,chunk_m=128,generators=objects,
        environment=dict(sky=[.978,.825,.607],sun=[.5,1,.5],sun_color=[1,.84,.66],power=1,fog=.00052),
        cameras={k:dict(position=p,target=t,lens_mm=l) for k,(p,t,l) in cameras.items()})
    (out/'world.json').write_text(json.dumps(recipe,indent=2))
if __name__=='__main__':
    town()
    write_recipe()
    for cmd in [['generate','world.json','--plan'],['generate','world.json','-o','world'],['simulate','world']]:
        with (out/('plan' if '--plan' in cmd else cmd[0])).with_suffix('.json').open('w') as f:
            subprocess.run(['astrally','--json','world',*cmd],cwd=out,check=True,stdout=f)
