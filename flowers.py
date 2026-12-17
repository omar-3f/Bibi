import bpy, math, random, sys
from mathutils import Vector, Matrix, noise
R=random.Random(7)
def lin(h): 
    return tuple(((h>>s&255)/255)**2.2 for s in (16,8,0))
def mix(a,b,t): return tuple(a[i]*(1-t)+b[i]*t for i in range(3))
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def material():
    m=bpy.data.materials.new('p'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='col'
    nt.links.new(a.outputs['Color'],b.inputs['Base Color'])
    nt.links.new(a.outputs['Color'],b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value=0.10
    b.inputs['Roughness'].default_value=0.55
    b.inputs['Specular IOR Level'].default_value=0.25
    return m
def mesh(verts,faces,cols,M):
    me=bpy.data.meshes.new('m'); me.from_pydata([M@Vector(v) for v in verts],[],faces)
    at=me.attributes.new('col','FLOAT_COLOR','POINT')
    for i,c in enumerate(cols): at.data[i].color=(*c,1)
    for p in me.polygons: p.use_smooth=True
    me.materials.append(MAT)
    o=bpy.data.objects.new('o',me); bpy.context.collection.objects.link(o)
def petal(M,L,W,base,tip,cup=0.3,curl=0.0,ruffle=0.04,shape='round',notch=0.0,veins=1.0,fold=0.0):
    nu,nv=18,22; V=[];C=[];F=[]; ph=R.random()*99
    for j in range(nv+1):
        v=j/nv
        if shape=='round': w=math.sin(min(1,v*0.82+0.06)*math.pi*0.93)**0.6
        elif shape=='point': w=math.sin(math.pi*min(1,v*0.95+0.03))**0.9*(1-0.25*v)
        else: w=0.25+0.75*v**0.7 if v<0.85 else (0.25+0.75*0.85**0.7)*math.sqrt(max(0.02,1-((v-0.85)/0.15)**2))
        for i in range(nu+1):
            u=i/nu*2-1
            x=u*w*W/2
            y=v*L*(1-notch*(1-abs(math.sin(u*7)))*v**6-0.06*u*u*v**3)
            z=cup*W*u*u*w + curl*L*v**3 + ruffle*L*v**2*noise.noise((u*3+ph,v*3,ph)) + 0.012*L*math.sin(u*14)*v*veins - fold*abs(u)*W*0.3
            z+=0.10*L*math.sin(v*math.pi*0.9)
            V.append((x,y,z))
            k=noise.noise((u*9+ph,v*1.6,3.1))*0.16*veins + noise.noise((u*24,v*5+ph,1))*0.07
            c=mix(base,tip,min(1,max(0,v**1.3+0.15*noise.noise((u*2,v*2,ph)))))
            edge=max(0,(v-0.9)/0.1)*0.12+max(0,abs(u)-0.85)*0.5
            c=mix(c,(min(1,c[0]*1.6+.08),min(1,c[1]*1.6+.08),min(1,c[2]*1.6+.08)),edge)
            C.append(tuple(max(0,ch*(1+k*1.4)*(0.55+0.45*min(1,v*1.8))) for ch in c))
    for j in range(nv):
        for i in range(nu):
            a=j*(nu+1)+i; F.append((a,a+1,a+nu+2,a+nu+1))
    mesh(V,F,C,M)
def place(head,az,el,r=0.0,z=0.0):
    # petal grows along local +y; el = angle above the flower's face plane
    return head @ Matrix.Rotation(az,4,'Z') @ Matrix.Translation((0,r,z)) @ Matrix.Rotation(el,4,'X')
def ball(M,s,col,jit=0.0):
    V=[];F=[];C=[]; n,m=10,8
    for j in range(m+1):
        t=math.pi*j/m
        for i in range(n):
            p=2*math.pi*i/n
            V.append((s*math.sin(t)*math.cos(p),s*math.sin(t)*math.sin(p),s*math.cos(t)))
            k=1+R.uniform(-jit,jit); C.append(tuple(c*k for c in col))
    for j in range(m):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n; F.append((a,b,b+n,a+n))
    mesh(V,F,C,M)
def tube(p0,p1,p2,rad,col):
    V=[];F=[];C=[];n,m=7,12
    for j in range(m+1):
        t=j/m; p=p0*(1-t)**2+p1*2*t*(1-t)+p2*t*t; r=rad*(1-0.35*t)
        for i in range(n):
            a=2*math.pi*i/n
            V.append(tuple(p+Vector((math.cos(a)*r,math.sin(a)*r,0)))); C.append(col)
    for j in range(m):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n; F.append((a,b,b+n,a+n))
    mesh(V,F,C,Matrix())
G1,G2=lin(0x2c5a1e),lin(0x6fa33a)
def leaf(pos,az,el,L,W,dark=G1,light=G2):
    petal(Matrix.Translation(pos)@Matrix.Rotation(az,4,'Z')@Matrix.Rotation(el,4,'X'),L,W,dark,light,cup=0.18,curl=-0.18,ruffle=0.05,shape='point',veins=1.3,fold=0.25)
def stem(top,leaves=4,lw=0.42):
    x=R.uniform(-.2,.2)
    tube(Vector((x,0,0)),Vector((-x,0,top.z*0.5)),top,0.05,lin(0x3f6b25))
    for i in range(leaves):
        z=0.25+i*(top.z*0.6/max(1,leaves))
        side=-1 if i%2 else 1
        leaf(Vector((0,0,z)),side*math.pi/2+R.uniform(-.6,.6),R.uniform(.25,.8),R.uniform(.7,1.0),lw)
def headM(top,tilt):
    return Matrix.Translation(top)@Matrix.Rotation(math.radians(tilt),4,'X')@Matrix.Rotation(R.random()*6,4,'Z')

def rose(base,tip,top=Vector((0,0,2.0)),s=1.0,st=True):
    if st: stem(top)
    H=headM(top,38)@Matrix.Scale(s,4)
    ga=2.39996
    n=46
    for i in range(n):
        t=i/(n-1)
        el=math.radians(88-72*t**0.9)
        petal(place(H,i*ga,el,0.02+0.2*t,-0.05*t),0.34+0.62*t,0.34+0.6*t,mix(base,(0,0,0),0.25*(1-t)),tip,
              cup=0.55-0.3*t,curl=-0.22*t*t,ruffle=0.05,veins=0.5)
    for i in range(5): leaf(top+Vector((0,0,-.25)),i*1.26,-0.3,0.8,0.28)
def peony(base,tip,heart=True):
    top=Vector((0,0,1.95)); stem(top)
    H=headM(top,40)
    for k,(n,el,L,W,r) in enumerate([(11,10,1.05,.85,.15),(11,25,.95,.75,.13),(12,42,.8,.6,.12),(14,60,.62,.45,.1),(14,72,.45,.3,.06)]):
        for i in range(n):
            petal(place(H,i*6.283/n+k*.37+R.uniform(-.1,.1),math.radians(el+R.uniform(-7,7)),r,k*.02),L*R.uniform(.9,1.08),W,base,tip,cup=0.3,curl=-0.05,ruffle=0.11,notch=0.04,veins=.8)
    if heart:
        for i in range(70):
            a=R.random()*6.28; rr=R.random()**.5*.17
            ball(H@Matrix.Translation((rr*math.cos(a),rr*math.sin(a),.36+R.uniform(-.04,.04))),.028,lin(0xf6b81a),.3)
def ranunc(base,tip):
    top=Vector((0,0,2.0)); stem(top,3)
    H=headM(top,40)
    for k in range(8):
        n=13-k//2; el=8+k*11
        for i in range(n):
            L=0.95-k*0.09
            petal(place(H,i*6.283/n+k*.29,math.radians(el),0.12-k*.008,k*.035),L,L*.66,base,tip,cup=0.45,curl=0.05,ruffle=0.02,veins=.4)
    ball(H@Matrix.Translation((0,0,.3)),.09,lin(0x55751f))
def marigold(base,tip):
    top=Vector((0,0,1.9)); stem(top,4,.25)
    H=headM(top,35)
    for k in range(9):
        n=max(7,30-k*3); el=-5+k*10
        for i in range(n):
            L=0.82-k*0.062
            petal(place(H,i*6.283/n+k*.21+R.uniform(-.08,.08),math.radians(el+R.uniform(-10,10)),.12,k*.05),L,L*.42,mix(base,(0,0,0),.15),tip,cup=0.35,ruffle=0.22,notch=0.12,shape='fan')
def cosmos(base,tip,top=Vector((0,0,2.05)),s=1.0,st=True,n=8):
    if st: stem(top,3,.16)
    H=headM(top,52)@Matrix.Scale(s,4)
    for i in range(n):
        petal(place(H,i*6.283/n+R.uniform(-.08,.08),math.radians(R.uniform(8,18)),.1),1.05,.78,base,tip,cup=0.18,curl=-0.04,ruffle=0.05,shape='fan',notch=0.09,veins=2.2)
    for i in range(110):
        a=R.random()*6.28; rr=R.random()**.5*.22
        ball(H@Matrix.Translation((rr*math.cos(a),rr*math.sin(a),.12+(0.05-rr*rr)*1.2)),.03,lin(R.choice([0xffc61a,0xf29b0c,0xffd84a])),.2)
def daisy(base,tip):
    for dx,z,s in [(-.45,1.7,.62),(.4,2.2,.66),(.1,1.25,.5)]:
        top=Vector((dx,0,z)); stem(top,2,.18); cosmos(base,tip,top,s,False,16)
def tulip(base,tip,s=1.0,x=0,z=1.75,op=1.0):
    top=Vector((x,0,z))
    tube(Vector((x*.3,0,0)),Vector((x*.6,0,z*.6)),top,0.055,lin(0x4d7c2c))
    for i in range(3): leaf(Vector((x*.3,0,.05)),i*2.1+R.random(),1.1,1.5,.42)
    H=Matrix.Translation(top)@Matrix.Rotation(math.radians(8),4,'X')@Matrix.Scale(s,4)
    for k in range(2):
        for i in range(3):
            petal(place(H,i*2.094+k*1.047,math.radians(80-k*9*op),.14+k*.06),1.15,.85,base,tip,cup=0.75,curl=0.06*op,ruffle=0.02,veins=1.5)
def buds(base,tip):
    for x,z,s in [(-.4,1.6,.75),(.35,2.0,.9)]: tulip(base,tip,s,x,z,0.2)
def jasmine(base,tip):
    stem(Vector((0,0,1.8)),7,.4)
    for i in range(14):
        top=Vector((R.uniform(-.75,.75),R.uniform(-.4,.4),R.uniform(1.4,2.5)))
        tube(Vector((0,0,1.0)),Vector((top.x*.4,0,1.5)),top,.018,lin(0x4d7c2c))
        cosmos_small(top,base,tip)
def cosmos_small(top,base,tip):
    H=headM(top,45)
    for i in range(6): petal(place(H,i*1.047,.3,.03),.3,.2,base,tip,cup=.3,veins=.5)
    ball(H@Matrix.Translation((0,0,.05)),.045,lin(0xe8c440))
def lavender(base,tip):
    for i in range(7):
        x=R.uniform(-.7,.7); top=Vector((x,R.uniform(-.3,.3),R.uniform(2.0,2.8)))
        tube(Vector((x*.2,0,0)),Vector((x*.5,0,1.2)),top,.022,lin(0x5b7d3a))
        for j in range(60):
            t=R.random(); p=top+Vector((R.uniform(-.1,.1),R.uniform(-.1,.1),-t*.8))
            ball(Matrix.Translation(p)@Matrix.Scale(1.5,4,(0,0,1)),.045*(0.5+t*.6),mix(tip,base,t),.3)
def grass(a,b,n=230):
    for i in range(n):
        x=R.gauss(0,.35); y=R.gauss(0,.25); h=R.uniform(1.1,2.9); lean=R.gauss(x*.7,.45)
        col=mix(lin(a),lin(b),R.random())
        V=[];F=[];C=[]; m=12; w=R.uniform(.018,.038)
        for j in range(m+1):
            t=j/m; ww=w*(1-t**2)+.002
            cx=x+lean*t*t; cz=h*(t-0.22*t**3)
            V+= [(cx-ww,y,cz),(cx,y+ww*.8,cz),(cx+ww,y,cz)]
            C+= [tuple(c*(.4+.9*t) for c in col)]*3
        for j in range(m):
            for k in (0,1):
                q=j*3+k; F.append((q,q+1,q+4,q+3))
        mesh(V,F,C,Matrix())
def fern(a,b):
    for f in range(9):
        ang=-1.3+f*.32+R.uniform(-.1,.1); L=R.uniform(1.9,2.8)
        pts=[]
        for j in range(17):
            t=j/16; pts.append(Vector((math.sin(ang)*L*t*(.4+.6*t), R.uniform(-.02,.02)+.1*f%0.3, math.cos(ang)*L*t-0.5*t**2.5)))
        tube(pts[0],pts[8]*2-(pts[0]+pts[16])/2,pts[16],.02,lin(a))
        for j in range(2,16):
            t=j/16; d=(pts[j+1]-pts[j]).normalized(); base=math.atan2(d.x,d.z)
            for s in (-1,1):
                M=Matrix.Translation(pts[j])@Matrix.Rotation(base+s*1.15,4,'Y')@Matrix.Rotation(math.pi/2,4,'X')
                petal(M,.5*(1-t*.7),.14*(1-t*.5),lin(a),lin(b),cup=.2,shape='point',ruffle=.08)

X=lin
specs=[
 ('rose_red',lambda:rose(X(0x6e0012),X(0xd90f32))),
 ('rose_pink',lambda:rose(X(0xc8386a),X(0xffa3bd))),
 ('peony_pink',lambda:peony(X(0xd9577f),X(0xffd0dc))),
 ('peony_white',lambda:peony(X(0xead9b8),X(0xfffdf8))),
 ('ranunc_orange',lambda:ranunc(X(0xd63a0a),X(0xff8b45))),
 ('marigold',lambda:marigold(X(0xd94d00),X(0xffa40a))),
 ('cosmos_crimson',lambda:cosmos(X(0x63001f),X(0xd8144e))),
 ('cosmos_pink',lambda:cosmos(X(0xc0246f),X(0xff9ac6))),
 ('tulip',lambda:tulip(X(0xd81e4a),X(0xff7a8a),1.05,0,1.7)),
 ('buds',lambda:buds(X(0xe0486c),X(0xffb3b0))),
 ('jasmine',lambda:jasmine(X(0xf1ecd8),X(0xffffff))),
 ('lavender',lambda:lavender(X(0x3f2a9a),X(0x9b7cf0))),
 ('daisy_blue',lambda:daisy(X(0x2946c4),X(0x93b4ff))),
 ('fern',lambda:fern(0x2f6a1c,0x86bf3c)),
 ('grass_a',lambda:grass(0x3f7a1f,0x8ab83a)),
 ('grass_b',lambda:grass(0x5c8a22,0xc4c25a)),
]
only=sys.argv[1:] 
for idx,(name,fn) in enumerate(specs):
    if only and name not in only: continue
    reset(); R.seed(100+idx); MAT=material(); fn()
    sc=bpy.context.scene
    cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=3.5
    co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co)
    el=math.radians(14); ctr=Vector((0,0,1.55))
    co.location=ctr+Vector((0,-math.cos(el),math.sin(el)))*12
    co.rotation_euler=(math.radians(90)-el,0,0); sc.camera=co
    for dirv,en,col,ang in [((-.5,-.7,.7),3.4,(1,.91,.8),25),((.8,-.3,.3),0.9,(.75,.82,1),40),((.3,.9,.6),2.6,(1,.8,.6),10)]:
        l=bpy.data.lights.new('s','SUN'); l.energy=en; l.color=col; l.angle=math.radians(ang)
        o=bpy.data.objects.new('s',l); sc.collection.objects.link(o)
        o.rotation_euler=Vector(dirv).to_track_quat('Z','Y').to_euler()
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(.55,.6,.7,1); bg.inputs['Strength'].default_value=.45
    sc.render.engine='CYCLES'; sc.cycles.samples=40; sc.cycles.use_denoising=True
    sc.render.film_transparent=True
    sc.view_settings.view_transform='Standard'
    sc.render.resolution_x=512; sc.render.resolution_y=640
    sc.render.image_settings.color_mode='RGBA'
    sc.render.filepath=f'/home/claude/v/s/{name}.png'
    bpy.ops.render.render(write_still=True)
    print('DONE',name,flush=True)
