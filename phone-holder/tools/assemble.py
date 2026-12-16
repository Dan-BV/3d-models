import math, json, sys
D="/run/media/danil/Local Disk/3d/Mechanical_Phone_Holder_stls"
def mat(R,t): return [list(R[0])+[t[0]],list(R[1])+[t[1]],list(R[2])+[t[2]]]
def cols(a,b,c,t=(0,0,0)):  # images of local x,y,z axes
    return mat([[a[0],b[0],c[0]],[a[1],b[1],c[1]],[a[2],b[2],c[2]]],t)
def mul(A,B):
    R=[[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    t=[sum(A[i][k]*B[k][3] for k in range(3))+A[i][3] for i in range(3)]
    return mat(R,t)
def T(x,y,z): return mat([[1,0,0],[0,1,0],[0,0,1]],(x,y,z))
def app(M,p): return tuple(sum(M[i][k]*p[k] for k in range(3))+M[i][3] for i in range(3))
def place(axes,src,dst):  # rotation by axes; map point src -> dst
    M=cols(*axes); q=app(M,src); return mul(T(dst[0]-q[0],dst[1]-q[1],dst[2]-q[2]),M)
ex,ey,ez=(1,0,0),(0,1,0),(0,0,1); neg=lambda v:tuple(-a for a in v)
# ---- head frame H (= plain Front file coords) ----
RY=(neg(ex),ey,neg(ez)); RZ=(neg(ex),neg(ey),ez)
OPEN=float(sys.argv[3]) if len(sys.argv)>3 else 0; GA=float(sys.argv[4]) if len(sys.argv)>4 else 0
handA=place(RY,(0,0,0),(579.86-OPEN,25.55,5.6))
handB=mul(place(RZ,(189.76,189.45,0),(189.76,189.45,0)),handA)
H={
 'Front_With_Logo':('obj_2_Front_With_Logo',T(61.76,360.65,0)),
 'Hand_1':('obj_6_Hand',handA),
 'Hand_2':('obj_8_Hand',mul(handB,mul(T(0,145.48-107.48,0),[[1,0,0,0],[0,1,0,0],[0,0,1,0]]))),
 'Gear':('obj_17_Gear',mul(place(((math.cos(math.radians(GA)),math.sin(math.radians(GA)),0),(-math.sin(math.radians(GA)),math.cos(math.radians(GA)),0),ez),(491.18,105.66,0),(189.76,189.45,3)),[[1,0,0,0],[0,1,0,0],[0,0,1,0]])),
 'Leg':('obj_4_Leg',place(RY,(0,0,0),(633.42,23.55+OPEN+(float(sys.argv[5]) if len(sys.argv)>5 else 0),8.8))),
 'Retainer_left':('obj_18_Retainer_left',place(RY,(146.99,112.81,0),(164.26,189.45,9.9))),
 'Retainer_right':('obj_19_Retainer_right',place(RY,(156.57,114.52,0),(215.26,189.45,9.9))),
 'Back':('obj_5_Back',place(RY,(0,0,0),(321.40,-0.36,15))),
 'Connector':('obj_1_Connector',T(125.51,124.99,15)),
}
# ---- arm chain (world: desk top z=0, desk edge at y=10, desk at +y, user at -y) ----
th=math.radians(float(sys.argv[1]) if len(sys.argv)>1 else 20); ph=math.radians(float(sys.argv[2]) if len(sys.argv)>2 else 100)
dB=(0,-math.sin(th),math.cos(th)); dA=(0,-math.sin(ph),math.cos(ph))
P1=(27.72,25,38); J1=(27.72,P1[1]+132*dB[1],P1[2]+132*dB[2]); J2=(27.72,J1[1]+132*dA[1],J1[2]+132*dA[2])
E1=(44.51,82.1,0)
def arm(d,P):
    s,c=-d[1],d[2]; return place(((0,c,s),(0,-s,c),ex),E1,(20.02,P[1],P[2]))
def washer(ext,P):
    dy,dz=ext[1],ext[2]; return place(((0,dz,-dy),(0,-dy,-dz),neg(ex)),(109.14,125.28,5),(30.02,P[1],P[2]))
def bolt(src,P,xhead):
    return place((ey,neg(ez),neg(ex)),(src[0],src[1],0),(xhead,P[1],P[2]))
head=place((neg(ex),ez,ey),(0,173.44,39),(0,J2[1],J2[2])); head=mul(T(217.23-app(head,(0,173.44,39))[0]+0,0,0),head)
W={
 'Desk_Mount':('obj_16_Desk_Mount',cols(ex,neg(ez),ey,(-190,0,54))),
 'Mount_Connector':('obj_7_Mount_Connector',T(-113.18,25-55.92,10)),
 'Mount_Connector_Bolt':('obj_9_Mount_Connector_Bolt',place((ex,neg(ey),neg(ez)),(478.164,126.004,0),(0,25,30))),
 'Mount_Bolt':('obj_3_Mount_Bolt',T(-483.164,30-162.064,-97)),
 'Arm_lower':('obj_20_Arm',arm(dB,P1)),
 'Arm_upper':('obj_21_Arm',None),
 'Arm_Bolt_1':('obj_10_Arm_Bolt',bolt((414.166,95.727),P1,45.12)),
 'Arm_Bolt_2':('obj_13_Arm_Bolt',bolt((473.163,99.607),J1,45.02)),
 'Arm_Bolt_3':('obj_15_Arm_Bolt',bolt((392.169,95.727),J2,45.02)),
 'Washer_1':('obj_12_Washer',washer(neg(dB),J1)),
 'Washer_2':('obj_12_Washer',washer(neg(dA),J2)),
}
# Arm_upper: obj_21 is a slightly rotated copy; use obj_20 geometry placed for arm A instead
W['Arm_upper']=('obj_20_Arm',arm(dA,J1))
for k,(f,M) in H.items(): W[k]=(f,mul(head,M))
json.dump({k:{'file':f,'m':M} for k,(f,M) in W.items()},open('placement.json','w'),indent=1)
print('J1',J1,'J2',J2)
