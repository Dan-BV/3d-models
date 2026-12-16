import json, sys
OUT=sys.argv[1]
C=[]
def add(c,p): C.append({"command":c,"params":p})
def box(name,corner,l,w,h,op,body=None,targets=None):
    p={"corner":corner,"length":l,"width":w,"height":h,"operation":op,"name":name}
    if body: p["body_name"]=body
    if targets: p["targets"]=targets
    add("solid.box",p)
CW,CH,CD,gap,SD,SH=595,409,300,1.5,250,200
Y0=CD-SD
t1,t2,t3,t4=10,16,10,8
Ci,Rin=286,62
x1=0; x2=t1+Ci; x4=CW-gap-t4; x3=x4-Rin-t3
sh=18; ZF=SH-sh
pd,tr,br=18,20,12
RH=370
NS=5; sw=49.6; sp=50.1
add("new_design",{})
for k,v in dict(CW=CW,CH=CH,CD=CD,SD=SD,SH=SH,Ci=Ci,Rin=Rin,RH=RH).items():
    add("parameters.add",{"name":k,"expression":f"{v} mm"})
def frame(name,x0,t,H):
    box(name+"_Plate",[x0,Y0,0],t,SD,H,"new",body=name)
    box(name+"_Win",[x0-1,Y0+pd,br],t+2,SD-2*pd,H-tr-br,"cut",targets=[name])
    xm=x0+t/2
    add("solid.fillet",{"edges":[[xm,Y0+pd,br],[xm,Y0+SD-pd,br],[xm,Y0+pd,H-tr],[xm,Y0+SD-pd,H-tr]],"radius":15,"name":name+"_WinR"})
frame("F1",x1,t1,ZF); frame("F2",x2,t2,ZF); frame("F3",x3,t3,ZF); frame("F4",x4,t4,SH)
# slats
tabL=16
def slat(name,xa,xb,endA,endB,tabs):
    # xa..xb slat extent; endA/endB: end-block inner limits; tabs: list of (xlo,xhi)
    box(name+"_Blank",[xa,Y0,ZF],xb-xa,sw,sh,"new",body=name)
    box(name+"_Chan",[endA,Y0+2.0,ZF-1],endB-endA,sw-4.0,sh-1.6+1,"cut",targets=[name])
    for i,(lo,hi) in enumerate(tabs):
        box(f"{name}_Tab{i}",[lo,Y0+sw/2-tabL/2,ZF-8],hi-lo,tabL,8,"join",targets=[name])
    add("solid.pattern.rectangular",{"bodies":[name],"dir1":[0,1,0],"count1":NS,"spacing1":sp,"name":name+"_Row"})
slat("SB",1,x2+t2/2-0.5,x1+t1,x2,[(3,7),(x2+2.5,x2+6.5)])
slat("SS",x2+t2/2+0.5,x3+t3-1,x2+t2,x3,[(x2+9.5,x2+13.5),(x3+3,x3+7)])
# slots in frames for tabs (clearance 0.2 each side)
c=0.2
def slots(name,lo,hi,target):
    box(name,[lo-c,Y0+sw/2-tabL/2-c,ZF-8-c],hi-lo+2*c,tabL+2*c,8+c+1,"cut",targets=[target])
    add("solid.pattern.rectangular",{"features":[name],"dir1":[0,1,0],"count1":NS,"spacing1":sp,"name":name+"s"})
slots("F1_Slot",3,7,"F1")
slots("F2_SlotB",x2+2.5,x2+6.5,"F2")
slots("F2_SlotS",x2+9.5,x2+13.5,"F2")
slots("F3_Slot",x3+3,x3+7,"F3")
# rack: no upper frame; back stop = cap over SS (5) end and F4 top, block dropping into the gap, 2 pegs
pw=4; pl=8; ph=8
yb=CD-pd/2-pl/2
box("RS_Cap",[x3,CD-16,SH],x4+t4-x3,16,10,"new",body="Rack_Stop")
box("RS_Drop",[x3+t3-0.5,CD-10,ZF],x4-0.3-(x3+t3-0.5),10,sh+1,"join",targets=["Rack_Stop"])
pxL=x3+t3/2-pw/2; pxR=x4+t4/2-pw/2
box("RS_PegL",[pxL,yb,SH-ph],pw,pl,ph+0.5,"join",targets=["Rack_Stop"])
box("RS_PegR",[pxR,yb,SH-ph],pw,pl,ph+0.5,"join",targets=["Rack_Stop"])
box("PH_L",[pxL-c,yb-c,SH-ph-0.5],pw+2*c,pl+2*c,ph+1,"cut",targets=["SS (5)"])
box("PH_R",[pxR-c,yb-c,SH-ph-0.5],pw+2*c,pl+2*c,ph+1,"cut",targets=["F4"])
# context
box("Cab_Outer",[-16,0,-16],CW+32,CD+16,CH+32,"new",body="Cabinet")
box("Cab_Inner",[0,-1,0],CW,CD+1,CH,"cut",targets=["Cabinet"])
box("KO_Strut",[0,0,120],25,45,50,"new",body="Keepout_Strut")
box("KO_HingeL",[67,0,CH-25],50,60,25,"new",body="Keepout_HingeL")
box("KO_HingeR",[493,0,CH-25],50,60,25,"new",body="Keepout_HingeR")
box("KO_Hanger",[CW-30,CD-30,CH-35],30,30,35,"new",body="Keepout_Hanger")
add("solid.cylinder",{"diameter":280,"height":40,"base":[t1+Ci/2,CD-142,0],"operation":"new","body_name":"Plate_280","name":"Plate280"})
A=add
A("appearance.assign",{"bodies":["Cabinet"],"color":"#e8dcc4","opacity":0.2})
A("appearance.assign",{"bodies":["Keepout_Strut","Keepout_HingeL","Keepout_HingeR","Keepout_Hanger"],"color":"#e03030","opacity":0.5})
A("appearance.assign",{"bodies":["F1","F2","F3","F4"],"color":"#1d9e75"})
A("appearance.assign",{"bodies":["SB","SB (2)","SB (3)","SB (4)","SB (5)"],"color":"#f0997b"})
A("appearance.assign",{"bodies":["SS","SS (2)","SS (3)","SS (4)","SS (5)"],"color":"#f5c4b3"})
A("appearance.assign",{"bodies":["Rack_Stop"],"color":"#5b8fd6"})
A("appearance.assign",{"bodies":["Plate_280"],"color":"#ffffff","opacity":0.6})
A("measure",{})
json.dump(C,open(OUT,"w"),indent=0)
print(len(C), dict(x2=x2,x3=x3,x4=x4,small=x3-x2-t2,ZF=ZF,SBlen=x2+t2/2-0.5-1,SSlen=x3+t3-1-(x2+t2/2+0.5)))
