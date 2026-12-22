"""Generate compact branch geometry for the fixed-point camera renderer.
Positions are complex numbers. Each local organ grows from 0 towards 1.
The generator runs off-device, with stable candidate numbers for each plate.
"""
from math import sin,cos,pi,tau
from random import Random

def turn(angle):
    return complex(cos(angle),sin(angle))

def build(plan,seed):
    rng=Random(plan*100000+seed)
    pick=rng.choice
    uniform=rng.uniform
    count=rng.randint
    sign=lambda:pick([-1,1])
    paths=[]

    def stroke(points,radius):
        line=[]
        for i,z in enumerate(points):
            t=i/max(1,len(points)-1)
            line.append((z,radius(t) if callable(radius) else radius))
        paths.append(line)
    def curve(f,r,n=13):
        stroke([f(i/n) for i in range(n+1)],r)
    def bow(a,b,amp,r,tip=1):
        curve(lambda t:a+(b-a)*(t+amp*4j*t*(1-t)),lambda t:r*(1-t)+tip*t,9)
    def ring(a,d,h,r,lobes=0,ripple=0):
        curve(lambda t:a+d*(cos(t*tau)+1j*h*sin(t*tau))*(1+ripple*cos(lobes*t*tau)),
              lambda t:r*(1+.28*cos(t*tau*2)),max(19,5*lobes))
    def organ(kind,a,d,fat=1):
        if abs(d)<6:return
        m=fat*max(.55,min(1.5,abs(d)/57))
        flip=sign()
        def pt(x,y=0):
            return a+d*complex(x,y*flip)
        def limb(f,w,n=11):
            curve(lambda t:a+d*f(t),lambda t:m*(w(t) if callable(w) else w),n)
        if kind=='sickle':
            limb(lambda t:t+.55j*flip*sin(pi*t),lambda t:1+14*(1-t)*sin(pi*t)+3*(1-t))
        elif kind=='whip':
            sn=uniform(.12,.32)
            limb(lambda t:t+sn*1j*flip*sin(t*tau),lambda t:1+6*(1-t),16)
        elif kind=='drill':
            for s in [-1,1]:
                limb(lambda t:t+s*1j*.32*(1-t)*sin(2*tau*t),lambda t:2+2*(1-t),18)
        elif kind=='talon':
            stroke([a,pt(.42,-.22),pt(.89,-.06),pt(1,.38)],lambda t:m*(7-6*t))
            bow(pt(.42,-.22),pt(.75,.27),.21,4*m)
        elif kind=='club':
            bow(a,pt(.82),.12*flip,3*m,2*m)
            stroke([pt(.86)],13*m)
            stroke([pt(1.17)],3*m)
        elif kind=='key':
            bow(a,pt(.65),-.2*flip,5*m,2*m)
            ring(pt(.85),.21*d,1.3,4*m)
            bow(pt(.84,-.25),pt(1.05,-.45),0,3*m)
        elif kind=='fork':
            bow(a,pt(.48),-.15,6*m,4*m)
            for s in [-1,1]:
                bow(pt(.48),pt(1,s*.31),.28*s*flip,4*m)
        elif kind=='fins':
            for j in range(4):
                z=j/3
                bow(a,pt(.62+.38*z,.52-z*.88),.17*flip,m*(6-z*3))
        elif kind=='blade':
            limb(lambda t:t-.24j*flip*sin(pi*t),lambda t:1+13*sin(pi*t)**1.5)
        elif kind=='veil':
            for s in [-1,1]:
                limb(lambda t:t+flip*1j*(.15*sin(t*tau)+s*.21*sin(pi*t)),lambda t:1.6+4*sin(t*pi),16)
        elif kind=='fan':
            for j in range(6):
                b=a+d*turn((j-2.5)*.24)
                bow(a,b,.12*flip,3*m,1.2*m)
                if j:bow(prev,b,-.16,2*m,3*m)
                prev=b
        elif kind=='quill':
            bow(a,pt(1),0,5*m)
            for j in range(1,7):
                t=j*.115
                bow(pt(t),pt(t+.25,.38*sin(t*pi)),.17*flip,3.8*m)
        elif kind=='coil':
            limb(lambda t:.55-.55*(1-.88*t)*turn(t*flip*8.6),lambda t:2+4*(1-t),24)
        elif kind=='bell':
            bow(a,pt(.42),0,3*m)
            for s in [-1,1]:
                bow(pt(.42),pt(.93,s*.46),.37*s*flip,6*m,2*m)
                bow(pt(.93,s*.46),pt(.75),-.16*s*flip,4*m,3*m)
        elif kind=='knuckles':
            for j in range(7):
                t=j/6
                stroke([pt(t,.22*sin(pi*t))],m*(9-6*t))
        elif kind=='knee':
            q=pt(.54,-.48)
            stroke([a,q,pt(.92),pt(1.16,.06)],lambda t:m*(5-4*t))
            stroke([q],7*m)
        elif kind=='hammer':
            bow(a,pt(.83),-.15*flip,4*m,2*m)
            stroke([pt(.85,-.37),pt(.83),pt(.96,.27)],lambda t:m*(3+8*sin(pi*t)))
        elif kind=='hourglass':
            for s in [-1,1]:
                limb(lambda t:t+1j*s*.28*sin(tau*t),3.7,16)
        elif kind=='trident':
            bow(a,pt(.52),0,7*m,5*m)
            for j in [-1,0,1]:
                stroke([pt(.52),pt(.55,j*.32),pt(1,j*.29)],lambda t:m*(4-3*t))
        elif kind=='spire':
            bow(a,pt(1),.065,10*m)
        elif kind=='capsule':
            ring(pt(.49),.5*d,.35,m*5)
            stroke([pt(.42)],m*6)
        elif kind=='crown':
            bow(a,pt(.5),0,5*m,4*m)
            for s in [-1,1]:
                bow(pt(.5),pt(.96,s*.18),-.58*s*flip,4*m,2*m)
                stroke([pt(.96,s*.18)],6*m)
        elif kind=='stair':
            stroke([pt(j//2*.23+(j%2)*.16,.13*(-1)**(j//2)) if j else a for j in range(9)],
                   lambda t:m*(6-4*t))
        elif kind=='spur':
            for j in range(3):
                bow(a,pt(1-.23*j,.17*j),flip*(j-1)*.18,m*(7-j))
        else:
            raise ValueError(kind)

    limbs='sickle whip drill talon club key fork fins blade veil fan quill coil bell knuckles knee hammer hourglass trident spire capsule crown stair spur'.split()
    def custom():return pick(limbs)
    def bilateral(x,y,length,theta,k):
        for s in [-1,1]:organ(k,complex(s*x,y),length*complex(s*cos(theta),sin(theta)))
    def radial(a,n,k,length,arc=tau,offset=0):
        for j in range(n):
            angle=offset+arc*j/n
            organ(k,a,length*turn(angle))
    def tendrils(a,d,n):
        style=custom()
        for i in range(n):
            t=(i+.5)/n
            organ(style,a+d*(t-.5),1j*turn((.5-t)*.73)*uniform(30,75),.7)

    # Each clade has a different construction rule. Pose, symmetry, terminal
    # organs and topology all vary before selecting the final specimens.
    mode=seed%5
    if plan==1: # flotation chambers, arches and skirts
        length=uniform(36,84)
        h=uniform(28,78)
        v=pick([1,2,3,4])
        for j in range(v):
            u=(j-(v-1)/2)*.32
            curve(lambda t:length*cos(pi*t)+1j*(h*(u-sin(pi*t))),uniform(3,10),17)
        if seed%3==0:bow(-length,length,.19,7,5)
        if seed%3==1:organ(custom(),-h*1j,-52j)
        tendrils(0,2*length,count(2,7))
        if mode==1:
            radial(-h*1j,3,custom(),48,pi,pi)
        if mode==2:
            organ(custom(),length,97+19j)
            organ(custom(),-length,-47-31j)
        if mode==3:
            ring(h*1j*.47,length*.59,.78,6)
        if seed%2:bilateral(length,0,56,-.52,custom())
    elif plan==2: # asymmetric wings and stabilisers
        a=-41j
        bow(a,52j,uniform(-.28,.28),8,3)
        for j in range(count(1,3)):
            bilateral(0,j*26-28,uniform(60,119),uniform(-.98,.8),custom())
        organ(custom(),52j,pick([63j,32+40j,-80+35j]))
        if seed%2:organ(custom(),a,-60j)
    elif plan==3: # sinuous axial bodies, hollow helical cages
        n=uniform(.6,2.1)
        h=uniform(16,54)
        def back(t):return 180*(t-.5)+1j*h*sin(t*tau*n)
        if mode==1:
            def back(t):return 55*(.5+t)*turn(t*8)
        if mode==2:
            def back(t):return 85*cos(t*tau)+1j*h*sin(t*2*tau)
        if mode==3:
            def back(t):return 180*(t-.5)+1j*h*(1-t)*sin(t*3*tau)
        if mode==4:
            def back(t):return 95*cos(t*pi)+64j*sin(t*pi)
            bow(back(.96),back(.04),.27,5,9)
        curve(back,lambda t:3+7*sin(pi*t),33)
        k=custom()
        count1=count(2,9)
        for i in range(count1):
            t=(i+1)/(count1+1)
            organ(k,back(t),complex(19,(-1)**i*uniform(23,66)),.76)
        organ(custom(),back(1),50*turn(uniform(-1,1)))
        if seed%2:organ(custom(),back(0),-57)
    elif plan==4: # ramifying trees
        angle=uniform(.35,1.18)
        kind=custom()
        def branch(a,d,n):
            bow(a,a+d,.12*sign(),4+n*3,3+n*2)
            if n:
                for s in [-1,1]:
                    branch(a+d,d*turn(s*angle)*uniform(.49,.95),n-1)
            else:organ(kind,a+d,d*1.35,1.35)
        branch(55j,-70j*turn(uniform(-1.35,1.35)),count(1,3))
        if seed%3:organ(custom(),55j,60j)
        else:branch(55j,45j,1)
    elif plan==5: # revolving forms and orbiting blades
        n=pick([2,3,5,6])
        twist=uniform(.14,.68)*sign()
        k=custom()
        for j in range(n):
            d=turn(j*tau/n)
            if mode==1:
                ring(d*58,d*29,.52,6)
            elif mode==2:
                bow(d*20,d*93,twist,5,2)
                bow(d*20,d*90,-twist*.5,4,7)
            elif mode==3:
                organ(custom(),d*14,d*51)
            elif mode==4:
                stroke([d*18,d*(30-26j),d*75],8)
            else:bow(d*12,d*77,twist,11,3)
            organ(k,d*77,d*turn(-1.43*sign() if seed%3==0 else -2*twist)*50)
        if seed%2:ring(0,19,1,6)
    elif plan==6: # plume sprays and stalks
        a=50j
        axis=uniform(-.8,.8)
        n=count(3,10)
        spread=uniform(.5,3.4)
        k,k2=custom(),custom()
        for i in range(n):
            d=turn(axis+(i/(n-1)-.5)*spread)
            organ(k if i%2 else k2,a,-1j*d*uniform(61,126),.85)
        organ(custom(),a,1j*turn(axis)*uniform(39,93))
    elif plan==7: # eclipses
        r=uniform(32,75)
        n=count(3,11)
        if mode==1:
            for i in range(n):
                d=turn(i*tau/n)
                bow(r*d,r*d*turn(tau/n),.4,8,2)
        elif mode==2:
            for i in range(n):
                d=turn(i*tau/n)
                ring(d*r,d*24,.67,5)
        elif mode==3:
            for i in range(2):
                ring((-1)**i*r*.6,1j*r,.59,6,3,.18)
        elif mode==4:
            curve(lambda t:r*turn(t*4.8),lambda t:3+12*t,24)
        else:ring(0,r,1,uniform(3,9),n,pick([0,.12,.27]))
        k=custom()
        for i in range(n):
            d=turn(i*tau/n)
            organ(k,d*r,d*uniform(35,68)*turn(.35 if seed%2 else 0))
        if seed%3==1:ring(0,r*.5,1,4,3,.2)
        if seed%3==2:radial(0,3,custom(),r*.8)
    elif plan==8: # articulated walkers
        length=uniform(24,78)
        h=uniform(.25,1)
        if mode==0:ring(0,length,h,uniform(4,12))
        if mode==1:
            stroke([-length,-62j,length],8)
            organ(custom(),-62j,-47j)
        if mode==2:
            bow(-length,length,-.34,6,11)
            for x in [-1,1]:organ(custom(),x*length,-58j+x*35)
        if mode==3:
            for i in [-1,1]:ring(i*length*.64,23j,.8,8)
        if mode==4:
            stroke([-length,length],6)
            for i in range(4):organ(custom(),-length+2*length*i/3,-68j)
        n=count(1,4)
        k=custom()
        for i in range(n):
            u=.2+.8*i/n
            x=length*u
            for s in [-1,1]:
                a=complex(s*x,length*h*(1-u))
                b=a+complex(s*(22+16*i),uniform(-62,24))
                stroke([a,b,b+complex(s*18,uniform(41,95))],lambda t:5-3*t)
                if i==n-1:organ(k,b,complex(s*47,-33),.7)
        if seed%2:organ(custom(),-1j*length*h,-66j)
    elif plan==9: # satellite colonies
        n=3+seed%7
        k=custom()
        rings=count(0,2)
        for i in range(n):
            d=turn(i*tau/n)*uniform(43,96)
            r=uniform(12,31)
            if mode==1:d=complex(160*i/(n-1)-80,44*(-1)**i)
            if mode==2:d=86*turn(i*3.8)*((i+1)/n)**.6
            if mode==3:d=complex(47*(i%3),52*(i//3))
            if mode==4:d=complex(96*cos(i*pi/n),60*sin(i*tau/n))
            if mode in (2,4):organ(k,d,turn(2*i)*r*1.9)
            elif i%3<=rings:ring(d,r,uniform(.65,1.4),uniform(3,7))
            else:stroke([d],r*.73)
            if i%2==0:organ(k,d,40*d/abs(d) if d else -45j)
            if seed%2:bow(0,d,.2,4,2)
            elif i:bow(prev,d,.21,3,2)
            prev=d
    elif plan==10: # scaffolds, bridges, asymmetric weaving
        n=2+mode
        w=uniform(25,70)
        k=custom()
        slant=uniform(-65,65)
        for i in range(n):
            x=-77+i*154/(n-1)
            a=x-w*1j
            b=x+slant+w*1j
            if mode==1:b=complex(-x,w)
            if mode==2:a=complex(x,-(i%2+.2)*w)
            if mode==3:
                a=turn(i*1.18)*w
                b=turn(i*1.18+.45)*w*2
            if mode==4:
                a+=30j*sin(i*1.7)
                b+=58j*cos(i*1.4)
            if i:
                bow(prev,a,pick([0,.4,-.2]),4,4)
                if seed%2:bow(end,b,0,4,3)
            prev,end=a,b
            if i%2:organ(k,a,b-a)
            else:bow(a,b,uniform(-.38,.38),7,3)
        organ(custom(),a,61-15j)
    elif plan==11: # gaping jaws and sieves
        gape=uniform(19,85)
        arch=uniform(.12,.56)
        k=custom()
        n=count(2,7)
        # A second hinge, offset mandible or long palate changes the outline.
        skew=uniform(-.65,.65)
        tilt=turn(uniform(-.83,.83))
        def hinge(z):
            return -80+(z+80)*tilt
        for s in [-1,1]:
            def raw(t):
                if mode==1:return (110+55*s)*t-80+1j*s*(gape*t+arch*70*sin(2*pi*t))
                if mode==2:return 140*t-80+1j*s*(gape*(1-t)+55*sin(pi*t))
                if mode==3:return 120*t-80+1j*s*64*sin(pi*t)
                if mode==4:return 105*t-80+1j*s*52*sin(t*pi*.6)+1j*38*t*t
                return 160*t-80+1j*s*(gape*t+arch*120*sin(pi*t))
            def jaw(t):
                z=raw(t)
                return hinge(complex(z.real+skew*s*65*t,z.imag*(1+s*skew)))
            curve(jaw,lambda t:3+7*sin(pi*t))
            for j in range(n):
                t=.3+j*.65/n
                organ(k,jaw(t),tilt*complex(uniform(-24,17),-s*uniform(18,53)),.8)
            if seed%2:organ(custom(),jaw(1),complex(47,22*s))
        if mode==3:radial(hinge(40),count(2,5),custom(),70,pi,-pi/2)
        elif mode==4:radial(-80,3,custom(),95,pi,pi*.65)
        else:organ(custom(),jaw(0),-turn(uniform(-1,1))*uniform(45,115))
    elif plan==12: # jointed segments and shell
        n=2+mode
        k=custom()
        scale=uniform(.36,1.2)
        for j in range(n):
            t=j/(n-1)
            r=18+scale*33*sin(pi*(.17+.83*t))
            a=154*t-77+17j*cos(t*pi)
            if mode==1:a=95*turn(t*2.7)
            if mode==2:a=75*turn(t*tau*.75)
            if mode==3:a+=42j*(-1)**j
            if mode==4:a=complex(185*t-92,84*sin(pi*t))
            if j:bow(prev,a,.21,5,3)
            prev=a
            ring(a,r*.73,rng.uniform(.9,1.6),uniform(3,8),pick([0,3,5]),.22)
            if j==0:head=a
            if mode==2 and j==0:radial(a,3,k,110,pi,0)
            elif mode==3:organ(k,a,complex(15,(-1)**j*uniform(42,95)))
            elif mode==4:
                if j%2:organ(k,a,-86j)
            elif mode==1:organ(k,a,a*.83)
            elif mode==0:
                for s in [-1,1]:organ(k,a+s*.78j*r,complex(26,s*uniform(42,90)),.9)
        organ(custom(),a,71)
        if seed%2:organ(custom(),head,-96*turn(uniform(-1.3,1.3)))
    return paths
