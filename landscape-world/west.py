"""Atago, looking west. Local coordinates are north, west, height above scene zero."""
from pathlib import Path
from math import sin, cos, radians, hypot, atan2, degrees, tan
import json, random
import cv2
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter1d
from atago import SEA, INK, DARK, BLUE, SLATE, WALL, WOOD, RED
from west_survey import WEST_EYE

WEST=json.loads(Path(__file__).with_name('west.json').read_text())
YAW,DISTANCE,ELEVATION=WEST['peak']
heightmap=RegularGridInterpolator((WEST['north'],WEST['west']),WEST['heights'])

def ground(n,w):
    return SEA+float(heightmap((n,w)))

def ridges(Mesh):
    # Render successive *measured* horizons in depth order. Scale each to a
    # shorter radius about the west eye, keeping the measured elevation angle.
    nx,wy,z=WEST_EYE
    start,rim=WEST['rim']
    for i,(heights,radius) in enumerate(zip(WEST['ridges'],[1800,2300,3000,3770])):
        a=np.arange(-9000,9001,5)
        h=np.array(heights)
        if i==3:
            angles=np.unique(np.r_[a,start+np.arange(len(rim))-9000])
            h=np.interp(angles,a,h)
            mask=(angles>=start-9000)&(angles<start-9000+len(rim))
            h[mask]=np.maximum(h[mask],rim)
            a=angles
        h=gaussian_filter1d(h,.67)
        rows=[]
        m=Mesh()
        for j,(angle,el) in enumerate(zip(a,h)):
            theta=radians(angle/100)
            # Fog-bound fade at the north and south ends of the survey.
            extent=min(1,(9000-abs(angle))/680)
            el-=4*(1-extent)**2
            row=[]
            for t in [0,.34,1]:
                r=radius*(1-.055*t)
                x=nx+r*sin(theta)
                y=wy+r*cos(theta)
                height=z+r*tan(radians(el-t*(4 if i==0 else 2.48)))
                col=(max(0,min(255,round((el+6)*27))),round(255*t),round(255*extent))
                row.append(m.add((x,y,height),col))
            rows.append(row)
        m.grid(rows)
        m.save('western-ridge-'+str(i),smooth=True)

def build_west(Mesh,site,roof,house,trees,stands,rocks):
    """Places are map anchors. The enclosed buildings and gardens are estimates."""
    r=random.Random(1850)
    R=r.uniform
    ridges(Mesh)
    # Preserve the fine relief of the summit. Match the existing summit mesh
    # exactly on its north/south seam and bury the outer skirt below the haze.
    land=Mesh()
    rows=[]
    for n in WEST['north']:
        row=[]
        for w in WEST['west']:
            if w<=6:continue
            row.append(land.add((n,w,ground(n,w)),SLATE))
        rows.append(row)
    # Include the shared 6m seam explicitly.
    for n,row in zip(WEST['north'],rows):
        row.insert(0,land.add((n,6,ground(n,6)),SLATE))
    land.grid(rows)
    land.save('western-ground',smooth=True)

    def anchor(key):
        w,n=WEST['places'][key][:2]
        return n,w,ground(n,w)

    def hall(m,x,y,w,d,h,red=False):
        frame=RED if red else DARK
        m.box(x,y,-2.7,w+1.4,d+1.3,3.5,SLATE)
        m.box(x,y,.75,w+.9,d+.9,.42,INK)
        m.box(x,y,1,w-1.2,d-1.2,h-1,WALL)
        for u in np.linspace(-w/2,w/2,max(5,round(w/2.3))):
            m.box(x+u,y,.92,.25,d+.13,h,frame)
            for side in (-1,1):
                m.box(x+u,y+side*d*.5,h-.42,.62,.61,.57,frame)
        m.box(x,y,h-.81,w+.5,d+.44,.23,INK)
        m.box(x,y,h-.54,w+.87,d+.77,.32,frame)
        m.box(x,y,h-.29,w+1.05,d+.89,.23,WALL)
        for side in (-1,1):
            for u in np.linspace(-.45*w,.45*w,11):
                m.box(x+u,y+side*(d*.5-.52),1.28,w*.073,.21,h*.55,WOOD)
        # Battened end walls and transverse ties are visible from the path.
        for side in (-1,1):
            face=x+side*(w*.5+.025)
            m.box(face,y,1.08,.089,d-.32,h-1.95,WALL)
            for offset in np.linspace(-d*.5+.07,d*.5-.07,6):
                m.box(face+side*.091,y+offset,.85,.22,.21,h-.8,frame)
            for offset in np.linspace(-d*.4,d*.4,5):
                m.box(face+side*.075,y+offset,1.53,.11,d*.156,h*.43,DARK)
                for v in [-.045,0,.045]:
                    m.box(face+side*.148,y+offset+v*d,1.51,.056,.058,h*.43,SLATE)
            for z0 in [1.4,h*.67,h-.88]:
                m.box(face+side*.156,y,z0,.17,d+.34,.117,frame)
            for offset in np.linspace(-d*.5,d*.5,14):
                m.box(face+side*.28,y+offset,h-.32,.75,.16,.225,INK)
                m.box(face+side*.435,y+offset,h-.28,.73,.13,.125,WALL)
        roof(m,x,y,h,w+5,d+4.7,d*.37,BLUE,True)
        for side in (-1,1):
            m.pole((x+side*(w+5)*.5,y-(d+4.7)*.5,h+.115*d*.37),
                   (x+side*(w+5)*.5,y+(d+4.7)*.5,h+.115*d*.37),.134,INK)
        for side in (-1,1):
            ridge=y+side*(d*.5+2.25)
            for s in (-1,1):
                m.pole((x,ridge,h+3.3),(x+s*3.83,ridge,h+.24),.19,DARK)
                points=[m.add(p,WALL) for p in [(x,ridge,h+3.26),(x+s*3.72,ridge,h+.24),(x,ridge,h+.24)]]
                m.f.append(points)
            for j in range(-3,4):
                m.box(x+j*.78,ridge,h+.29,.11,.13,2.86-abs(j)*.6,frame)
        for i in range(4):m.box(x,y-d*.5-1.9+i*.4,-.65,5.4,.53,.92+.21*i,SLATE)

    # NDL 2563382, leaf 19 and Hokusai's view give the formal roof, gate,
    # timbered rest shelters and a tree-lined open court. Dimensions inferred.
    m=Mesh()
    hall(m,0,0,10.8,8.4,5.15,True)
    m.save('atago-honden',[site(5.4,23.3,ground(5.4,23.3),.91)])
    m=Mesh()
    for s in (-1,1):
        for i in [-1,1]:
            for x in [1.76,4.27]:
                m.box(s*x,i*1.64,-.52,.39,.39,5.68,RED)
                m.box(s*x,i*1.64,-.3,.71,.71,.68,SLATE)
        m.box(s*3,0,.22,2.6,2.8,3.8,WOOD)
        for x in np.linspace(2.,4.,8):m.box(x*s,0,.24,.082,3.33,3.62,RED)
    m.box(0,0,3.96,9.7,4,.59,RED)
    m.box(0,0,4.4,10.7,5.28,.21,INK)
    m.box(0,0,4.6,8.9,3.83,2.08,WALL)
    for x in np.linspace(-4.43,4.43,9):m.box(x,0,4.51,.17,4.1,2.38,RED)
    for s in [-1,1]:
        for z in [4.8,5.25]:m.box(0,s*2.5,z,10.3,.15,.115,RED)
        for x in np.arange(-5,5.1,.65):m.box(x,s*2.5,4.52,.083,.082,.83,RED)
    roof(m,0,0,6.68,12.34,7.24,2.91,DARK)
    for side in [-1,1]:
        for y0 in (-1.77,1.77):
            m.box(side*3.03,y0,.36,2.09,.14,3.14,DARK)
            for u in np.linspace(2.1,3.97,12):
                m.box(u*side,y0*1.07,.36,.068,.093,3.17,RED)
        m.box(side*4.56,0,.32,.23,3.85,3.69,RED)
        for offset in [-1.,0.,1.]:m.box(side*4.61,offset,.49,.255,.81,2.97,DARK)
        for z0 in [.31,3.59,4.41]:m.box(side*4.58,0,z0,.32,4.05,.14,INK)
        for offset in (-3.8,-2.67,-1.58,-.51,.51,1.58,2.67,3.8):
            m.box(offset,1.968*side,5.44,.76,.1,.98,DARK)
            for delta in [-.18,0,.18]:
                m.box(offset+delta,2.04*side,5.44,.048,.076,.98,SLATE)
            m.box(offset,2.1*side,6.48,.42,.63,.18,INK)
    m.save('nio-gate',[site(6.,3.9,ground(6.,3.9),.82)])
    m=Mesh()
    for x in [-3.4,0,3.4]:
        for side in (-1,1):
            m.pole((x,side*1.7,-.78),(x,side*1.7,2.85),.083,WOOD)
    for y in (-1.65,1.65):
        m.box(0,y,.48,6.9,.45,.19,WOOD)
        m.box(0,y,2.64,7.4,.14,.22,DARK)
        for z in [1.1,1.87]:m.box(0,y,z,6.8,.064,.069,WOOD)
        for x in np.arange(-3.28,3.32,.17):
            m.box(x,y,.57,.045,.046,.55,WOOD)
    for side in (-1,1):
        for j in range(48):
            x=-3.83+.163*j
            m.pole((x,0,3.68),(x,2.43*side,2.65),.114,(185,153,113),n=5)
        m.pole((-3.92,side*2.45,2.59),(3.92,side*2.45,2.59),.1,WOOD)
        for x in (-2.48,-1.24,0,1.24,2.48):
            y=side*1.91
            m.loft([[(x+cos(a)*radius,y+sin(a)*radius,z) for a in np.arange(10)*np.pi/5]
                   for radius,z in [(.14,2.02),(.245,2.16),(.26,2.34),(.14,2.51)]],RED)
            for z in [2.,2.5]:m.pole((x,y,z),(x,y,z+.066),.15,INK,n=9)
            m.pole((x,y,2.55),(x,y,2.72),.025,WOOD)
    m.pole((-4,0,3.72),(4,0,3.72),.12,DARK)
    for x in [-2.7,0,2.7]:
        m.box(x,0,.53,1.87,1.31,.13,WOOD)
        for dx in (-.71,.71):
            for y in (-.51,.51):m.box(x+dx,y,-.78,.13,.13,1.31,WOOD)
    m.save('tea-shelter',[site(-23,10,ground(-23,10),.9,-6),site(-30,10.8,ground(-30,10.8),.86,-6)])

    # Flank the court with stone lanterns and a short rail as drawn on leaf 19.
    m=Mesh()
    for radius,z,h,c in [(.49,-.62,.84,SLATE),(.346,.22,.2,BLUE),(.194,.42,.87,SLATE),
                          (.41,1.29,.19,DARK),(.31,1.48,.49,WALL),(.51,1.97,.11,INK),(.14,2.39,.26,BLUE)]:
        m.box(0,0,z,radius*2,radius*2,h,c)
    for u in (-.29,.29):
        for v in (-.29,.29):m.box(u,v,1.47,.08,.08,.55,BLUE)
    roof(m,0,0,2.02,1.18,1.18,.38,SLATE,False)
    m.save('stone-lantern',[site(x,y,ground(x,y),s) for x,y,s in [(-2,9.5,.91),(-2,16.4,.91),(10,9,.81),(10,16,.81)]])
    m=Mesh()
    for x in [-1,11]:
        for y in [9.,11.,13.,15.,17.]:
            m.box(x,y,ground(x,y)-.61,.145,.145,1.46,WOOD)
        for y in [9.,11.,13.,15.]:
            for h in [.43,.72]:
                m.pole((x,y,ground(x,y)+h),(x,y+2,ground(x,y+2)+h),.049,WOOD,n=5)
    m.save('precinct-rail')
    for i,(x,y,s) in enumerate([(20,12,1.51),(21,5,1.20),(15,29,1.36),(-4,36,.98),
                                (-26,0,1.23),(-32,19,1.06),(25,20,1.46)]):
        stands[i%4].append(site(x,y,ground(x,y)-.28,s,-82))
    # The west foot is a temple precinct, not a waterfront.
    m=Mesh()
    hall(m,0,0,20,15,6.45)
    hall(m,22.,5.,9.3,8.1,4.32)
    m.box(11.5,1.,-.6,7,3.2,3.78,WOOD)
    roof(m,11.5,1.,3.18,8,4.6,1.25,BLUE,False)
    for x in [-29,36]:
        m.box(x,0,-1,.41,43,3.31,WALL)
        m.box(x,0,2.28,.71,43.2,.28,INK)
    for s in (-1,1):
        m.box(s*14.8,-21.5,-1,24,.4,3.36,WALL)
        m.box(s*14.8,-21.5,2.34,24,.79,.31,DARK)
        m.box(s*2.51,-21.5,-.31,.47,.54,4.59,WOOD)
    roof(m,0,-21.5,4.12,7.56,4.8,2.25,DARK)
    m.save('tentokuji',[site(*anchor('4-129'),1.,-7)])
    for j in range(32):
        n,w,_=anchor('4-129')
        x=n+R(-31,32); y=w+R(-16,22)
        if abs(x-n)<15 or (x>n+10 and y>w-2):continue
        trees[j%3].append(site(x,y,ground(x,y)-.26,R(.78,1.55),R(0,360)))

    # A belt of enclosed plots with stone memorials, informed by the
    # early-Meiji view in Minato's illustrated history, fig. 5-10-1.
    memorial=Mesh()
    for w,h,z in [(1.21,.73,-.48),(.97,.18,.25),(.78,.32,.43),(.48,1.19,.75),(.59,.12,1.94)]:
        memorial.box(0,0,z,w,w,h,SLATE if z!=.25 else DARK)
    graves=[]
    for row in range(7):
        for col in range(18):
            x=-94+col*3.5
            y=96+row*3.14
            graves.append(site(x,y,ground(x,y),.6+.5*((col+row*5)%7)/7))
    memorial.save('tentokuji-memorials',graves)
    fence=Mesh()
    for y in [94,105,117]:
        for x in range(-96,-32,4):
            fence.box(x,y,ground(x,y)-.41,.16,.16,1.65,BLUE)
            for h in [.46,1.08]:
                fence.pole((x,y,ground(x,y)+h),(x+4,y,ground(x+4,y)+h),.067,BLUE,n=4)
    fence.save('tentokuji-fences')
    # Walled residences use the labelled sites, with compact outbuildings
    # around a courtyard. Leave the lanes between the mapped blocks open.
    compounds=[]
    for k,(w,n,label,category) in WEST['places'].items():
        if category!='屋敷地' or not 177<w<1100 or abs(n)>920:continue
        if any(hypot(n-x,w-y)<54 for x,y in compounds):continue
        compounds.append((n,w))
        m=Mesh()
        for x,y,ww,dd in [(0,3,20,9),(-11,-8,9,6),(12,-7,7,7),(1,-19,42,5.1)]:
            z=ground(n+x,w+y)-ground(n,w)
            m.box(x,y,z-6.5,ww,dd,10.8,WALL)
            m.box(x,y,z-6.48,ww+.08,dd+.08,8.36,DARK)
            for u in np.arange(-ww/2+1.4,ww/2,3.34):
                m.box(x+u,y,z+2.5,1.36,dd+.22,1.,INK)
            roof(m,x,y,z+4.3,ww+1.82,dd+1.82,2.6,DARK,False)
        m.save('residence-'+k,[site(*anchor(k))])
        edge=random.Random(k)
        for i in range(15):
            x=n+edge.choice([-1,1])*edge.uniform(22,35)
            y=w+edge.uniform(-26,23)
            trees[i%3].append(site(x,y,ground(x,y)-.34,edge.uniform(.49,1.16),edge.uniform(-180,180)))

    # Sample house sites only in the extracted machiya footprints.
    polys=[np.array(a,np.float32) for a in WEST['machiya']]
    locations=[[] for _ in range(4)]
    for n in range(-950,960,13):
        for w in range(96,1130,12):
            if not any(cv2.pointPolygonTest(p,(-w,n),False)>=0 for p in polys):continue
            if any(abs(n-x)<29 and abs(w-y)<26 for x,y in compounds):continue
            if abs(n+66)<40 and abs(w-148)<29:continue
            q=R(.7,.95)
            u=n+1.3*sin(.19*w+.12*n)
            v=w+1.5*cos(.15*n+.23*w)
            if (n+3*w)%11==0:
                trees[n%3].append(site(u,v,ground(u,v)-.21,q*1.1))
            else:
                turn=90 if (n//43+w//37)%4==0 else 0
                locations[r.randrange(4)].append(site(u,v,ground(u,v)-.15,q,R(-8,8)+turn))
    for k,sites in enumerate(locations):house(k).save('machiya-west-'+str(k),sites)
    # Hillside cover is inferred; retain open ground around the lodges.
    # Low service buildings and groves soften the edges of the mapped plots.
    wood=Mesh()
    wood.box(0,0,-2.3,9,5,5.43,WALL)
    wood.box(0,0,-2.42,9.13,5.09,3.9,WOOD)
    roof(wood,0,0,3.08,10.56,6.6,1.85,BLUE,False)
    wings=[]
    filler=random.Random(1122)
    for n,w in compounds:
        for side in (-1,1):
            for j in range(3):
                u=n+side*(24+j*.54)
                v=w+12*j-10
                wings.append(site(u,v,ground(u,v),filler.uniform(.79,1.04),90))
    wood.save('residence-wings',wings)
    for i in range(1650):
        n,w=R(-1090,1090),R(74,1180)
        if (abs(n+66)<38 and abs(w-148)<25) or any(abs(n-x)<18 and abs(w-y)<16 for x,y in compounds):continue
        if any(cv2.pointPolygonTest(p,(-w,n),False)>=0 for p in polys):continue
        trees[i%3].append(site(n,w,ground(n,w)-.43,R(.52,1.47),R(0,360)))
    # Small-scale vegetation in the middle distance, with varied canopy
    # heights. Keep the mapped streets and temple precinct open.
    for i in range(130):
        n,w=filler.uniform(-1040,1040),filler.uniform(135,1120)
        for j in range(8):
            x,y=n+filler.uniform(-32,32),w+filler.uniform(-26,26)
            if abs(x+66)<35 and abs(y-148)<30:continue
            if any(abs(x-X)<24 and abs(y-Y)<23 for X,Y in compounds):continue
            if any(cv2.pointPolygonTest(p,(-y,x),False)>=0 for p in polys):continue
            trees[i%3].append(site(x,y,ground(x,y)-.33,filler.uniform(.55,1.2),filler.uniform(0,360)))
    # Short groves under tall trees give the slopes a broken ink silhouette.
    thicket=Mesh()
    for index in range(6):
        x,y=filler.uniform(-3.2,3.2),filler.uniform(-2.5,2.5)
        thicket.loft([[(x+radius*cos(a),y+radius*sin(a),z+filler.uniform(-.31,.31))
                       for a in np.arange(9)*np.pi*2/9]
                      for radius,z in [(1.32,-1.84),(1.86,.15),(1.46,.94),(.56,1.77)]],
                      lambda i,j: [(24,52,79),(42,71,95),(55,90,111),(97,119,126)][i])
    undergrowth=[]
    for group in trees:
        for item in group:
            x,y,z=item['position']
            if y<90 or abs(x)>1070 or y>1160:continue
            for j in range(2):
                u,v=x+filler.uniform(-5.,5.),y+filler.uniform(-5.,5.)
                undergrowth.append(site(u,v,ground(u,v),filler.uniform(.72,1.24),filler.uniform(0,360)))
    thicket.save('woodland',undergrowth)
    for i in range(247):
        n,w=R(-155,140),R(19,95)
        if abs(n+10)<34 and w<68:continue
        if abs(n+10+.36*(w-32))<.32*(w-32):continue
        trees[i%3].append(site(n,w,ground(n,w)-.42,R(.32,1.2),R(-180,180)))
    for k,(x,y,s) in enumerate([(-26,48,1.06),(-3,49,1.03),(-38,57,1.44),(25,37,1.16),
                                (-47,27,.89),(37,18,.98),(-33,2,1.07),(-22,34,.62)]):
        stands[k%4].append(site(x,y,ground(x,y)-.29,s,degrees(atan2(x+10,32-y))))
    for _ in range(122):
        x,y=R(-92,88),R(18,88)
        if abs(x+10)<16 and y<45:continue
        q=R(.092,.41)
        rocks.append(site(x,y,ground(x,y)-2.5*q,q,R(-180,180)))
