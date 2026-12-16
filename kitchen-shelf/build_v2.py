import json
C=[]
def add(c,p): C.append({"command":c,"params":p})
V=dict(CW=595,CH=409,CD=300,gap=1.5,SD=250,SH=200,T=2,WT=3.2,band=24,leg=30,skH=18,ribH=14,rb=2.4,Ci=288,RW=78,RT=3.2,RH=370)
V["BW"]=V["Ci"]+2*V["WT"]; V["HW"]=V["BW"]/2; V["SW2"]=V["CW"]-V["gap"]-V["BW"]-V["RW"]
V["Y0"]=V["CD"]-V["SD"]; V["XS"]=V["BW"]; V["XR"]=V["BW"]+V["SW2"]
add("new_design",{})
for k in ["CW","CH","CD","gap","SD","SH","T","WT","band","leg","skH","ribH","rb","Ci","RW","RT","RH"]:
    add("parameters.add",{"name":k,"expression":f"{V[k]} mm"})
for k,e in [("BW","Ci + 2*WT"),("HW","BW / 2"),("SW2","CW - gap - BW - RW"),("Y0","CD - SD"),("XS","BW"),("XR","BW + SW2"),
            ("kd","4 mm"),("kn","5 mm"),("kw","7 mm"),("kc","0.15 mm"),("kh","18 mm")]:
    add("parameters.add",{"name":k,"expression":e})
def box(name,corner,l,w,h,op,body=None,targets=None):
    p={"corner":corner,"length":l,"width":w,"height":h,"operation":op,"name":name}
    if body: p["body_name"]=body
    if targets: p["targets"]=targets
    add("solid.box",p)
Y0=V["Y0"];SD=V["SD"];SH=V["SH"];T=V["T"];WT=V["WT"]
zwin=SH-T-V["band"]
def shelf(pref,body,x0,Wexpr,Wval,half=False):
    tg=[body]
    box(pref+"Top",[x0,"Y0","SH - T"],Wexpr,"SD","T","new",body=body)
    box(pref+"WallL",[x0,"Y0",0],"WT","SD","SH - T","join",targets=tg)
    xl=x0
    if not half:
        box(pref+"WallR",[f"{x0} + {Wexpr} - WT","Y0",0],"WT","SD","SH - T","join",targets=tg)
    box(pref+"Window",[f"{x0} - 1","Y0 + leg",-1],f"{Wexpr} + 2","SD - 2*leg","SH - T - band + 1","cut",targets=tg)
    xv=xl0=VX[x0]
    edges=[[xv+WT/2,Y0+V["leg"],zwin],[xv+WT/2,Y0+SD-V["leg"],zwin]]
    cf=[[xv+WT,Y0+SD/2,SH-T]]
    if not half:
        edges+= [[xv+Wval-WT/2,Y0+V["leg"],zwin],[xv+Wval-WT/2,Y0+SD-V["leg"],zwin]]
        cf.append([xv+Wval-WT,Y0+SD/2,SH-T])
    add("solid.fillet",{"edges":edges,"radius":20,"name":pref+"WindowR"})
    add("solid.fillet",{"edges":cf,"radius":6,"name":pref+"CornerR"})
    inner = f"{Wexpr} - 2*WT" if not half else f"{Wexpr} - WT - 6"
    box(pref+"SkirtF",[f"{x0} + WT","Y0","SH - skH"],inner,"rb","skH","join",targets=tg)
    box(pref+"SkirtB",[f"{x0} + WT","Y0 + SD - rb","SH - skH"],inner,"rb","skH","join",targets=tg)
    box(pref+"Rib",[f"{x0} + WT","Y0 + SD/4 - rb/2","SH - ribH"],inner,"rb","ribH","join",targets=tg)
    add("solid.pattern.rectangular",{"features":[pref+"Rib"],"dir1":[0,1,0],"count1":3,"spacing1":"SD/4","name":pref+"Ribs"})
    blocks=[pref+"BlkL"]
    box(pref+"BlkL",[f"{x0} + WT","Y0","SH - 22"],8,20,22,"join",targets=tg)
    if half:
        box(pref+"Spine",[f"{x0} + {Wexpr} - 6","Y0","SH - skH"],6,"SD","skH","join",targets=tg)
        box(pref+"BlkR",[f"{x0} + {Wexpr} - 14","Y0","SH - 22"],8,20,22,"join",targets=tg)
    else:
        box(pref+"BlkR",[f"{x0} + {Wexpr} - WT - 8","Y0","SH - 22"],8,20,22,"join",targets=tg)
    blocks.append(pref+"BlkR")
    if half:
        box(pref+"BlkM",[f"{x0} + {Wexpr} - 14","Y0 + SD/2 - 10","SH - 22"],8,20,22,"join",targets=tg)
    add("solid.pattern.rectangular",{"features":blocks,"dir1":[0,1,0],"count1":2,"spacing1":"SD - 20","name":pref+"Blocks"})
VX={"0":0}
# big half (left), tongue front half, groove back half on spine face X=HW
shelf("BL_","Big_L","0","HW",V["HW"],half=True)
add("sketch.create",{"plane":"XZ","offset":"Y0 + 22","name":"BL_TongueSk"})
add("sketch.line",{"points":[["HW","-(SH - 13)"],["HW","-(SH - 5)"],["HW + 4","-(SH - 9)"]],"closed":True})
add("sketch.finish",{})
add("solid.extrude",{"distance":"SD/2 - 34","direction":"positive","operation":"join","targets":["Big_L"],"name":"BL_Tongue"})
add("sketch.create",{"plane":"XZ","offset":"Y0 + SD/2 + 10","name":"BL_GrooveSk"})
add("sketch.line",{"points":[["HW + 1","-(SH - 14.35)"],["HW + 1","-(SH - 3.65)"],["HW - 4.35","-(SH - 9)"]],"closed":True})
add("sketch.finish",{})
add("solid.extrude",{"distance":"SD/2 - 30","direction":"positive","operation":"cut","targets":["Big_L"],"name":"BL_Groove"})
add("solid.pattern.circular",{"bodies":["Big_L"],"axis":{"origin":["HW","Y0 + SD/2",0],"dir":[0,0,1]},"count":2,"name":"Big_R_copy"})
add("body.rename",{"body":"Big_L (2)","name":"Big_R"})
# small shelf
VX["XS"]=V["XS"]
shelf("S_","Shelf_S","XS","SW2",V["SW2"])
# rack lower
XR=V["XR"];RW=V["RW"];RT=V["RT"]
box("RL_WallL",["XR","Y0",0],"RT","SD","SH","new",body="Rack_Low")
box("RL_WallR",["XR + RW - RT","Y0",0],"RT","SD","SH","join",targets=["Rack_Low"])
box("RL_BarF",["XR + RT","Y0",0],"RW - 2*RT",12,12,"join",targets=["Rack_Low"])
box("RL_BarB",["XR + RT","Y0 + SD - 12",0],"RW - 2*RT",12,12,"join",targets=["Rack_Low"])
box("RL_Window",["XR - 1","Y0 + leg",22],"RW + 2","SD - 2*leg","SH","cut",targets=["Rack_Low"])
add("solid.fillet",{"edges":[[XR+RT/2,Y0+V["leg"],22],[XR+RT/2,Y0+SD-V["leg"],22],[XR+RW-RT/2,Y0+V["leg"],22],[XR+RW-RT/2,Y0+SD-V["leg"],22]],"radius":15,"name":"RL_WindowR"})
box("RL_BlkL",["XR + RT","Y0","SH - 22"],8,20,22,"join",targets=["Rack_Low"])
box("RL_BlkR",["XR + RW - RT - 8","Y0","SH - 22"],8,20,22,"join",targets=["Rack_Low"])
box("RL_PegL",["XR + RT + 2","Y0 + 6","SH"],5,8,8,"join",targets=["Rack_Low"])
box("RL_PegR",["XR + RW - RT - 7","Y0 + 6","SH"],5,8,8,"join",targets=["Rack_Low"])
add("solid.pattern.rectangular",{"features":["RL_BlkL","RL_BlkR","RL_PegL","RL_PegR"],"dir1":[0,1,0],"count1":2,"spacing1":"SD - 20","name":"RL_Blocks"})
# rack upper
box("RU_WallL",["XR","Y0","SH"],"RT","SD","RH - SH","new",body="Rack_Up")
box("RU_WallR",["XR + RW - RT","Y0","SH"],"RT","SD","RH - SH","new",body="Rack_Up_R")
box("RU_BarF",["XR + RT","Y0","RH - 12"],"RW - 2*RT",12,12,"join",targets=["Rack_Up","Rack_Up_R"])
box("RU_BarB",["XR + RT","Y0 + SD - 12","RH - 12"],"RW - 2*RT",12,12,"join",targets=["Rack_Up"])
box("RU_Window",["XR - 1","Y0 + leg","SH - 1"],"RW + 2","SD - 2*leg","RH - 25 - SH + 1","cut",targets=["Rack_Up"])
add("solid.fillet",{"edges":[[XR+RT/2,Y0+V["leg"],V["RH"]-25],[XR+RT/2,Y0+SD-V["leg"],V["RH"]-25],[XR+RW-RT/2,Y0+V["leg"],V["RH"]-25],[XR+RW-RT/2,Y0+SD-V["leg"],V["RH"]-25]],"radius":20,"name":"RU_WindowR"})
box("RU_BlkL",["XR + RT","Y0","SH"],8,20,20,"join",targets=["Rack_Up"])
box("RU_BlkR",["XR + RW - RT - 8","Y0","SH"],8,20,20,"join",targets=["Rack_Up"])
add("solid.pattern.rectangular",{"features":["RU_BlkL","RU_BlkR"],"dir1":[0,1,0],"count1":2,"spacing1":"SD - 20","name":"RU_Blocks"})
box("RU_SockL",["XR + RT + 1.8","Y0 + 5.8","SH - 1"],5.4,8.4,9.5,"cut",targets=["Rack_Up"])
box("RU_SockR",["XR + RW - RT - 7.2","Y0 + 5.8","SH - 1"],5.4,8.4,9.5,"cut",targets=["Rack_Up"])
add("solid.pattern.rectangular",{"features":["RU_SockL","RU_SockR"],"dir1":[0,1,0],"count1":2,"spacing1":"SD - 20","name":"RU_Socks"})
# key sockets
def bowtie(xj,yc,c):
    d=f"(kd + {c})"; n=f"(kn + {c})"; w=f"(kw + {c})"
    return [[f"{xj} - {d}",f"{yc} - {w}"],[f"{xj}",f"{yc} - {n}"],[f"{xj} + {d}",f"{yc} - {w}"],
            [f"{xj} + {d}",f"{yc} + {w}"],[f"{xj}",f"{yc} + {n}"],[f"{xj} - {d}",f"{yc} + {w}"]]
ys=["(Y0 + 10)","(Y0 + SD - 10)"]
add("sketch.create",{"plane":"XY","offset":"SH","name":"KeySocketSk"})
for xj in ["0","HW","BW","XR"]:
    for yc in ys: add("sketch.line",{"points":bowtie(xj,yc,"kc"),"closed":True})
add("sketch.line",{"points":bowtie("HW","(Y0 + SD/2)","kc"),"closed":True})
add("sketch.finish",{})
add("solid.extrude",{"distance":"kh + 2","direction":"negative","operation":"cut","targets":["Big_L","Big_R","Shelf_S","Rack_Low"],"name":"KeySockets"})
add("sketch.create",{"plane":"XY","offset":"SH - kh - 2","name":"KeySk"})
for xj in ["HW","BW","XR"]:
    for yc in ys: add("sketch.line",{"points":bowtie(xj,yc,"0 mm"),"closed":True})
add("sketch.line",{"points":bowtie("HW","(Y0 + SD/2)","0 mm"),"closed":True})
add("sketch.finish",{})
add("solid.extrude",{"distance":"kh","direction":"positive","operation":"new","name":"Keys"})
exec('\nadd("body.rename",{"bodies":["Body1","Body2","Body3","Body4","Body5","Body6","Body7"],"name":"Key"})\nbox("Cab_Outer",[-16,0,-16],"CW + 32","CD + 16","CH + 32","new",body="Cabinet")\nbox("Cab_Inner",[0,-1,0],"CW","CD + 1","CH","cut",targets=["Cabinet"])\nbox("KO_Strut",[0,0,120],25,45,50,"new",body="Keepout_Strut")\nbox("KO_HingeL",[67,0,"CH - 25"],50,60,25,"new",body="Keepout_HingeL")\nbox("KO_HingeR",[493,0,"CH - 25"],50,60,25,"new",body="Keepout_HingeR")\nbox("KO_Hanger",["CW - 30","CD - 30","CH - 35"],30,30,35,"new",body="Keepout_Hanger")\nadd("solid.cylinder",{"diameter":280,"height":40,"base":["BW/2","CD - 142",0],"operation":"new","body_name":"Plate_280","name":"Plate280"})\nadd("appearance.assign",{"bodies":["Cabinet"],"color":"#e8dcc4","opacity":0.2})\nadd("appearance.assign",{"bodies":["Keepout_Strut","Keepout_HingeL","Keepout_HingeR","Keepout_Hanger"],"color":"#e03030","opacity":0.5})\nadd("appearance.assign",{"bodies":["Big_L"],"color":"#f4f4f2"})\nadd("appearance.assign",{"bodies":["Big_R"],"color":"#dcdcd6"})\nadd("appearance.assign",{"bodies":["Shelf_S"],"color":"#f4f4f2"})\nadd("appearance.assign",{"bodies":["Rack_Low"],"color":"#5b8fd6"})\nadd("appearance.assign",{"bodies":["Rack_Up"],"color":"#8fb4e8"})\nadd("appearance.assign",{"bodies":["Key","Key (2)","Key (3)","Key (4)","Key (5)","Key (6)","Key (7)"],"color":"#f0a020"})\nadd("appearance.assign",{"bodies":["Plate_280"],"color":"#ffffff","opacity":0.6})\nadd("measure",{})\n')
json.dump(C,open("/tmp/solidcraft-mcp-73275-626ea69/v4.json","w"),indent=0)
print(len(C), V)
