import bpy, sys, struct, os, numpy as np
from mathutils import Euler, Vector, Matrix
from math import *
navy, ink, teal, mint, cyan, blue, purple, red, orange, yellow, cream, white, black, silver, chrome, gold, brass, steel, rubber=('#12315B','#102038','#00ADA4','#60E6BC','#12CBFF','#1264E7','#7956E8','#ED283A','#FF6415','#FFBF14','#FFF2D5','#F6FAFF','#10151E','#DBE4F4','#F7F8FD','#FFC24C','#E09243','#8998B0','#252833')
def apply_mat(o,mat):
    if not isinstance(mat,str):o.data.materials.append(mat);return o
    m=bpy.data.materials.get(mat) or bpy.data.materials.new(mat)
    o.data.materials.append(m);return o
def rot3(rot):return Euler([radians(x) for x in rot],'XYZ')
def finish(o,mat,rot=(0,0,0),bevel=0,smooth=True):
    if smooth:
        for p in o.data.polygons:p.use_smooth=True
    if bevel:
        b=o.modifiers.new('fillet','BEVEL');b.width=bevel;b.segments=5;b.harden_normals=True;b.limit_method='ANGLE'; b.angle_limit=.41
        w=o.modifiers.new('normals','WEIGHTED_NORMAL');w.keep_sharp=True
    o.rotation_euler=rot3(rot)
    return apply_mat(o,mat)
def box(pos,size,mat,bevel=.05,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    o=bpy.context.object
    o.data.transform(Matrix.Diagonal((*size,1)))
    return finish(o,mat,rot,min(bevel,min(size)*.495),bool(bevel))
def ball(pos,r,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28,radius=1,location=pos)
    o=bpy.context.object
    o.scale=r if hasattr(r,'__len__') else (r,r,r)
    return finish(o,mat)
def cyl(pos,r,h,mat,bevel=.02,rot=(0,0,0),sides=48,top=None):
    bpy.ops.mesh.primitive_cone_add(vertices=sides,radius1=r,radius2=r if top is None else top,depth=h,location=pos)
    o=bpy.context.object
    finish(o,mat,rot,min(h*.49,bevel,r*.48))
    for p in o.data.polygons:
        if len(p.vertices)>4 or sides<10:p.use_smooth=False
    return o
def rod(a,b,r,mat,bevel=.01):
    d=Vector(b)-Vector(a)
    o=cyl((Vector(a)+Vector(b))*.5,r,d.length,mat,bevel)
    o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    return o
def torus(pos,R,r,mat,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=24,major_radius=R,minor_radius=r,location=pos)
    return finish(bpy.context.object,mat,rot)
def shaped(name,typ,coords,y,depth,mat,bevel,closed):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='2D' if typ=='plate' else '3D'
    if typ=='plate':c.fill_mode='BOTH';c.extrude=depth/2
    c.bevel_depth=bevel;c.bevel_resolution=5;c.use_fill_caps=True
    s=c.splines.new('POLY')
    s.points.add(len(coords)-1)
    s.use_cyclic_u=closed
    for a,v in zip(s.points,coords):a.co=(*v,0,1) if len(v)==2 else (*v,1)
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o)
    if typ=='plate':o.location.y=y;o.rotation_euler=rot3((90,0,0))
    return apply_mat(o,mat)
def plate(points,y,depth,mat,bevel=.02):return shaped('plate','plate',points,y,depth,mat,bevel,True)
def tube(points,r,mat,closed=False):return shaped('wire','tube',points,0,0,mat,r,closed)
font=bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
def label(text,pos,size,mat,depth=.02,bevel=.005,rot=(90,0,0)):
    c=bpy.data.curves.new('letter','FONT'); c.font=font;c.body=text;c.extrude=depth/2;c.bevel_depth=bevel;c.bevel_resolution=3;c.align_x='CENTER';c.align_y='CENTER';c.size=size*1.91
    o=bpy.data.objects.new('letter',c);bpy.context.collection.objects.link(o)
    o.rotation_euler=rot3(rot);o.location=pos
    bpy.context.view_layer.update()
    pts=[Vector(p) for p in o.bound_box]
    if len(pts):
        height=max(v.y for v in pts)-min(v.y for v in pts)
        if height>0:c.size*=size/height
        bpy.context.view_layer.update()
        o.location=Vector(pos)-o.rotation_euler.to_matrix()@(sum((Vector(p) for p in o.bound_box),Vector())/8)
    return apply_mat(o,mat)
def rotate(objects,pivot,rot):
    mat=Matrix.Translation(pivot)@rot3(rot).to_matrix().to_4x4()@Matrix.Translation(-Vector(pivot))
    bpy.context.view_layer.update()
    for o in objects:o.matrix_world=mat@o.matrix_world
def save(i):
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    out=[]
    for ob in bpy.context.scene.objects:
        if ob.type not in ('MESH','FONT','CURVE'):continue
        o=ob.evaluated_get(deps);m=o.to_mesh();m.calc_loop_triangles()
        if len(m.loop_triangles)==0:continue
        a=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',a)
        n=np.empty(len(m.loops)*3,'f');m.corner_normals.foreach_get('vector',n)
        idx=np.empty(len(m.loop_triangles)*3,'i');m.loop_triangles.foreach_get('vertices',idx)
        il=idx.copy();m.loop_triangles.foreach_get('loops',il)
        mat=np.array(o.matrix_world)
        pos=a.reshape(-1,3)[idx]@mat[:3,:3].T+mat[:3,3]
        nor=n.reshape(-1,3)[il]@np.linalg.inv(mat[:3,:3])
        nor/=np.maximum(np.linalg.norm(nor,axis=-1,keepdims=True),1e-12)
        name=m.materials[0].name if len(m.materials) else white
        rgb=[int(name.lstrip('#')[j:j+2],16)/255 for j in (0,2,4)]
        kind={gold:1,chrome:2,silver:3,brass:4,steel:5,rubber:6}.get(name,0)
        t=np.hstack([pos.reshape(-1,9),nor.reshape(-1,9),np.tile(rgb+[kind],(len(idx)//3,1))])
        out.append(t.astype('f'))
        o.to_mesh_clear()
    arr=np.vstack(out)
    print('Mesh',i,len(arr),flush=True)
    arr.tofile(f'meshes/{i}.tmp');os.replace(f'meshes/{i}.tmp',f'meshes/{i}.bin')


# Physical miniatures for the search, networking, cloud and puzzle tiles.
def build_a(i):
    (a_search, a_lock, a_signal, a_grid, a_words, a_controls, a_security,
     a_threat, a_tools, a_gauge)[i]()

def a_dial(x,y,z,r,h,mat,edge=.015):
    return cyl((x,y,z),r,h,mat,edge,(90,0,0),64)

def a_search():
    # Lacquered search lens, brass inner bezel and double-faced star.
    x,z=-.25,.25
    a_dial(x,0,z,.595,.18,'#074865',.07)
    torus((x,0,z),.598,.111,navy,(90,0,0))
    for s in (-1,1):
        torus((x,.092*s,z),.598,.048,chrome,(90,0,0))
        torus((x,.092*s,z),.526,.022,gold,(90,0,0))
        star=[(x+r*sin(pi*j/5),z+r*cos(pi*j/5)) for j,r in enumerate([.426,.215]*5)]
        plate(star,.129*s,.071,gold,.035)
        plate([(x+.83*(a-x),z+.83*(b-z)) for a,b in star],.18*s,.029,yellow,.017)
    def along(t):
        return (x+.7071*t,0,z-.7071*t)
    for a,b,r,m,k in ((.61,1.24,.092,steel,.02),(.68,.84,.129,gold,.024),
                      (.81,1.67,.152,navy,.068),(.87,.94,.162,chrome,.015),
                      (.95,1.55,.16,teal,.036),(1.56,1.64,.15,gold,.02)):
        rod(along(a),along(b),r,m,k)

def a_lock():
    # Raised collars and a continuous bent steel shackle.
    tube([(-.44,0,-.04)]+[(-.44*cos(t*pi/48),0,.484+.44*sin(t*pi/48)) for t in range(49)]
         +[(.44,0,-.04)],.126,chrome)
    for x in (-.44,.44):
        cyl((x,0,.132),.172,.105,navy,.027)
        cyl((x,0,.178),.155,.04,steel,.015)
    box((0,0,-.396),(1.597,.752,1.109),teal,.18)
    box((0,0,-.401),(1.61,.218,1.115),'#046276',.092)
    for s in (-1,1):
        a_dial(0,s*.36,-.38,.347,.086,'#064653',.036)
        torus((0,s*.407,-.38),.297,.031,chrome,(90,0,0))
        a_dial(0,s*.397,-.38,.28,.061,gold,.019)
        a_dial(0,s*.426,-.309,.104,.032,ink,.01)
        plate([(-.049,-.35),(-.079,-.543),(.079,-.543),(.049,-.35)],s*.427,.027,ink,.008)

def a_signal():
    # Desktop scope with a mint sample trace on a recessed screen.
    box((0,0,0),(1.98,1.035,1.48),'#195167',.175)
    box((0,-.421,0),(2.02,.393,1.51),'#EBEDE3',.155)
    box((0,-.569,.004),(1.878,.169,1.35),steel,.074)
    box((-.153,-.637,.004),(1.472,.144,1.197),navy,.07)
    box((-.153,-.675,.004),(1.368,.088,1.094),'#082330',.041)
    for t in (-2,-1,0,1,2):
        box((-.153+t*.214,-.72,0),(.009,.006,1.025),'#165161',.001)
        box((-.153,-.72,t*.205),(1.286,.006,.009),'#165161',.001)
    for j in range(6):
        box((-.16,-.73,-.42+.165*j),(.037,.025,.093),orange,.008)
    points=[(-.75,-.18),(-.617,-.174),(-.525,-.262),(-.43,-.142),(-.319,-.201),
            (-.188,-.201),(-.126,.22),(.001,.223),(.107,.159),(.221,.286),(.351,.235),(.455,.25)]
    tube([(x,-.743,z) for x,z in points],.031,'#34FFD1')
    ball((-.157,-.76,.015),.069,orange)
    for j,z in enumerate((-.37,.017,.398)):
        a_dial(.731,-.688,z,.142,.112,navy,.026)
        a_dial(.731,-.761,z,.107,.109,[orange,chrome,chrome][j],.025)
        box((.738,-.819,z+.051),(.019,.01,.071),ink,.003)
    for x in (-.685,.685):
        for y in (-.3,.27):
            cyl((x,y,-.773),.125,.106,rubber,.022)
    box((0,.5,0),(1.683,.088,1.119),navy,.044)
    for j in range(8):
        box(((j-3.5)*.162,.553,.07),(.079,.025,.599),rubber,.012)
    for x in (-.92,.92):
        for j in range(4):
            box((x,-.114+.135*j,.02),(.137,.065,.572),ink,.029)

def a_grid():
    # Interlocked tiles spelling CLOUD across and BOOKS down.
    box((0,0,0),(1.992,.401,1.992),navy,.132)
    box((0,0,0),(2.011,.143,2.011),teal,.068)
    dark={(0,0),(0,3),(0,4),(1,1),(3,3),(4,0),(4,1),(4,4)}
    for s in (-1,1):
        for j in range(5):
            for k in range(5):
                x,z=s*(2-j)*.376,(2-k)*.376
                char='CLOUD'[j] if k==2 else 'BOOKS'[k] if j==2 else ''
                h=.124 if char else .073
                col=ink if (j,k) in dark else teal if j==2 and k!=2 else cream
                box((x,s*(.189+h*.5),z),(.358,h,.358),col,.038)
                if char:
                    label(char,(x,s*(.191+h),z),.205,white if col==teal else navy,
                          .008,.002,(90,0,180 if s>0 else 0))

def a_cloud(pos, scale, mat):
    """One soft, continuous shell. Interpolate edge crossings on a signed distance grid."""
    import numpy as np
    grid=np.mgrid[-1.095:1.095:78j, -.58:.58:43j, -.65:.84:54j]
    X,Y,Z=grid
    d=1
    for x,z,a,b,c in ((-.58,-.133,.421,.368,.421),(.585,-.122,.416,.372,.435),
                      (-.063,.139,.577,.49,.576),(0,-.218,.829,.38,.342)):
        e=(np.sqrt(((X-x)/a)**2+(Y/b)**2+((Z-z)/c)**2)-1)*min(a,b,c)
        d=np.minimum(d,e)-np.maximum(0,.12-np.abs(d-e))**2/.48
    accum=np.zeros_like(grid)
    count=np.zeros_like(d)
    corners=[]
    unit=np.eye(3,dtype=int)
    for axis in range(3):
        n,m,k=unit[axis],unit[(axis+1)%3],unit[(axis+2)%3]
        p=np.array(np.nonzero((d<0)!=(np.roll(d,-1,axis)<0))).T
        a,b=tuple(p.T),tuple((p+n).T)
        meet=grid[:,*a]+(grid[:,*b]-grid[:,*a])*(d[a]/(d[a]-d[b]))
        quad=np.stack([p-m-k,p-k,p,p-m],axis=1)
        for idx in quad.transpose(1,2,0):
            accum[:,*idx]+=meet
            count[tuple(idx)]+=1
        quad[d[a]>0]=quad[d[a]>0,::-1]
        corners.append(quad)
    idx=count>0
    verts=(accum[:,idx]/count[idx]).T*scale+np.asarray(pos)
    ids=np.zeros_like(count,dtype=int)
    ids[idx]=np.arange(len(verts))
    faces=ids[tuple(np.concatenate(corners).transpose(2,0,1))]
    mesh=bpy.data.meshes.new("Cloud")
    mesh.from_pydata(verts.tolist(),[],faces.tolist())
    mesh.update()
    for p in mesh.polygons: p.use_smooth=True
    obj=bpy.data.objects.new("Cloud",mesh)
    bpy.context.collection.objects.link(obj)
    apply_mat(obj,mat)
    return obj

def a_words():
    a_cloud((0,0,.045),1.05,'#198FE8')
    for s in (-1,1):
        for x,z,char,h,tint in [(-.565,-.011,'A',.373,white),(.0,.043,'B',.592,yellow),
                                (.524,-.011,'C',.413,white)]:
            label(char,(-s*x,s*(.404 if x else .513),z),h,tint,.154,.015,(90,0,180 if s>0 else 0))

def a_controls():
    a_cloud((0,.126,.282),1.035,cyan)
    box((.015,-.316,-.302),(1.55,.352,1.04),navy,.162)
    box((.015,-.436,-.302),(1.544,.173,1.032),chrome,.083)
    box((.015,-.49,-.302),(1.458,.112,.945),navy,.055)
    for x,z,tint in [(-.318,-.029,mint),(.339,-.307,orange),(-.081,-.583,yellow)]:
        box((.015,-.54,z),(1.237,.064,.103),ink,.032)
        box((.015,-.57,z),(1.176,.034,.039),silver,.015)
        a_dial(x,-.596,z,.141,.096,chrome,.028)
        a_dial(x,-.646,z,.112,.075,tint,.028)

def a_security():
    a_cloud((-.12,.154,.256),1.00,'#E5F5FF')
    shield=[(0,.66),(.291,.53),(.596,.441),(.552,-.11),(.488,-.291),(.331,-.48),
            (0,-.69),(-.331,-.48),(-.488,-.291),(-.552,-.11),(-.596,.441),(-.291,.53)]
    for r,y,depth,mat,b in [(1,-.286,.246,chrome,.061),(.91,-.454,.081,navy,.038),
                            (.84,-.49,.053,blue,.05)]:
        plate([(.255+x*r,-.225+z*r) for x,z in shield],y,depth,mat,b)
    tick=[(-.334,.019),(-.233,.126),(-.082,-.028),(.218,.271),(.33,.17),(-.081,-.25)]
    plate([(.255+x,-.225+z) for x,z in tick],-.582,.092,white,.026)

def a_threat():
    a_cloud((-.096,.138,.25),1,'#34557E')
    for w,y,d,mat,b in [(.716,-.337,.238,ink,.122),(.62,-.518,.075,yellow,.103)]:
        plate([(.233+x,-.373+z) for x,z in [(0,w*1.156),(w,-w*.578),(-w,-w*.578)]],y,d,mat,b)
    plate([(.178,-.374),(.288,-.374),(.312,.032),(.154,.032)],-.66,.055,ink,.023)
    a_dial(.233,-.665,-.548,.095,.069,ink,.02)

def a_tools():
    a_cloud((-.105,.125,.245),1.038,'#0074C9')
    # Forged open-end wrench with an enamel insert and a ring on the grip.
    head=[(.293,.2),(.318,.078),(.312,-.083),(.261,-.184),(.138,-.277),
          (-.106,-.277),(-.243,-.201),(-.323,-.09),(-.339,.059),(-.282,.213),
          (-.156,.295),(-.156,.007),(-.012,-.084),(.154,.007),(.154,.295)]
    items=[plate([(x,z+.509) for x,z in head],-.414,.176,chrome,.033),
           box((0,-.415,-.132),(.253,.216,.947),chrome,.072),
           box((0,-.503,-.135),(.155,.079,.708),orange,.039),
           torus((0,-.415,-.661),.159,.093,chrome,(90,0,0))]
    rotate(items,(0,-.415,0),(0,46,0))
    for obj in items:
        obj.location.x+=.145
        obj.location.z-=.223

def a_gauge():
    # Machined radial instrument. Front bezel, enamel face, graduations and pointer.
    a_dial(0,0,0,.947,.651,navy,.132)
    for y,r,t,m in [(.224,.903,.042,steel),(-.148,.945,.023,mint),(-.269,.907,.086,chrome),
                    (-.30,.807,.045,navy),(-.362,.891,.019,silver)]:
        torus((0,y,0),r,t,m,(90,0,0))
    a_dial(0,-.321,0,.829,.097,'#061C35',.042)
    for j in range(21):
        t=radians(-130+13*j)
        size=.164 if j%2==0 else .083
        col=mint if j<12 else yellow if j<16 else red
        r=.767-size*.5
        box((r*sin(t),-.383,r*cos(t)),(.062 if j%2==0 else .034,.032,size),col,.009,(0,13*j-130,0))
    label('Mbps',(0,-.383,-.377),.141,white,.017,.001)
    for x in (-.141,0,.141):
        box((x,-.389,-.56),(.083,.026,.046),mint,.009)
    pointer=plate([(-.061,-.204),(.061,-.204),(.009,.718),(-.009,.718)],-.424,.034,red,.015)
    rotate([pointer],(0,-.424,0),(0,55,0))
    for r,y,m in [(.154,-.422,chrome),(.117,-.475,red),(.071,-.511,chrome)]:
        a_dial(0,y,0,r,.057,m,.019)
    a_dial(0,.32,0,.711,.095,steel,.033)
    a_dial(0,.364,0,.568,.066,navy,.024)
    for j in range(-2,3):
        box((0,.398,j*.145),(.76-.061*j*j,.026,.063),rubber,.011)
    for j in range(4):
        a_dial(.637*sin(.25*pi+.5*pi*j),.369,.637*cos(.25*pi+.5*pi*j),.044,.028,chrome,.01)


# App Store miniatures: networking labs, entrance exams and research.
def build_b(i):
    def bez(a, b, c, d, n=18):
        pts = []
        for k in range(n+1):
            t, u = k/n, 1-k/n
            pts.append(tuple(u**3*p + 3*u*u*t*q + 3*u*t*t*r + t**3*s for p,q,r,s in zip(a,b,c,d)))
        return pts

    if i == 10:  # Two-band access point
        box((0,0,-.51), (1.93,1.04,.48), navy, .145)
        box((0,0,-.39), (1.92,1.03,.165), cyan, .074)
        box((0,0,-.295), (1.97,1.08,.222), white, .103)
        for sign in (-1,1):
            for y in (-.31,.31):
                cyl((sign*.68,y,-.742),.121,.084,rubber,.024)
            for j in range(5):
                box((sign*.715, -.29+.1*j,-.183),(.228,.044,.014),steel,.006)
            x = sign*.605
            cyl((x,.31,-.154),.135,.127,steel,.032)
            ball((x,.31,-.061),.119,ink)
            rod((x,.31,-.071),(sign*.858,.31,.945),.085,navy,.046)
            rod((sign*.842,.31,.878),(sign*.86,.31,.955),.085,cyan,.024)
            rod((sign*.628,.31,.019),(sign*.665,.31,.168),.103,ink,.026)
            for j in range(3):
                box((sign*.966, .12*(j-1), -.553),(.018,.054,.116),ink,.008)
        box((0,-.52,-.549),(1.37,.037,.172),black,.018)
        for j,mat in enumerate([mint,mint,mint,mint,orange]):
            ball((-.48+.24*j,-.55,-.55),(.064,.036,.051),mat)
        for j in range(4):
            box((-.477+.318*j,.519,-.552),(.251,.045,.17),gold,.018)
            box((-.477+.318*j,.543,-.552),(.184,.015,.114),ink,.007)
        # Wireless arcs with softly capped tips.
        ball((0,.062,.065),.101,teal)
        for r in (.298,.558):
            pts=[(r*sin(a),.062,.065+r*cos(a)) for a in [radians(-52+104*j/28) for j in range(29)]]
            tube(pts,.068,teal)
            for end in [pts[0],pts[-1]]:
                ball(end,.068,teal)

    elif i == 11:  # Enamel first aid case with steel clasps and moulded grip
        box((0,0,-.163),(1.903,.373,1.348),ink,.146)
        for s in (-1,1):
            box((0,s*.204,-.163),(1.985,.389,1.415),red,.187)
            box((0,s*.101,-.163),(1.975,.139,1.40),'#ba152e',.065)
            for k in (-1,1):
                box((k*.665,s*.113,.542),(.238,.209,.072),silver,.026)
                box((k*.665,s*.078,.575),(.167,.143,.054),chrome,.021)
            # Raised porcelain cross
            cross=[(-.142,.447),(.142,.447),(.142,.142),(.447,.142),(.447,-.142),(.142,-.142),
                   (.142,-.447),(-.142,-.447),(-.142,-.142),(-.447,-.142),(-.447,.142),(-.142,.142)]
            plate([(x,z-.16) for x,z in cross],s*.418,.082,white,.024)
            box((s*.655,0,-.871),(.266,.47,.087),ink,.038)
            box((s*.356,0,.557),(.238,.224,.103),silver,.031)
            box((s*.356,0,.712),(.153,.161,.334),ink,.069)
        box((0,0,.871),(.855,.2,.19),ink,.09)
        box((0,0,.883),(.5,.207,.197),rubber,.08)

    elif i == 12:  # Classical university building, domed cap and gilded crest
        box((0,0,-.734),(2.14,1.284,.154),navy,.052)
        box((0,0,-.603),(1.952,1.13,.147),cream,.033)
        box((0,0,-.506),(1.895,1.09,.054),brass,.018)
        box((0,0,-.075),(1.628,.532,.897),teal,.048)
        for s in (-1,1):
            box((0,s*.278,-.198),(.349,.071,.583),navy,.024)
            box((0,s*.313,-.205),(.025,.032,.551),gold,.009)
            for x in (-.724,-.245,.245,.724):
                cyl((x,s*.412,-.067),.097,.729,cream,.019,top=.081)
                for z in [-.436,.295]:
                    box((x,s*.412,z),(.26,.258,.086),cream,.016)
                    cyl((x,s*.412,z+(.058 if z < 0 else -.058)),.117,.054,gold,.015)
        box((0,0,.35),(1.94,1.178,.102),cream,.026)
        box((0,0,.418),(2.028,1.226,.073),brass,.023)
        plate([(-.973,.453),(.973,.453),(0,.818)],0,1.145,'#94273f',.031)
        for s in (-1,1):
            plate([(-.778,.508),(.778,.508),(0,.783)],s*.584,.044,cream,.012)
            cyl((0,s*.638,.614),.102,.07,gold,.016,rot=(90,0,0))
        ball((0,0,.717),(.49,.478,.467),teal)
        cyl((0,0,1.17),.085,.086,brass,.013)
        ball((0,0,1.236),.076,gold)

    elif i == 13:  # Trophy with turned hollow bowl and two cast handles
        box((0,0,-.947),(1.12,.865,.134),navy,.049)
        box((0,0,-.788),(.975,.715,.273),ink,.047)
        box((0,0,-.655),(1.026,.771,.079),gold,.029)
        for s in (-1,1):
            box((0,s*.362,-.791),(.609,.052,.161),brass,.018)
            for k in (-1,1):
                ball((k*.242,s*.39,-.791),.023,chrome)
        cyl((0,0,-.587),.36,.097,gold,.021)
        cyl((0,0,-.476),.312,.178,gold,.022,top=.116)
        cyl((0,0,-.294),.113,.278,gold,.016)
        torus((0,0,-.324),.131,.044,brass)
        profile = bez((.001,-.205),(.523,-.153),(.536,.309),(.59,.82))
        profile += [(.575,.842),(.529,.84)]
        profile += bez((.52,.818),(.465,.314),(.46,-.059),(.001,-.106))
        segments=64
        vertices=[(r*cos(t*2*pi/segments),r*sin(t*2*pi/segments),z) for r,z in profile for t in range(segments)]
        faces=[(k*segments+j,k*segments+(j+1)%segments,(k+1)*segments+(j+1)%segments,(k+1)*segments+j)
               for k in range(len(profile)-1) for j in range(segments)]
        mesh=bpy.data.meshes.new("Bowl")
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        obj=bpy.data.objects.new("Bowl",mesh)
        bpy.context.collection.objects.link(obj)
        for p in mesh.polygons:
            p.use_smooth=True
        apply_mat(obj,gold)
        torus((0,0,.827),.565,.049,gold)
        for s in (-1,1):
            a=(s*.511,0,.593)
            b=(s*.85,0,.692)
            c=(s*.342,0,.044)
            handle=bez(a,(s*.578,0,.594),(s*.68,0,.828),b)+bez(b,(s*1.006,0,.566),(s*.747,0,.113),c)[1:]
            tube(handle,.067,gold)
            ball((s*.413,0,.061),.082,gold)
            # Dark blue enamel star in a bezel
            bezel=cyl((0,s*.515,.388),.255,.086,brass,.023,(90,0,0))
            enamel=cyl((0,s*.556,.388),.225,.045,navy,.016,(90,0,0))
            pts=[]
            for j in range(10):
                r=.174 if j%2==0 else .083
                pts.append((r*sin(j*pi/5),.388+r*cos(j*pi/5)))
            badge=plate(pts,s*.584,.03,gold,.009)
            rotate([bezel,enamel,badge],(0,s*.515,.388),(-s*10,0,0))

    elif i == 14:  # Calculator
        items=[]
        def add(*args):
            items.extend(args)
        add(box((0,0,0),(1.524,.477,1.97),navy,.152),
            box((0,.031,0),(1.538,.136,1.974),silver,.064),
            box((0,-.237,.57),(1.297,.093,.536),black,.044),
            box((0,-.28,.57),(1.184,.036,.417),'#71eacc',.015),
            label("123",(.143,-.306,.573),.276,ink,.014,.003))
        for row in range(4):
            for col in range(4):
                x,z=-.477+.318*col,.107-.254*row
                add(box((x,-.268,z),(.269,.126,.207),
                        (orange if row==3 else yellow) if col==3 else (cyan if row==0 else white),.049))
        add(box((.477,-.339,.107),(.134,.02,.027),ink,.009),
            box((.477,-.338,.107),(.027,.02,.134),ink,.009),
            box((.477,-.339,-.147),(.134,.02,.029),ink,.009))
        for s in (-1,1):
            add(box((.477,-.339,-.401),(.144,.02,.028),ink,.009,(0,45*s,0)),
                box((.477,-.339,-.655+s*.033),(.125,.02,.024),ink,.009))
        add(box((0,.241,.364),(1.265,.037,.893),ink,.016))
        for j in range(3):
            add(box((0,.269,.541-.101*j),(.821,.026,.034),steel,.012))
        rotate(items,(0,0,0),(-13,-7,0))

    elif i == 15:  # Isolated control and forwarding tiers
        for z,mat,accent in [(-.57,blue,cyan),(.29,teal,mint)]:
            box((0,0,z),(1.61,1.61,.27),mat,.129)
            box((0,0,z-.018),(1.608,1.608,.053),accent,.026)
            points=[(-.45,.204,z+.165),(.41,.388,z+.165),(.13,-.437,z+.165)]
            for j,a in enumerate(points):
                rod(a,points[(j+1)%3],.042,cream)
                cyl(a,.164,.088,silver,.025)
                ball((a[0],a[1],a[2]+.067),.136,orange if j==2 else gold)
        for x,y in [(-.611,-.611),(.611,-.611),(.611,.611),(-.611,.611)]:
            rod((x,y,-.49),(x,y,.261),.038,steel)
            for z in [-.404,.119]:
                cyl((x,y,z),.071,.088,brass,.024)

    elif i == 16:  # Patch lead with two eight-contact RJ45 plugs
        cable=bez((-.462,-.176,-.098),(-.461,-.176,-1.15),(.503,.13,-1.221),(.503,.13,-.37),32)
        tube(cable,.116,blue)
        for x,y,z,tilt in [(-.462,-.176,-.112,-12),(.503,.13,-.375,13)]:
            parts=[]
            def plug(part):
                parts.append(part)
            plug(cyl((x,y,z+.138),.151,.297,blue,.029,top=.242))
            for j in range(3):
                plug(box((x,y,z+.126+.087*j),(.397+.06*j,.31+.044*j,.068),'#265bd8',.033))
            plug(box((x,y,z+.4),(.565,.453,.226),blue,.065))
            plug(box((x,y,z+.756),(.548,.402,.557),'#b1e3f8',.041))
            plug(box((x,y-.208,z+.859),(.502,.061,.298),navy,.029))
            for j in range(8):
                plug(box((x-.212+.06057*j,y-.235,z+.864),(.044,.059,.25),gold,.014))
            for j,mat in enumerate([orange,'#1aa894',blue,orange]):
                plug(box((x-.15+.1*j,y-.202,z+.606),(.07,.03,.139),mat,.013))
            plug(box((x,y+.212,z+.875),(.226,.108,.168),white,.021))
            plug(box((x,y+.3,z+.679),(.211,.086,.378),white,.028,(22,0,0)))
            rotate(parts,(x,y,z),(0,tilt,0))

    elif i == 17:  # Two inputs, three hidden units and two outputs
        layers=[
            [(-.723,-.111,-.352),(-.723,-.111,.352)],
            [(0,.095,-.709),(0,-.14,0),(0,.095,.709)],
            [(.723,.08,-.352),(.723,.08,.352)]
        ]
        for layer,mat in zip(layers,[teal,blue,orange]):
            for pos in layer:
                ball(pos,.21,mat)
        for first,second in zip(layers,layers[1:]):
            for p in first:
                for q in second:
                    rod(p,q,.038,steel)
                    # Gold crimp at each end of a connection
                    length=sqrt(sum((u-v)**2 for u,v in zip(p,q)))
                    for a,b in [(p,q),(q,p)]:
                        def along(t):
                            return tuple(x+(y-x)*t/length for x,y in zip(a,b))
                        rod(along(.19),along(.252),.053,gold)

    elif i == 18:  # Ceramic chip with edge contacts and thermal spreader
        parts=[]
        def chip(p):
            parts.append(p)
        chip(box((0,0,0),(1.5,.428,1.5),navy,.095))
        chip(box((0,-.199,0),(1.349,.098,1.349),teal,.045))
        chip(box((0,-.253,0),(1.099,.125,1.099),silver,.06))
        chip(box((0,-.314,0),(.984,.078,.984),ink,.038))
        chip(label("AI",(0,-.36,.012),.435,white,.034,.008))
        chip(cyl((-.562,-.257,.562),.049,.03,gold,.012,(90,0,0)))
        for s in [-1,1]:
            for j in range(5):
                d=(j-2)*.247
                chip(box((d,0,s*.847),(.115,.15,.286),gold,.031))
                chip(box((s*.847,0,d),(.286,.15,.115),gold,.031))
                chip(box((d,.091,s*.992),(.115,.257,.107),brass,.028))
                chip(box((s*.992,.091,d),(.107,.257,.115),brass,.028))
                chip(box((d,-.249,s*.599),(.047,.014,.135),gold,.006))
                chip(box((s*.599,-.249,d),(.135,.014,.047),gold,.006))
        chip(box((0,.211,0),(1.138,.073,1.138),steel,.036))
        for u in [-1,0,1]:
            for v in [-1,0,1]:
                chip(cyl((u*.324,.261,v*.324),.094,.062,gold,.019,(90,0,0)))
        rotate(parts,(0,0,0),(-11,-8,0))

    elif i == 19:  # Three-dimensional growth chart
        for j,(h,mat) in enumerate([(.379,cyan),(.626,teal),(.862,blue),(1.186,'#2744c3')]):
            x=(j-1.5)*.467
            box((x,0,h/2-.832),(.405,.564,h),mat,.062)
        box((0,0,-.875),(2.061,.789,.144),navy,.062)
        # Rising sweep, with the arrowhead aimed along the tangent.
        edge=bez((-.926,-.161),(-.248,-.012),(.036,.155),(.597,.739),28)
        outline=[(x-.033,z+.066) for x,z in edge]+[(.453,.875),(.896,1.006),(.763,.559)]
        outline.extend([(x+.033,z-.066) for x,z in edge[::-1]])
        plate([(x, z+.077) for x,z in outline],-.197,.171,red,.025)


# Physical models for the networking, classroom and utility collections.
def c_lathe(profile,mat,N=64):
    # Walk from bottom to top along the outer wall, then down the inside.
    verts=[(r*cos(k*tau/N),r*sin(k*tau/N),z) for r,z in profile for k in range(N)]
    faces=[(j*N+k,j*N+(k+1)%N,(j+1)*N+(k+1)%N,(j+1)*N+k) for j in range(len(profile)-1) for k in range(N)]
    mesh=bpy.data.meshes.new('Turned profile')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    o=bpy.data.objects.new('Turned profile',mesh)
    bpy.context.collection.objects.link(o)
    for p in mesh.polygons:p.use_smooth=True
    apply_mat(o,mat)
    return o

def c_parcel():
    # Folded kraft paper flaps, taped centre seam and a shipping label.
    kraft='#df9249'
    face='#f9b965'
    edge='#bf7336'
    tape='#ffe2a3'
    box((0,0,0),(1.72,1.40,1.36),edge,.055)
    for s in [-1,1]:
        box((s*.433,0,0),(.848,1.405,1.397),face,.025)
        box((0,s*.705,0),(1.694,.017,1.312),kraft,.006)
        box((s*.863,0,0),(.024,1.359,1.32),kraft,.008)
        for k in (-1,1):
            box((0,s*.718,k*.517),(.344,.016,.326),tape,.005)
            box((0,s*.724,k*.606),(.021,.015,.169),edge,.004)
            box((s*.086,0,k*.702),(.163,1.415,.017),tape,.005)
    # Large shipping sticker on top and side face.
    box((.476,-.114,.716),(.465,.767,.019),white,.009,rot=(0,0,-7))
    for k in range(4):box((.48-.028*k,.08-.117*k,.73),(.291 if k<3 else .172,.036,.012),navy,.004,rot=(0,0,-7))
    for s in [-1,1]:
        box((-.322,.735*s,-.024),(.836,.024,.520),cream,.011)
        box((-.516,.755*s,.108),(.293,.021,.088),red,.008)
        box((-.133,.755*s,.104),(.225,.018,.034),ink,.006)
        for j,w in enumerate([3,1,2,1,3,2,3,2,1,2,1,3]):
            box(((-.657+.061*j),.753*s,-.084),(.014*w,.017,.196),ink,.003)
        # This way up.
        for x in (.34,.59):
            plate([(x-.04,-.177),(x+.04,-.177),(x+.04,.045),(x+.099,.045),(x,.195),(x-.099,.045),(x-.04,.045)],s*.727,.014,ink,.003)
        box((.463,s*.726,-.229),(.475,.015,.041),ink,.005)
        box((s*.882,.027,.065),(.023,.706,.499),white,.01)
        for j in range(3):
            box((s*.895,-.036,.175-.108*j),(.018,.406 if j<2 else .306,.035),ink,.003)
        box((s*.888,-.4,-.417),(.019,.359,.164),red,.005)
        # Fragile icon on the side sticker.
        box((s*.901,.253,.103),(.017,.065,.24),red,.004)

def c_filter():
    # Machined funnel, rolled lip, colored input and output packets.
    c_lathe([(.148,-.628),(.17,-.61),(.171,-.35),(.184,-.286),(.22,-.229),
             (.763,.299),(.786,.341),(.788,.448),(.781,.473),(.762,.492),
             (.744,.49),(.722,.468),(.716,.447),(.711,.37),(.689,.341),
             (.145,-.197),(.125,-.235),(.117,-.291),(.117,-.617),(.137,-.628),(.148,-.628)],'#0072d4')
    torus((0,0,.448),.766,.05,silver)
    torus((0,0,-.588),.16,.034,steel)
    torus((0,0,-.286),.173,.026,cyan)
    cyl((0,0,-.325),.126,.009,ink,.003)
    box((-.381,.048,.847),(.413,.413,.413),red,.073,(15,17,20))
    box((.31,.1,1.025),(.363,.363,.363),yellow,.065,(-8,22,-12))
    box((.18,-.184,.54),(.39,.39,.39),mint,.065,(14,-9,29))
    box((.007,-.038,-.89),(.326,.326,.326),mint,.063,(7,-14,31))

def c_globe():
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    # Raised continents over a blue ocean. Refine triangles until the spherical
    # patches sit just above the surface without cutting through the ocean.
    ball((0,0,0),.72,'#006cd5')
    def patch(poly):
        pts=[Vector((float(x),float(y),0)) for x,y in poly]
        vertices=[]; faces=[]
        def vec(p,r):
            a=radians(p.x-16); b=radians(p.y)
            return (r*sin(a)*cos(b),-r*cos(a)*cos(b),r*sin(b))
        def tri(a,b,c):
            d,e,f=(a-b).length,(b-c).length,(c-a).length
            if max(d,e,f)>11:
                if d>=e and d>=f: u,v,w=a,b,c
                elif e>=f: u,v,w=b,c,a
                else:u,v,w=c,a,b
                m=(u+v)*.5
                tri(u,m,w); tri(m,v,w)
            else:
                k=len(vertices)
                vertices.extend(vec(p,.741) for p in [a,b,c])
                faces.append((k,k+1,k+2))
        for abc in tessellate_polygon([pts]):
            tri(*(pts[j] if isinstance(j,int) else j for j in abc))
        limit=len(vertices)
        for a,b in zip(pts,pts[1:]+pts[:1]):
            n=ceil((a-b).length/8)
            for j in range(n):
                v=a.lerp(b,j/n);w=a.lerp(b,(j+1)/n)
                k=len(vertices)
                vertices.extend([vec(v,.741),vec(v,.70),vec(w,.70),vec(w,.741)])
                faces.append((k,k+1,k+2,k+3))
        mesh=bpy.data.meshes.new('Coastline')
        mesh.from_pydata(vertices,[],faces); mesh.update()
        for p in mesh.polygons:p.use_smooth=True
        mesh.normals_split_custom_set_from_vertices([Vector(v).normalized() for v in vertices[:limit]]+[(0.,0.,0.)]*(len(vertices)-limit))
        o=bpy.data.objects.new('Coastline',mesh); bpy.context.collection.objects.link(o)
        apply_mat(o,'#55db93')
    patch([(-18,17),(-9,36),(10,38),(20,32),(32,31),(43,12),(51,12),(42,-6),(36,-22),(24,-35),(15,-30),(10,-6),(4,4),(-12,6)])
    patch([(-10,37),(-9,45),(-2,46),(6,54),(15,55),(24,60),(9,60),(23,71),(40,68),(62,72),(90,75),(110,72),(130,74),(174,63),(165,53),(137,47),(124,34),(115,24),(102,16),(104,3),(93,16),(86,21),(77,7),(65,25),(57,24),(52,28),(57,18),(46,13),(35,32),(29,41),(16,39),(10,44),(0,38)])
    patch([(112,-23),(133,-12),(142,-16),(154,-27),(143,-39),(130,-32),(115,-34)])
    patch([(-164,64),(-148,72),(-112,76),(-85,70),(-60,57),(-69,46),(-82,28),(-88,32),(-100,24),(-83,12),(-88,9),(-111,21),(-127,49),(-150,60)])
    patch([(-79,7),(-64,12),(-48,2),(-35,-8),(-54,-33),(-70,-54),(-75,-16),(-82,-4)])
    patch([(-57,60),(-66,79),(-22,82),(-21,71),(-47,60)])
    patch([(44,-24),(48,-14),(51,-21),(48,-27)])
    # An ivory folded dart fixed tangentially to a brass flight path.
    torus((0,0,0),.922,.018,gold,(32,-23,0))
    pivot=(0,0,0)
    wings=[]
    for s in [-1,1]:
        wing=plate([(-.36,.0),(-.444,s*.294),(.45,0)],-.921,.06,white,.014)
        wings.append(wing)
    wings.append(plate([(-.414,-.035),(-.241,-.124),(.435,0)],-.964,.052,orange,.01))
    wings.append(rod((-.362,-.971,0),(.404,-.971,0),.022,silver))
    rotate(wings,pivot,(0,0,30))
    rotate(wings,pivot,(32,-23,0))

def c_robot():
    # Two-piece rounded shell and flush glass visor.
    box((0,.052,.015),(1.714,1.205,1.375),white,.378)
    box((0,-.018,.014),(1.764,.475,1.408),teal,.201)
    box((0,-.251,.015),(1.735,.694,1.383),white,.334)
    box((0,-.482,.013),(1.512,.405,1.075),steel,.195)
    box((0,-.526,.011),(1.466,.394,1.013),ink,.187)
    for s in [-1,1]:
        ball((s*.329,-.72,.067),(.096,.041,.184),'#00eaff')
        ball((s*.319,-.76,.149),(.036,.012,.046),white)
        box((s*.477,-.726,-.153),(.15,.021,.046),'#fa6973',.01)
        cyl((s*.853,.014,.024),.461,.174,rubber,.048,(0,90,0))
        cyl((s*.952,.014,.024),.421,.192,teal,.066,(0,90,0))
        cyl((s*1.043,.014,.024),.277,.062,silver,.026,(0,90,0))
        cyl((s*1.081,.014,.024),.193,.068,orange,.029,(0,90,0))
    tube([(.162*cos(a),-.736,-.169-.1*sin(a)) for a in [pi*k/18 for k in range(19)]],.028,cyan)
    for x in [-.162,.162]:ball((x,-.736,-.169),.028,cyan)
    cyl((0,.04,.715),.149,.123,teal,.028)
    cyl((0,.04,.864),.04,.256,chrome,.013)
    ball((0,.04,1.048),.145,orange)
    box((0,.649,.027),(1.067,.076,.625),silver,.036)
    for k in range(5):box(((k-2)*.155,.687,.018),(.073,.024,.32),rubber,.011)
    cyl((0,.015,-.724),.446,.175,teal,.041)

def c_sequence():
    for x,z,letter,colour,ang in [(-.48,-.418,'A',red,-7),(.48,-.418,'B',blue,6),(-.024,.46,'C','#ffad10',-16)]:
        center=(x,0,z)
        objs=[box(center,(.879,.879,.879),colour,.108)]
        for k in range(4):
            front=[box((x,-.439,z),(.695,.043,.695),cream,.02),
                   label(letter,(x,-.463,z),.5,colour,.028,.008)]
            rotate(front,center,(0,0,k*90))
            objs.extend(front)
        for s in [-1,1]:
            objs.append(box((x,0,z+.439*s),(.681,.681,.034),cream,.015))
            for j in range(ord(letter)-64):
                t=.192*(j-(ord(letter)-65)/2)
                objs.append(cyl((x+t,t,z+.461*s),.084,.019,colour,.008))
        rotate(objs,center,(0,0,ang))

def build_c(i):
    globals()['c_'+('parcel','filter','globe','robot','sequence','','metronome','rocket','urdu','lecture','toolbox','microscope')[i-20]]()

def c_metronome():
    # Lacquered cabinet, pendulum, sliding weight, timing scale and winding key.
    wood='#ac122d'
    dark='#631326'
    for s in [-1,1]:
        for f in [-1,1]:cyl((s*.459,f*.322,-.875),.102,.124,rubber,.027)
    plate([(-.602,-.748),(.602,-.748),(.21,.908),(-.21,.908)],0,.788,wood,.072)
    box((0,0,-.742),(1.396,1.011,.218),dark,.07)
    box((0,0,-.695),(1.426,1.023,.045),gold,.019)
    box((0,0,.918),(.544,.935,.115),gold,.045)
    plate([(-.482,-.4),(.482,-.4),(.194,.807),(-.194,.807)],-.466,.05,gold,.017)
    plate([(-.443,-.363),(.443,-.363),(.169,.766),(-.169,.766)],-.495,.029,ink,.016)
    box((0,-.532,.192),(.19,.023,1.062),cream,.011)
    for j in range(14):
        box((-.013,-.551,.691-.074*j),(.138 if j%3==0 else .071,.021,.018),navy,.005)
    box((0,-.505,-.462),(1.193,.151,.349),wood,.049)
    box((0,-.538,-.325),(1.133,.143,.059),gold,.026)
    pivot=(0,-.609,-.307)
    pendulum=[box((0,-.61,.388),(.078,.084,1.50),gold,.028),
              box((0,-.626,.48),(.296,.166,.225),silver,.038),
              box((0,-.628,.527),(.322,.176,.078),gold,.026)]
    rotate(pendulum,pivot,(0,26,0))
    for r,y,m in [(.164,-.612,gold),(.102,-.673,chrome),(.059,-.687,black)]:
        cyl((0,y,-.309),r,.079,m,.019,(90,0,0))
    cyl((.654,.0,-.476),.057,.264,gold,.014,(0,90,0))
    box((.787,.0,-.476),(.079,.126,.314),gold,.039)
    for j in range(4):
        box((0,.466,.373-.109*j),(.413,.039,.053),dark,.018)

def c_rocket():
    # Ogive nose, circular porthole, four swept fins and a turned nozzle.
    parts=set(bpy.context.scene.objects)
    c_lathe([(.002,-.687),(.285,-.687),(.329,-.661),(.36,-.557),(.395,-.349),(.403,-.153),(.392,.135),(.359,.324),(.31,.472),(.298,.504),(.001,.507)],white)
    c_lathe([(.29,.46),(.32,.473),(.318,.503),(.273,.635),(.22,.752),(.15,.871),(.082,.954),(.039,.993),(.001,1.011)],'#fe342f')
    torus((0,0,.475),.313,.021,steel)
    torus((0,0,-.592),.343,.026,red)
    for a in [0,90,180,270]:
        fin=plate([(.296,-.541),(.322,-.098),(.523,-.253),(.642,-.441),(.681,-.656),(.667,-.802),(.599,-.803),(.502,-.641)],0,.105,red,.031)
        rotate([fin],(0,0,0),(0,0,a+21))
    for s in [-1,1]:
        cyl((0,s*.368,.118),.231,.092,navy,.024,(90,0,0))
        torus((0,s*.419,.118),.19,.039,chrome,(90,0,0))
        ball((0,s*.413,.118),(.163,.055,.163),blue)
        ball((-.057,s*.461,.178),(.049,.012,.027),white)
    cyl((0,0,-.711),.255,.194,ink,.014,top=.213)
    torus((0,0,-.803),.24,.027,steel)
    c_lathe([(.001,-1.395),(.08,-1.243),(.147,-1.145),(.188,-1.04),(.206,-.903),(.187,-.773)],orange)
    c_lathe([(.001,-1.255),(.067,-1.137),(.135,-1.014),(.12,-.849)],yellow).location.y=-.077
    rotate([o for o in bpy.context.scene.objects if o not in parts],(0,0,0),(0,32,0))

def c_urdu():
    # Hand-lettered Urdu in a raised porcelain script.
    a_cloud((0,0,.016),1.05,'#00945e')
    letters=[
        [(349,480),(354,453),(360,364),(366,340),(376,305),(390,307),(387,370),(381,425),(373,457),(363,481)],
        [(242,515),(238,503),(266,483),(286,465),(301,447),(317,410),(332,411),(327,439),(317,472),(305,491),(292,501),(278,506)],
        [(177,520),(172,508),(205,490),(224,474),(225,465),(216,456),(194,446),(202,420),(211,403),(219,402),(233,414),(241,428),(242,453),(236,473),(225,494),(210,508)],
        [(99,520),(96,509),(120,494),(142,478),(151,462),(139,464),(127,461),(120,452),(120,438),(126,419),(137,407),(149,405),(159,410),(167,426),(169,444),(164,471),(153,493),(142,504),(123,513)]
    ]
    for s in [-1,1]:
        for glyph in letters:
            plate([(-s*(x-243)*.00424,(413-z)*.0035+.037) for x,z in glyph],.417*s,.254,white,.009)

def c_lecture():
    # Two bound textbooks. Offset the spines, then set a mortarboard above them.
    for z,col,angle in [(-.668,navy,-7),(-.317,red,6)]:
        group=[box((.034,0,z),(1.552,1.142,.237),cream,.033),
               box((-.784,0,z),(.186,1.252,.339),col,.083)]
        for s in [-1,1]:
            group.append(box((0,0,z+s*.139),(1.685,1.233,.077),col,.033))
            group.append(box((-.781,s*.478,z),(.205,.049,.341),gold,.024))
            group.append(box((.808,0,z+s*.039),(.016,1.106,.015),'#eabd80',.006))
            group.append(box((.049,-.57,z+s*.039),(1.484,.013,.016),'#eabd80',.006))
        rotate(group,(0,0,z),(0,0,angle))
    cyl((0,0,.056),.555,.395,'#112845',.043,top=.632)
    torus((0,0,-.096),.54,.035,ink)
    box((0,0,.315),(1.514,1.514,.151),navy,.052,(0,0,-22))
    box((0,0,.257),(1.518,1.518,.036),ink,.017,(0,0,-22))
    xy=(.629,-.775)
    tube([(0,0,.433),(.356,-.206,.434),(.522,-.346,.43),(.576,-.518,.431),(.619,-.656,.406),(.628,-.722,.362),(*xy,.226),(*xy,.056)],.032,gold)
    cyl((0,0,.445),.102,.087,gold,.033)
    ball((*xy,.038),.087,gold)
    cyl((*xy,-.135),.121,.298,yellow,.034,top=.048)
    for j in range(8):
        a=tau*j/8
        rod((xy[0]+.102*cos(a),xy[1]+.102*sin(a),-.277),(xy[0]+.048*cos(a),xy[1]+.048*sin(a),-.031),.019,gold)
    torus((*xy,-.029),.059,.018,gold)

def c_toolbox():
    # Rolled steel cabinet with chrome catches and folding carry handle.
    case='#ed262d'
    box((0,0,-.377),(2.014,1.175,.731),case,.124)
    box((0,0,-.668),(2.048,1.187,.185),ink,.083)
    box((0,0,-.023),(2.059,1.204,.131),ink,.045)
    box((0,0,.198),(2.036,1.192,.418),case,.134)
    box((0,0,.059),(2.064,1.215,.068),'#ac1421',.029)
    for s in [-1,1]:
        box((s*.457,0,.436),(.293,.323,.102),silver,.034)
        box((s*.457,0,.599),(.158,.212,.388),ink,.044)
        cyl((s*.457,0,.497),.071,.244,steel,.022,(90,0,0))
        for f in [-1,1]:
            # Front latches and rear hinge pairs.
            x=s*.585
            if f<0:
                box((x,-.607,.012),(.294,.069,.489),ink,.035)
                box((x,-.654,.013),(.236,.069,.433),steel,.026)
                box((x,-.693,-.046),(.214,.079,.222),chrome,.031)
                cyl((x,-.708,.094),.048,.258,silver,.009,(0,90,0))
                box((x,-.73,-.182),(.155,.055,.043),black,.014)
            else:
                box((x,.599,-.002),(.315,.048,.386),steel,.02)
                cyl((x,.642,.01),.057,.364,chrome,.012,(0,90,0))
            box((s*1.011,.259*f,-.334),(.052,.107,.491),'#ce1e29',.025)
    box((0,0,.753),(1.072,.227,.183),ink,.079)
    box((0,0,.748),(.691,.25,.215),rubber,.083)
    box((0,-.594,-.293),(.576,.051,.22),ink,.023)
    box((0,-.623,-.292),(.476,.023,.126),gold,.011)
    for j in range(3):
        box((-.097+j*.102,-.641,-.293),(.036,.016,.095),ink,.007,(0,24,0))

def c_microscope():
    # Cast enamel frame, stage, coarse/fine focus wheels, angled optical train.
    for x in [-.488,.482]:
        for y in [-.253,.253]:
            cyl((x,y,-.919),.08,.087,rubber,.017)
    box((0,0,-.807),(1.379,.891,.184),navy,.088)
    box((0,0,-.732),(1.252,.785,.134),teal,.066)
    plate([(.233,-.685),(.555,-.684),(.676,-.205),(.649,.092),(.518,.349),(.298,.503),(.023,.552),(-.182,.52),(-.178,.345),(.151,.298),(.308,.197),(.389,.023),(.363,-.163)],0,.292,teal,.074)
    for s in [-1,1]:
        for r,y,m,h in [(.197,.165,navy,.088),(.149,.222,silver,.112),(.116,.284,rubber,.105),(.068,.345,gold,.025)]:
            cyl((.457,s*y,.037),r,h,m,.019,(90,0,0))
    box((-.147,0,-.321),(1.151,.677,.102),ink,.037)
    box((-.313,0,-.253),(.537,.276,.034),cyan,.011)
    box((-.395,0,-.235),(.156,.165,.014),mint,.006)
    cyl((-.335,0,-.608),.215,.104,navy,.028)
    cyl((-.335,0,-.543),.153,.055,chrome,.022)
    ball((-.335,0,-.519),(.127,.127,.053),white)
    for x in [-.53,-.117]:
        box((x,.027,-.215),(.056,.362,.034),silver,.014)
    cyl((-.316,0,.165),.231,.123,navy,.028)
    torus((-.316,0,.184),.214,.024,gold)
    for d in [-1,0,1]:
        a=(-.316+d*.128,0,.121)
        b=(-.316+d*.243,0,-.137 if d==0 else -.069)
        rod(a,b,.064,chrome)
        rod(b,(b[0]+d*.026,0,b[2]-.043),.051,navy)
    axis=(-.316,0,.181)
    train=[]
    for z,r,h,col in [(.231,.124,.163,silver),(.469,.172,.411,white),(.651,.174,.079,navy),(.755,.107,.155,chrome),(.877,.153,.19,ink),(.922,.156,.031,gold),(.979,.101,.026,blue)]:
        train.append(cyl((-.316,0,z),r,h,col,.019))
    rotate(train,axis,(0,-19,0))


for slot in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    i=int(slot)
    (build_a, build_b, build_c)[min(i//10,2)](i)
    save(i)
