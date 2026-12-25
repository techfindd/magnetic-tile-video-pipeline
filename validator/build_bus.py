#!/usr/bin/env python3
"""Magnetic-tile double-decker bus, decomposed from Logan's reference
video (41 pieces: 24 square, 7 window, 6 rectangle, 2 car base,
2 right-isosceles) and rebuilt under CONSTRAINTS.md.

Video geometry (frame inspection): body 4 tiles long x 1 tile wide,
two storeys on two 2x1 wheeled car bases. Lower walls, mid floor,
upper walls, sloped windshield over the front segment (right-
isosceles side triangles), roof over rear 3 segments, yellow double
doors + folding stairs on the side.

Two outputs:
- bus.json: supported variant that passes validator 9/9.
  Changes vs video: (a) windshield is the square slope panel only;
  the video's extra rectangle under it cannot fit: slope length is
  sqrt(2)=1.414, square(1)+rectangle(0.5)=1.5, overhang 0.086.
  That rectangle is reused as a cab dashboard half-partition.
  (b) stairs are a supported step platform (tread + riser to
  ground + ground step) instead of a folding hinge chain.
- bus-video-exact.json: video-faithful windshield rectangle and
  folding stairs; expected to FAIL validation (see report).
"""
import json, math
from collections import Counter

def quat(x_axis, y_axis, z_axis):
    m = [[x_axis[0], y_axis[0], z_axis[0]],
         [x_axis[1], y_axis[1], z_axis[1]],
         [x_axis[2], y_axis[2], z_axis[2]]]
    tr = m[0][0]+m[1][1]+m[2][2]
    if tr > 0:
        s = math.sqrt(tr+1)*2
        w,x,y,z = s/4,(m[2][1]-m[1][2])/s,(m[0][2]-m[2][0])/s,(m[1][0]-m[0][1])/s
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1+m[0][0]-m[1][1]-m[2][2])*2
        w,x,y,z = (m[2][1]-m[1][2])/s,s/4,(m[0][1]+m[0][0])/s,(m[0][2]+m[2][0])/s
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1+m[1][1]-m[0][0]-m[2][2])*2
        w,x,y,z = (m[0][2]-m[2][0])/s,(m[0][1]+m[0][0])/s,s/4,(m[1][2]+m[2][1])/s
    else:
        s = math.sqrt(1+m[2][2]-m[0][0]-m[1][1])*2
        w,x,y,z = (m[1][0]-m[0][1])/s,(m[0][2]+m[2][0])/s,(m[1][2]+m[2][1])/s,s/4
    return [round(v,6) for v in (x,y,z,w)]

# orientations: local x, local y axes in world coords
Q_FLAT  = quat([1,0,0],[0,1,0],[0,0,1])          # horizontal
Q_SIDE  = quat([1,0,0],[0,0,1],[0,-1,0])         # side wall (y=const)
Q_END   = quat([0,1,0],[0,0,1],[1,0,0])          # end wall / partition
Q_DOOR  = quat([0,0,1],[0,-1,0],[1,0,0])         # rect door, open, vert hinge
Q_RISER = quat([1,0,0],[0,0,1],[0,-1,0])         # rect riser (x wide, .5 tall)
Q_DASH  = quat([0,1,0],[0,0,1],[1,0,0])          # rect across width, .5 tall
S = math.sqrt(2)/2
Q_SHIELD = quat([0,1,0],[-S,0,S],[S,0,S])        # square slope panel 45deg
Q_TRI   = quat([1,0,0],[0,0,1],[0,-1,0])         # right-isosceles side

PINK="#ec4899"; BLUE="#3b82f6"; TEAL="#14b8a6"; PURPLE="#a855f7"
YELLOW="#facc15"; WIN="#7dd3fc"; DARK="#374151"; RED="#ef4444"; GREEN="#22c55e"

def build(video_exact=False):
    pieces=[]
    def add(type_,color,pos,step,q=Q_FLAT,name=""):
        pieces.append({"id":f"p{len(pieces)+1:02d}","type":type_,
            "color":color,"position":[round(v,6) for v in pos],
            "quaternion":q,"step":step,"name":name})
    seg=[1.5,0.5,-0.5,-1.5]  # segment centres, front(+x) to rear
    # 1: car bases (deck z=0.5, wheels to ground)
    for xc in (1,-1):
        add("car_base",PINK,[xc,0,0.5],1,name="car base 2x1")
    # 2: lower walls z 0.5-1.5 (window positions per reference images)
    # door side y=-0.5 front->rear: pink, door opening, teal window, pink
    add("square",PINK,[1.5,-0.5,1.0],2,Q_SIDE,"lower door-side front")
    add("window",TEAL,[-0.5,-0.5,1.0],2,Q_SIDE,"lower door-side teal window")
    add("square",PINK,[-1.5,-0.5,1.0],2,Q_SIDE,"lower door-side rear")
    # other side y=+0.5 front->rear: pink, yellow window, pink, teal window
    add("square",PINK,[1.5,0.5,1.0],2,Q_SIDE,"lower side front")
    add("window",YELLOW,[0.5,0.5,1.0],2,Q_SIDE,"lower side yellow window")
    add("square",PINK,[-0.5,0.5,1.0],2,Q_SIDE,"lower side pink")
    add("window",TEAL,[-1.5,0.5,1.0],2,Q_SIDE,"lower side rear teal window")
    # ends: solid pink front and rear (no front window in reference)
    add("square",PINK,[2,0,1.0],2,Q_END,"lower front")
    add("square",PINK,[-2,0,1.0],2,Q_END,"lower rear")
    # 3: mid floor z=1.5
    for xc in seg:
        add("square",PINK,[xc,0,1.5],3,name="mid floor")
    # 4: upper walls z 1.5-2.5, rear 3 segments + rear end (reference)
    # door side front->rear: teal solid, green window, purple solid
    add("square",TEAL,[0.5,-0.5,2.0],4,Q_SIDE,"upper door-side teal")
    add("window",GREEN,[-0.5,-0.5,2.0],4,Q_SIDE,"upper door-side green window")
    add("square",PURPLE,[-1.5,-0.5,2.0],4,Q_SIDE,"upper door-side purple")
    # other side front->rear: yellow window, teal solid, purple window
    add("window",YELLOW,[0.5,0.5,2.0],4,Q_SIDE,"upper side yellow window")
    add("square",TEAL,[-0.5,0.5,2.0],4,Q_SIDE,"upper side teal")
    add("window",PURPLE,[-1.5,0.5,2.0],4,Q_SIDE,"upper side rear purple window")
    add("window",RED,[-2,0,2.0],4,Q_END,"upper rear red window")
    # 5: windshield triangles + square slope panel + cab partition + roof
    for y in (-0.5,0.5):
        add("right_isosceles",BLUE,[1,y,1.5],5,Q_TRI,"windshield side triangle")
    add("square",BLUE,[1+S/2,0,2.5-S/2],5,Q_SHIELD,"windshield square slope")
    add("square",TEAL,[1,0,2.0],5,Q_END,"cab partition (upper)")
    for xc in (0.5,-0.5,-1.5):
        add("square",BLUE,[xc,0,2.5],5,name="roof")
    # 6: interior squares (partitions, seat backs, floor mats)
    add("square",PURPLE,[0,0,1.0],6,Q_END,"lower partition")
    add("square",PURPLE,[0,0,2.0],6,Q_END,"upper partition")
    add("square",RED,[-1,0,1.0],6,Q_END,"lower seat back")
    add("square",RED,[-1,0,2.0],6,Q_END,"upper seat back")
    # NOTE v3: no square floor tiles on the chassis; the bottom is
    # exactly the two wheeled car bases joined end to end.
    add("square",TEAL,[1,0,1.0],6,Q_END,"cab partition (lower)")
    # 7: doors (open, vertical hinges at x=0 and x=1)
    for xc in (0,1):
        add("rectangle",YELLOW,[xc,-0.75,1.0],7,Q_DOOR,"door (open)")
    if video_exact:
        # windshield rectangle under square: slope total 1.5 > sqrt(2)
        cx,cz = 1+S/2+S*0.75, 2.5-S/2-S*0.75
        add("rectangle",BLUE,[cx,0,cz],7,
            quat([0,1,0],[-S,0,S],[S,0,S]),"windshield rectangle (video)")
        # folding stairs: 3 horizontal treads hinge-chained downward
        for i,(yc,zc) in enumerate([(-0.75,0.5),(-1.25,0.34),(-1.75,0.18)]):
            add("rectangle",YELLOW,[0.5,yc,zc],7,Q_FLAT,
                f"folding stair tread {i+1} (video)")
    else:
        # supported stairs: square landing platform + riser + ground step
        add("square",YELLOW,[0.5,-1.0,0.5],7,Q_FLAT,"stair landing platform (supported)")
        add("rectangle",YELLOW,[0.5,-1.5,0.25],7,Q_RISER,"stair riser to ground")
        add("rectangle",YELLOW,[0.5,-1.75,0.0],7,Q_FLAT,"ground step")
        # remaining rectangles: interior bench bases on the car-base deck
        # (windshield rectangle cannot fit the slope; see docstring)
        add("rectangle",TEAL,[0.5,0.25,0.5],7,Q_FLAT,"interior bench base")
        add("rectangle",TEAL,[-0.5,0.25,0.5],7,Q_FLAT,"interior bench base")
    return pieces

for exact,fn in [(False,"bus.json"),(True,"bus-video-exact.json")]:
    pieces=build(exact)
    data={"name":"bus" if not exact else "bus-video-exact",
          "unit":"tile edge = 1",
          "axes":"x length (front=+x), y width, z up; deck z=0.5",
          "pieces":pieces,
          "assumptions":{
            "window":"square outline, edge geometry = square",
            "rectangle":"1 x 0.5 half-square",
            "car_base":"2 x 1 wheeled rectangular chassis, deck at z=0.5, wheels below to ground; two joined end to end = 4-long chassis, no square floor tiles on it",
            "body":"4 long x 1 wide, lower z0.5-1.5, upper z1.5-2.5"}}
    json.dump(data,open(fn,"w"),indent=2)
    print(fn,len(pieces),Counter(p["type"] for p in pieces),
          sorted(Counter(p["step"] for p in pieces).items()))
