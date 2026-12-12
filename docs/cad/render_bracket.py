# Picture of the target box on its bracket (docs/img/cad_box_bracket.png). argv[1] = output png, argv[2] = folder with box.stl
# (the target box, asm export) and pipe.stl (1 in PVC). Box turned so the jacks point down, ears on the bracket holes,
# the 915 MHz antenna on the right-wall socket folded down. Run with the blipr venv python.
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
C="/Users/sean/Claude/Developer/snapr/docs/cad/"
out, A = sys.argv[1], sys.argv[2]
src = open(C+"render_cap.py").read().split("O, CV, W =")[0]
g = {}; sys.argv = [sys.argv[0], out, A]; exec(src.replace('body = load(A + "/asm_body.stl")', '#').replace('pb = load(CAD', '#').replace('cy = lips', '#').replace('tlip, slip', '#'), g)
load, render = g["load"], g["render"]
T=lambda m: np.stack([-(m[...,0]-58.5), m[...,1]-46.5, -m[...,2]],-1)[:, ::-1]  # turn about the upright: jacks down, back on the bracket
def cyl(p0, axis, L, r, n=40):
    a=np.array(axis,float); a/=np.linalg.norm(a); t0=np.cross(a,[0,0,1] if abs(a[2])<.9 else [1,0,0]); t0/=np.linalg.norm(t0); t1=np.cross(a,t0)
    p0=np.array(p0,float); p1=p0+a*L; tri=[]
    ang=np.linspace(0,2*np.pi,n,endpoint=False)
    R=lambda q,th:q+r*(np.cos(th)*t0+np.sin(th)*t1)
    for i in range(n):
        u,v=ang[i],ang[(i+1)%n]
        tri+=[[R(p0,u),R(p1,v),R(p1,u)],[R(p0,u),R(p0,v),R(p1,v)],[p0,R(p0,v),R(p0,u)],[p1,R(p1,u),R(p1,v)]]
    return np.array(tri)
# the 915 MHz antenna on the right wall's socket (box coords: x right, y up, z out of the back), folded straight down
ant=np.concatenate([cyl((117,68,16),(1,0,0),6,4.5), cyl((123,68,16),(1,0,0),30,5), cyl((150,73,16),(0,-1,0),175,5.5)])
SH=np.array([-61.0,0,0])   # ears (box x 28) onto the bracket holes
bx, pp, an = T(load(A+"/box.stl"))+SH, T(load(A+"/pipe.stl")), T(ant)+SH
br = load(C+"box/print_box_bracket.stl")
O=(224,123,57); K=(70,70,74); G=(236,236,228); W=(250,250,250)
def band(yc, w=4.6, r=18.0, n=64):
    t=np.linspace(0,2*np.pi,n,endpoint=False); tri=[]
    P=lambda a,y:(r*np.cos(a), y, 26.7+r*np.sin(a))
    for i in range(n):
        a,b=t[i],t[(i+1)%n]
        tri+=[[P(a,yc-w/2),P(b,yc-w/2),P(b,yc+w/2)],[P(a,yc-w/2),P(b,yc+w/2),P(a,yc+w/2)]]
    return np.array(tri)
# the tie runs round the pipe and through the slot under the groove: draw the round part above z=9
ties=np.concatenate([band(y) for y in (-41.5,0,41.5)])
up=(0,1,0)
mv=lambda m,dz: m+np.array([0,0,dz])
views=[("1. From the bench side: box behind the upright, jacks and antenna pointing down",
        [(bx,K),(an,K),(br,O),(pp,G),(ties,W)], (0.55,0.25,0.8), 2.0, (-45,-25,0)),
       ("2. Apart: 2 x M4 bolts through the box ears and bracket, 3 zip ties round the pipe",
        [(mv(bx,-55),K),(mv(an,-55),K),(br,O),(mv(pp,45),G),(mv(ties,45),W)], (0.95,0.25,0.45), 1.6, (-45,-25,0)),
       ("3. The bracket on its own, saddle side (prints this way up, no supports)",
        [(br,O)], (0.45,-0.4,0.8), 3.6, (-10,0,8)),
       ("4. Looking down the pipe: the saddle sits on it, the tie goes through the slot",
        [(br,O),(pp,G),(ties,W),(bx,K),(an,K)], (0.03,1,0.02), 2.6, (-50,0,0))]
imgs=[]
for title,parts,eye,sc,cen in views:
    u=(0,0,1) if abs(eye[1])>0.9 else up
    imgs.append((title,render(parts, eye, u, scale=sc, center=cen)))
f=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf",22); fb=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf",30)
w,h=imgs[0][1].size; S=Image.new("RGB",(2*w,2*h+150),"white"); d=ImageDraw.Draw(S)
d.text((20,15),"SNAPR target box bracket: zip-ties to the 1\" PVC upright",font=fb,fill="black")
for i,(t,im) in enumerate(imgs):
    x,y=(i%2)*w,70+(i//2)*(h+40); d.text((x+20,y),t,font=f,fill="black"); S.paste(im,(x,y+35))
S.save(out)
