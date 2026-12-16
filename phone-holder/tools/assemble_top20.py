import math, json, sys
exec(open('assemble.py').read().split('# ---- head frame')[0])
S="/tmp/solidcraft-mcp-93421-351de51/phone_holder"
BA=float(sys.argv[3]) if len(sys.argv)>3 else 0
th=math.radians(float(sys.argv[1])); ph=math.radians(float(sys.argv[2]))
dB=(0,-math.sin(th),math.cos(th)); dA=(0,-math.sin(ph),math.cos(ph))
# world: headboard = vertical board, top edge at z=0, occupies y 0..32, bed at -y
P1=(27.74,19.97,48); J1=(27.72,P1[1]+132*dB[1],P1[2]+132*dB[2]); J2=(27.72,J1[1]+132*dA[1],J1[2]+132*dA[2])
E1=(44.51,82.1,0)
def arm(d,P):
    s,c=-d[1],d[2]; return place(((0,c,s),(0,-s,c),ex),E1,(20.02+0.02,P[1],P[2]))
def washer(ext,P):
    dy,dz=ext[1],ext[2]; return place(((0,dz,-dy),(0,-dy,-dz),neg(ex)),(109.14,125.28,5),(30.02+0.02,P[1],P[2]))
def bolt(src,P,xhead): return place((ey,neg(ez),neg(ex)),(src[0],src[1],0),(xhead,P[1],P[2]))
head=place((neg(ex),ez,ey),(0,173.44,39),(0,J2[1],J2[2])); head=mul(T(217.23+0.02-app(head,(0,173.44,39))[0],0,0),head)
W={
 'Clamp':(S+'/clamp_top20',place((neg(ex),ey,neg(ez)),(190,54,10),(0,0,0))),
 'Clamp_Screw':(S+'/clamp_screw_24mm',place((ex,ez,neg(ey)),(483.164,162.064,12),(0,56,-20))),
 'Mount_Connector':('obj_7_Mount_Connector',place((ex,ey,ez),(113.18,55.92,0),(0.02,19.97,20))),
 'Mount_Connector_Bolt':(S+'/mount_bolt_M14x2_24',mul(place((ex,neg(ey),neg(ez)),(478.164,126.004,12),(0.02,19.97,28)),place(((math.cos(math.radians(BA)),math.sin(math.radians(BA)),0),(-math.sin(math.radians(BA)),math.cos(math.radians(BA)),0),ez),(478.164,126.004,0),(478.164,126.004,0)))),
 'Arm_lower':('obj_20_Arm',arm(dB,P1)),
 'Arm_upper':('obj_20_Arm',arm(dA,J1)),
 'Arm_Bolt_1':('obj_10_Arm_Bolt',bolt((414.166,95.727),P1,45.12+0.02)),
 'Arm_Bolt_2':('obj_13_Arm_Bolt',bolt((473.163,99.607),J1,45.02+0.02)),
 'Arm_Bolt_3':('obj_15_Arm_Bolt',bolt((392.169,95.727),J2,45.02+0.02)),
 'Washer_1':('obj_12_Washer',washer(neg(dB),J1)),
 'Washer_2':('obj_12_Washer',washer(neg(dA),J2)),
 'Phone_Adapter':('obj_1_Connector',mul(head,T(125.51,124.99,15))),
}
json.dump({k:{'file':f,'m':M} for k,(f,M) in W.items()},open('placement.json','w'),indent=1)
print('P1',P1,'J1',J1,'J2',J2)
