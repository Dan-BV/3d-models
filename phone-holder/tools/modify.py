import struct, sys, math
from render import load
D="/run/media/danil/Local Disk/3d/Mechanical_Phone_Holder_stls"; OUT=sys.argv[1]
def save(path,tris,name):
    with open(path,'wb') as f:
        f.write(name.encode().ljust(80,b' ')); f.write(struct.pack('<I',len(tris)))
        for a,b,c in tris:
            e1=[b[i]-a[i] for i in range(3)];e2=[c[i]-a[i] for i in range(3)]
            n=(e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]); l=math.sqrt(sum(x*x for x in n)) or 1
            f.write(struct.pack('<12fH',*(x/l for x in n),*a,*b,*c,0))
# 1) clamp: jaw 55 -> 40 mm, two 7.5 mm slabs out of the web either side of the logo
t=load(D+'/obj_16_Desk_Mount.stl')
assert not any(67.5-7.5<p[1]<67.5 or 102.5-7.5<p[1]<102.5 for tr in t for p in tr if False)
for lo,hi in ((60,67.5),(95,102.5)):
    assert not any(lo<p[1]<hi for tr in t for p in tr), (lo,hi)
sh=lambda p:(p[0],p[1]-7.5*(p[1]>=67.5)-7.5*(p[1]>=102.5),p[2])
save(OUT+'/clamp_40mm.stl',[tuple(sh(p) for p in tr) for tr in t],'clamp jaw 40mm')
# 2) clamp screw: shank 60 -> 24 mm (cut at z=36, flat cap)
t=load(D+'/obj_3_Mount_Bolt.stl'); C=36.0; cx,cy=483.164,162.064
assert not any(abs(p[2]-C)<1e-6 for tr in t for p in tr)
cache={}
def cut(a,b):
    k=(min(a,b),max(a,b))
    if k not in cache:
        s=(C-a[2])/(b[2]-a[2]); cache[k]=(a[0]+s*(b[0]-a[0]),a[1]+s*(b[1]-a[1]),C)
    return cache[k]
out=[]; segs=[]
for tr in t:
    below=[p[2]<C for p in tr]
    if all(below): out.append(tr); continue
    if not any(below): continue
    # rotate so pattern is consistent
    for r in range(3):
        a,b,c=tr[r],tr[(r+1)%3],tr[(r+2)%3]; ba,bb,bc=below[r],below[(r+1)%3],below[(r+2)%3]
        if sum(below)==1 and ba:
            p=cut(a,b); q=cut(a,c); out.append((a,p,q)); segs.append((p,q)); break
        if sum(below)==2 and ba and bb:
            p=cut(b,c); q=cut(a,c); out.append((a,b,p)); out.append((a,p,q)); segs.append((p,q)); break
cen=(cx,cy,C)
for p,q in segs:
    tri=(cen,p,q); z=(p[0]-cx)*(q[1]-cy)-(p[1]-cy)*(q[0]-cx)
    out.append(tri if z>0 else (cen,q,p))
save(OUT+'/clamp_screw_24mm.stl',out,'clamp screw thread 24mm')
# watertight check: every edge used twice
from collections import Counter
for name in ('clamp_40mm','clamp_screw_24mm'):
    tt=load(OUT+f'/{name}.stl'); E=Counter()
    for a,b,c in tt:
        for u,v in ((a,b),(b,c),(c,a)):
            ku=tuple(round(x,4) for x in u); kv=tuple(round(x,4) for x in v); E[(ku,kv)]+=1
    bad=sum(1 for (u,v),n in E.items() if E.get((v,u),0)!=n)
    zs=[p[2] for tr in tt for p in tr]; ys=[p[1] for tr in tt for p in tr]
    print(name,len(tt),'unmatched directed edges:',bad,'z',round(min(zs),2),round(max(zs),2),'y',round(min(ys),2),round(max(ys),2))
