"""Late-Edo view east from Atagoyama. Survey frame: X north, -Y east.
Distances in metres. Polygon and point data, credits and hashes in atago.json.
The western survey and its sight lines are in west.py.
"""
from pathlib import Path
from math import sin, cos, radians, atan2, degrees, hypot
import json, random
import cv2
import numpy as np
from astrally.procedural.profiles import packet_faces

DATA=json.loads(Path(__file__).with_name('atago.json').read_text())
SEA=8.-1.7-DATA['east_profile_m'][0]
PLAIN=SEA+4.85
COLORS=[(22,49,77),(39,68,95),(65,94,125),(110,134,151)]
INK,DARK,BLUE,SLATE=COLORS
WALL=(244,228,196)
WOOD=(70,66,66)
RED=(166,73,47)

def terrain(e):
    return SEA+float(np.interp(e/DATA['step_m'],np.arange(len(DATA['east_profile_m'])),DATA['east_profile_m']))

def anchor(key):
    east,north=DATA['places'][key][:2]
    return north,-east

def district(Mesh,site,roof,house,trees):
    rnd=random.Random(1863)
    R=rnd.uniform
    coast=DATA['coast'][0]
    # The shoreline doubles back around the Hama estate. Triangulate
    # the concave land polygon before adding the vertical edge of the shore.
    land=Mesh()
    boundary=[[34,1740],[2580,1740],*coast,[574,-1740],[34,-1740]]
    for e,n in boundary:land.add((n,-e,PLAIN),(216,203,177))
    land.f.extend(packet_faces(land.v,[list(range(len(boundary)))]))
    for i,(e,n) in enumerate(boundary):
        j=land.add((n,-e,SEA-.4),SLATE)
        if i:land.quad(i-1,i,j,j-1)
    land.save('atago-plain')
    bay=Mesh()
    bay.grid([[bay.add((n,-e,SEA),BLUE) for n in [-4400,4400]] for e in (260,4900)])
    bay.save('edo-bay')
    shore=np.array([[34,1740],[2580,1740],*coast,[574,-1740],[34,-1740]],np.float32)
    def inland(e,n):
        return cv2.pointPolygonTest(shore,(float(e),float(n)),True)>14

    def lodge(m,x,y,w,d,h,tone=BLUE,tiles=False):
        m.box(x,y,0,w,d,h,WALL)
        m.box(x,y,.07,w+.12,d+.12,.53,DARK)
        m.box(x,y,h-.33,w+.23,d+.23,.32,INK)
        for a in np.linspace(-w*.44,w*.44,max(2,int(w/2.1))):
            m.box(x+a,y,h*.39,.88,d+.15,h*.38,DARK)
        if tiles:
            for k in np.linspace(-w*.5,w*.5,max(2,int(w/1.7))):
                m.box(x+k,y,0,.125,d+.24,h,DARK)
            m.box(x,y,h*.3,w+.18,d+.3,.14,DARK)
        roof(m,x,y,h,w+2.1,d+2.1,min(6.,d*.37),tone,tiles)

    def row(m,x,y,length,d=6.4,high=True,tiles=False):
        # White upper storey, dark lower siding and repeated square openings,
        # read from the continuous omote-nagaya in Beato's photograph.
        h=5.35 if high else 3.16
        m.box(x,y,-.07,length,d,h,WALL)
        m.box(x,y,0,length+.06,d+.06,h*.46,WOOD)
        m.box(x,y,h*.44,length+.48,d+.47,.16,INK)
        m.box(x,y,h-.23,length+.21,d+.15,.19,DARK)
        for a in np.linspace(1.9,length-1.9,max(2,int(length/3.7))):
            m.box(x-length/2+a,y,.57*h,1.77,d+.15,h*.25,INK)
        if tiles:
            # Recessed lattices under the eave, tiled drip edge and stone sill.
            m.box(x,y,.02,length+.36,d+.33,.27,SLATE)
            m.box(x,y,h-.46,length+.44,d+.43,.15,BLUE)
            for a in np.linspace(1.9,length-1.9,max(2,int(length/3.7))):
                for u in (-.72,-.36,0,.36,.72):
                    m.box(x-length/2+a+u,y,.565*h,.052,d+.204,h*.26,SLATE)
            for a in np.arange(-length/2+.39,length/2,.85):
                m.box(x+a,y,.31,.049,d+.14,h*.36,BLUE)
        roof(m,x,y,h,length+1.2,d+1.35,2.1,DARK,tiles)

    def wing(m,x,y,w,d):
        m.box(x,y,0,w,d,4.6,WALL)
        m.box(x,y,0,w+.16,d+.1,2.24,DARK)
        for a in np.arange(-d/2+2,d/2-1,4):m.box(x,y+a,2.82,w+.14,1.82,1.18,INK)
        for side in [-1,1]:
            rows=[[m.add((x+u*side,y+v*(d/2+1),z),c) for v in (-1,1)]
                  for u,z,c in [(w*.5+.72,4.55,INK),(w*.33,5.15,BLUE),(0,6.74,SLATE)]]
            m.grid(rows)
        m.box(x,y,6.7,.33,d+2.25,.23,INK)

    def compound(w,d,variant,detail):
        m=Mesh()
        row(m,0,d*.5-3.65,w-1.1,tiles=detail)
        row(m,0,-d*.5+3.65,w-1.1,high=False,tiles=detail)
        for s in (-1,1):wing(m,s*(w*.5-3.6),0,6,d-14)
        # An open forecourt separates the front longhouse and main hall.
        u=1 if variant%2 else -1
        lodge(m,-u*w*.096,-d*.055,w*.38,11.5,4.65,BLUE,detail)
        lodge(m,u*w*.184,-d*.16,w*.16,d*.27,4.34,DARK,detail)
        lodge(m,-u*w*.185,-d*.251,w*.26,8.,3.67,SLATE,detail)
        lodge(m,u*w*.205,d*.216,w*.19,7.7,4.04,SLATE,detail)
        # A lower covered passage and a projecting gate.
        m.box(0,-.157*d,0,3,.17*d,3.1,DARK)
        m.box(0,-.157*d,3.1,4.1,.17*d,.32,BLUE)
        gx=-u*w*.26
        m.box(gx,d*.5-.12,0,5.6,1.04,3.87,INK)
        for s in (-1,1):m.box(gx+2.51*s,d*.5+.26,0,.33,.63,4.3,WOOD)
        if detail:
            for s in (-1,1):
                m.box(gx+1.09*s,d*.5+.447,.14,2.09,.15,3.22,WOOD)
                m.box(gx+1.09*s,d*.5+.58,.9,2.1,.14,.18,INK)
                m.box(gx+1.09*s,d*.5+.58,2.6,2.1,.14,.16,INK)
                m.box(gx+2.84*s,d*.5+.68,0,.36,.42,4.45,BLUE)
            m.box(gx,d*.5+.56,3.56,6.55,.41,.34,INK)
            m.box(gx,d*.5+.72,0,6.03,.94,.17,SLATE)
            for s in (-1,1):
                m.pole((gx,d*.5+2.6,5.78),(gx+s*3.66,d*.5+2.6,4.15),.135,DARK)
                g=[m.add(p,WALL) for p in [(gx,d*.5+2.48,5.68),(gx+s*3.59,d*.5+2.48,4.18),(gx,d*.5+2.48,4.18)]]
                m.f.append(g)
        roof(m,gx,d*.5+.36,4.19,7.9,4.27,1.54,BLUE,detail)
        return m

    # Labels in the NDL print, cross-checked with the Minato City history.
    # These are representative points; approximate parcel sizes are estimates.
    estates=[('makino','4-330',78,102),('katagiri','4-329',76,99),('matsudaira','4-328',161,127)]
    for i,(name,key,w,d) in enumerate(estates):
        x,y=anchor(key)
        compound(w,d,i,True).save(name,[site(x,y,PLAIN)])
        for j in range(8):
            u=1 if i%2 else -1
            trees[j%3].append(site(x-u*R(.17,.3)*w,y+R(.09,.27)*d,PLAIN,R(.53,1.16),R(0,360)))

    # Other estates are seeded at map labels. Keep a gap at the edges of
    # the principal three plots, reuse small nagaya in the hatamoto district.
    occupied=[(*anchor(key),w*.5,d*.5) for _,key,w,d in estates]
    def reserve(x,y,w,h):
        if any(abs(x-X)<w+u+1 and abs(y-Y)<h+v+1 for X,Y,u,v in occupied):return False
        occupied.append((x,y,w,h))
        return True
    groups=[[],[]]
    for key,(e,n,label,kind) in DATA['places'].items():
        if kind!='屋敷地' or e<90 or e>1370 or abs(n)>990 or not inland(e,n):continue
        for size in (1.22,.97,.71):
            if reserve(n,-e,28*size,34*size):
                groups[rnd.randrange(2)].append(site(n,-e,PLAIN,size))
                break
    for i,group in enumerate(groups):
        compound(56,68,i,False).save('yashiki-'+str(i),group)

    # The smaller Buddhist precincts along the base of the hill.
    shrine=Mesh()
    lodge(shrine,0,0,8.35,10.8,3.22,DARK,True)
    shrine.save('atago-temples',[site(*anchor('4-'+str(i)),PLAIN,.98,8) for i in range(112,127)])
    temple=Mesh()
    lodge(temple,0,0,53,38,12,BLUE,False)
    roof(temple,0,0,15,55,43,14,DARK,False)
    temple.box(0,18,0,19,12,8.4,WOOD)
    roof(temple,0,18,8.4,23,16,5,DARK,False)
    temple.save('tsukiji-honganji',[site(*anchor('2-243'),PLAIN)])

    blocks=[np.asarray(p,np.float32) for p in DATA['machiya']]
    def merchant(e,n):
        return any(cv2.pointPolygonTest(poly,(float(e),float(n)),False)>=0 for poly in blocks)
    dwellings=[[] for _ in range(4)]
    small=[]
    for n in range(-990,1001,16):
        # Atago-shita and the next two lanes are left open between blocks.
        for e in range(105,1200,19):
            if not inland(e,n) or abs(n+496)<235 and e>1115:continue
            if abs(e-552)<9 or abs(n-65)<6 or abs(n+276)<6:continue
            x=n+R(-1.4,1.4)
            y=-e+R(-1.2,1.2)
            if not reserve(x,y,6.65,7.25):continue
            if rnd.random()<.15:
                trees[rnd.randrange(3)].append(site(x,y,PLAIN,R(.78,1.68),R(0,360)))
            elif merchant(-y,x):
                dwellings[rnd.randrange(4)].append(site(x,y,PLAIN,R(.92,1.12),R(-4,4)))
            else:
                small.append(site(x,y,PLAIN,R(.81,1.04),rnd.choice([0,0,90])))
    m=Mesh()
    lodge(m,0,0,11.5,8.1,4.14,BLUE)
    row(m,0,6.39,12.54,3.37,False)
    m.save('hatamoto',small)
    # Retain the rest of the CODH machiya polygons at lower detail in the haze.
    far=[]
    for e in range(1208,2490,22):
        for n in range(-1200,1200,22):
            if inland(e,n) and merchant(e,n) and hypot(e-2124,n-203)>55:
                far.append(site(n,-e,PLAIN,R(.9,1.39)))
    farhouse=Mesh()
    farhouse.box(0,0,0,16,13,4,WALL)
    roof(farhouse,0,0,4,18,15,3,BLUE,False)
    farhouse.save('distant-tiles',far)
    for k,group in enumerate(dwellings):house(k).save('machiya-'+str(k),group)

    # Model a narrow tree belt along the perimeter walls, preserving the entrance.
    planting=random.Random(72)
    for key,w,d in [(record[1],record[2],record[3]) for record in estates]:
        x,y=anchor(key)
        for i in range(16):
            lateral=planting.choice([-1,1])*(w/2-planting.uniform(9,14))
            trees[i%3].append(site(x+lateral,y+planting.uniform(-d*.32,d*.32),PLAIN,
                                     planting.uniform(.67,1.32),planting.uniform(0,360)))
    # The enclosed garden on the shoreline is labelled 浜御殿 in the print.
    hx,hy=anchor('4-073')
    garden=Mesh()
    garden.box(0,0,-.12,264,244,.28,SLATE)
    lodge(garden,0,0,21,12,5,DARK)
    garden.save('hama-goten',[site(hx,hy,PLAIN)])
    for j in range(160):
        n=hx+R(-122,122)
        e=-hy+R(-111,111)
        if inland(e,n) and hypot(n-hx,e+hy)>19:
            trees[j%3].append(site(n,-e,PLAIN,R(.66,1.8),R(-180,180)))

    # West edge of the skyline reads as a continuous roof field in the photograph.
    for i in range(169):
        x=R(-920,920)
        e=R(67,92)
        if abs(x)>112:trees[i%3].append(site(x,-e,PLAIN,R(.72,1.62),R(0,360)))
    # Tiny pale sails over the bay, as in the NDL view from the summit.
    vessel=Mesh()
    vessel.box(0,0,-1,16,4,2.3,INK)
    vessel.pole((0,0,1),(0,0,22),.35,DARK)
    vessel.box(.3,.23,3,9,.24,17,WALL)
    vessel.save('offshore-sails',[site(n,-e,SEA,q) for e,n,q in
        [(1760,-1080,1.1),(2080,-990,.76),(2460,-607,1.24),(1960,-892,.9),(2820,-357,.86),(1475,-1192,.8)]])
