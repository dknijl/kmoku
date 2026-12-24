"""Vegetation and local terrain connecting the west and east outlooks."""
from math import sin, cos, exp, hypot, atan2, degrees
import random
import numpy as np
from scipy.interpolate import CubicSpline

from atago import terrain,PLAIN
from west import ground,WEST

def ease(lo,hi,x):
    t=min(1,max(0,(x-lo)/(hi-lo)))
    return t*t*(3-2*t)

def crest(x,y):
    # Near the crown join the eastern transect to the sampled western grid.
    if y>=6:return ground(x,y)
    t=-y
    base=terrain(t)
    base+=(PLAIN-.4-base)*ease(43,55,t)
    # Use a broad falloff laterally, so the crest is not extruded into
    # the distance. Join the surveyed ground to the same plain at -55m.
    start=ground(x,0)
    lateral=start+(PLAIN-.4-start)*ease(0,54,t)
    blend=ease(8,34,abs(x))
    east=base*(1-blend)+lateral*blend
    cross=ease(-6,0,t)
    return ground(x,max(0,y))*(1-cross)+east*cross

def build_hill(Mesh,site,trees,rocks):
    rng=random.Random(1853)
    R=rng.uniform
    # A denser mesh under the observer lets the surface roll into both flanks.
    xs=WEST["north"]
    ys=np.unique(np.r_[np.arange(-70,-48,4),np.arange(-48,-15,.75),np.arange(-15,6.1,.75)])
    land=Mesh()
    land.grid([[land.add((x,y,crest(x,y)),(58,87,112)) for x in xs] for y in ys])
    land.save('bluff',smooth=True)
    meadow=Mesh()
    for i in range(24):
        a=R(-1.3,1.3)
        x,y=R(-.44,.44),R(-.28,.28)
        dx,dy=cos(a)*R(-.41,.41),sin(a)*R(-.4,.4)
        h=R(.23,.72)
        color=rng.choice([(37,65,96),(85,111,126),(52,81,104)])
        f=[meadow.add((x+dx*t*t+u*w,y+dy*t*t,z),color)
            for t,w,z in [(0,.022,-.37),(.56,.014,.46*h)] for u in [-1,1]]
        meadow.quad(f[0],f[1],f[3],f[2])
        meadow.f.append((f[2],f[3],meadow.add((x+dx,y+dy,h),color)))
    patches=[]
    # Vary the density in drifts, leaving bare streaks on the crest.
    for i in range(980):
        if not i%8: cx,cy=R(-63,63),R(-50,5)
        x,y=cx+R(-2.6,2.6),cy+R(-1.28,1.28)
        if hypot(x,y+3)<6. or abs(x)<6:continue
        patches.append(site(x,y,crest(x,y)-.14,R(.46,1.05),R(0,360)))
    meadow.save('ridge-grass',patches)

    # Clear the eastern view as in the panorama. Keep foliage on the flanks.
    for _ in range(550):
        x,y=R(-209,209),R(-48,-7)
        if abs(x)<max(32,-1.07*y):continue
        q=R(.19,1.12)
        trees[rng.randrange(3)].append(site(x,y,crest(x,y)-.52,q,R(-175,175)))
    for _ in range(130):
        x,y=R(-74,74),R(-38,-23)
        if abs(x)<-y*.44:continue
        trees[rng.randrange(3)].append(site(x,y,crest(x,y)-.42,R(.19,.59),R(-175,175)))
    for _ in range(305):
        x,y=R(-90,90),R(-42,2)
        if hypot(x,y+4)<16 or abs(x)<21:continue
        q=R(.13,.62)
        rocks.append(site(x,y,crest(x,y)-2.15*q,q,R(0,360)))
    for side in [-1,1]:
        for i in range(64):
            x=side*R(10,52)
            y=sin(.28*x)*1.7+R(-1,1) + (-8.4 if i%2 else 2.7)
            q=R(.076,.36)
            rocks.append(site(x,y,crest(x,y)-2.47*q,q,R(-180,180)))
    # Individual foreground pines have actual fans of needles and gnarled limbs.
    specimens=[(-37,-30,1.32),(33,-24,1.27),
               (-34,-8,.89),(41,-10,1.09),(56,-22,1.26),(-56,-14,.85),
               (-51,-44,1.26),(48,-43,1.8)]
    stands=[[] for _ in range(4)]
    specimens.extend([(17.2,-25,1.12),(-18.1,-26,1.18)])
    for i,(x,y,s) in enumerate(specimens):
        stands[i%4].append(site(x,y,crest(x,y)-.64,s,degrees(atan2(x,-y))))
    # Branches and hedges observed along the lower corners of the panorama.
    verge=random.Random(264)
    for side in (-1,1):
        for i in range(34):
            x=side*verge.uniform(7.2,26)
            y=verge.uniform(-24,-19.5)
            trees[i%3].append(site(x,y,crest(x,y)-.67,verge.uniform(.12,.36),verge.uniform(0,360)))
    return stands

def ink_pine(Mesh,k):
    """Tapered stems, forked branch tips and sprays with carved negative spaces."""
    r=random.Random(705+k)
    R=r.uniform
    tree=Mesh()
    ink=(23,48,77)
    def stem(points,radii):
        rings=[]
        # Continuous centreline, fluted bark and a narrowing tip.
        knots=np.arange(len(points))
        t=np.linspace(0,len(knots)-1,5*(len(knots)-1)+1)
        path=CubicSpline(knots,points,bc_type='natural')(t)
        widths=np.interp(t,knots,radii)
        for i,p in enumerate(path):
            v=path[min(len(path)-1,i+1)]-path[max(i-1,0)]
            v/=np.linalg.norm(v)
            a=np.cross(v,[0,1,0])
            a/=np.linalg.norm(a)
            b=np.cross(v,a)
            p=p+a*widths[i]*.115*sin(i*2.13+k)
            rings.append([p+widths[i]*(1+.091*sin(5*u+1.56*i))*(a*cos(u)+b*sin(u))
                          for u in np.arange(12)*(np.pi/6)+.21*sin(.61*i)])
        def bark(i,j):
            facing=sin(-j*np.pi/6)
            ridge=.5+.48*sin(2.39*j+.39*i)
            amount=max(0.,facing)*(.3+.7*ridge)*min(1,widths[i]*6)
            return (23+192*amount,48+160*amount,77+104*amount)
        tree.loft(rings,bark)
    def spray(p,scale,slant):
        a0=R(-.42,.42)
        for j in range(15):
            a=slant+(j/14-.5)*2.64+R(-.064,.064)
            d=scale*R(.68,1.18)
            tint=r.choice([ink,(31,56,85),(39,69,99),(47,77,108)])
            offset=R(-.2,.2)
            points=[]
            for t,w in [(0,.027),(.43,.038),(.82,.031),(1,.003)]:
                for z in [-1,1]:
                    dx=d*(sin(a)*t+cos(a)*z*w)
                    dz=d*(cos(a)*t-sin(a)*z*w+.104*t*(1-t))
                    points.append(tree.add((p[0]+dx*cos(a0),p[1]+dx*sin(a0)+offset*t,p[2]+dz),tint))
            tree.quad(points[0],points[1],points[3],points[2])
            tree.quad(points[2],points[3],points[5],points[4])
            tree.quad(points[4],points[5],points[7],points[6])
    flip=[1,-1,-1,1][k]
    spine=[(0,0,-.5),(-.32,.1,.74),(-.43,.05,1.34),(-.31,.26,2.12),(.38,.15,3.11),
           (1.36,.32,3.78),(1.57,.18,4.25),(1.48,.31,4.71),(.74,0,5.43),(.62,.1,5.89),
           (1.07,.15,6.45),(1.48,.23,6.87),(1.24,.19,7.51)]
    path=[np.array((x*flip+.087*k*z+R(-.065,.065),y,z)) for x,y,z in spine]
    stem(path,np.linspace(.55,.063,len(path)))
    for j,index in enumerate([4,5,6,8,9,10,11,12]):
        p=path[index]
        sign=(1 if j%2 else -1)*flip
        length=[3.96,3.06,2.6,3.37,3.94,2.07,2.23,1.15][j]*R(.85,1.23)
        end=p+np.array((length*sign,R(-.8,.8),R(-.16,.54)))
        bend=p+(end-p)*.54+np.array([0,.18,-.31])
        stem([p,(p+bend)*.5+[0,0,.15],bend,(bend+end)*.5+[0,0,-.12],end],[.178,.12,.095,.065,.041])
        for b in [-1,0,1]:
            center=end+np.array([b*R(.74,1.21),R(-.48,.48),R(.34,.64)-abs(b)*.23])
            stem([end,(end+center)*.5+[0,0,-.11],center],[.064,.045,.024])
            for a in range(7):
                u=(a-3)*R(.193,.27)
                tip=center+np.array((u,R(-.14,.14),.18-u*u*.31+R(-.093,.112)))
                tree.pole(center,tip,.021,ink,.011,n=3)
                spray(tip,R(.32,.51),u*.81)
    return tree
