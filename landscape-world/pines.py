"""Small pines for temple grounds and distant groves."""
import random
from math import sin,cos,pi,tau

def grove_tree(k,Mesh):
    # Windswept, horizontal pads and forked boughs for the headland and town.
    rng=random.Random(875+k)
    R=rng.uniform
    m=Mesh()
    x=y=0
    wood=(24,49,77)
    for j in range(7):
        z=j*1.09
        a=x+R(-.5,.5)
        b=y+R(-.43,.43)
        m.pole((x,y,z-.24),(a,b,z+1.09),.275-.032*j,wood,.24-.031*j)
        x,y=a,b
        if j<2:continue
        for side in range(2):
            angle=j*1.1+side*pi
            r=(7-j)*R(.55,.9)
            e,f=cos(angle),sin(angle)
            cx,cy,cz=x+e*r,y+f*r,z+R(.78,1.31)
            mid=(x+e*r*.55,y+f*r*.55,cz-.62)
            m.pole((x,y,z+.36),mid,.119,wood,.087,n=5)
            m.pole(mid,(cx,cy,cz),.092,wood,.045,n=5)
            for n in range(5):
                u,v=n*.78*rng.choice([-1,1]),R(.37,1.16)
                px,py,pz=cx+cos(u)*v,cy+sin(u)*v,cz+R(-.15,.39)
                m.pole((cx,cy,cz-.04),(px,py,pz),.058,wood,.025,n=4)
                size=R(.52,1.16)
                m.loft([[(px+w*cos(i*tau/11)*size,py+w*sin(i*tau/11)*size,pz+h+R(-.078,.078)) for i in range(11)]
                       for w,h in [(.23,-.15),(1,.06),(.72,.28),(.13,.43)]],
                       lambda i,j: (20+9*i+5*k,48+9*i+5*k,77+10*i+6*k))
    return m
