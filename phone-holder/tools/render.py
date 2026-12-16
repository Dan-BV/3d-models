import struct, zlib, math, sys
def load(p):
    d=open(p,'rb').read(); n=struct.unpack('<I',d[80:84])[0]
    return [ (struct.unpack_from('<3f',d,84+i*50+12),struct.unpack_from('<3f',d,84+i*50+24),struct.unpack_from('<3f',d,84+i*50+36)) for i in range(n)]
def png(path,W,H,px):
    raw=b''.join(b'\0'+bytes(px[y*W*3:(y+1)*W*3]) for y in range(H))
    def ch(t,d): c=struct.pack('>I',len(d))+t+d; return c+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b''))
def basis(view):
    # returns right, up, toward-viewer vectors
    if view=='top': return (1,0,0),(0,1,0),(0,0,1)
    if view=='bottom': return (1,0,0),(0,-1,0),(0,0,-1)
    if view=='front': return (1,0,0),(0,0,1),(0,-1,0)
    if view=='back': return (-1,0,0),(0,0,1),(0,1,0)
    if view=='right': return (0,1,0),(0,0,1),(1,0,0)
    if view=='left': return (0,-1,0),(0,0,1),(-1,0,0)
    if view=='iso':
        r=(1/math.sqrt(2),1/math.sqrt(2),0); f=(-1/math.sqrt(3),1/math.sqrt(3),1/math.sqrt(3))
        # toward viewer: (1,-1,1)/sqrt3
        t=(1/math.sqrt(3),-1/math.sqrt(3),1/math.sqrt(3)); r=(1/math.sqrt(2),1/math.sqrt(2),0)
        u=(t[1]*r[2]-t[2]*r[1],t[2]*r[0]-t[0]*r[2],t[0]*r[1]-t[1]*r[0])
        return r,u,t
dot=lambda a,b:a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def render(meshes, view, size=500, colors=None):
    R,U,T=basis(view)
    pts=[(dot(v,R),dot(v,U)) for m in meshes for tr in m for v in tr]
    x0=min(p[0] for p in pts);x1=max(p[0] for p in pts);y0=min(p[1] for p in pts);y1=max(p[1] for p in pts)
    s=(size-20)/max(x1-x0,y1-y0); W=int((x1-x0)*s)+20; H=int((y1-y0)*s)+20
    zb=[-1e18]*(W*H); px=[255]*(W*H*3)
    zs=[dot(v,T) for m in meshes for tr in m for v in tr]; zmin=min(zs); zr=(max(zs)-zmin) or 1
    L=(0.3,-0.5,0.8); ln=math.sqrt(dot(L,L)); L=tuple(c/ln for c in L)
    pal=[(70,160,90),(200,200,200),(220,120,60),(80,120,220),(200,80,160),(150,150,60),(60,180,190)]
    for mi,m in enumerate(meshes):
        col=(colors[mi] if colors else pal[mi%len(pal)])
        for a,b,c in m:
            e1=[b[i]-a[i] for i in range(3)];e2=[c[i]-a[i] for i in range(3)]
            n=(e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]); nl=math.sqrt(dot(n,n)) or 1
            n=tuple(x/nl for x in n)
            if dot(n,T)<0: n=tuple(-x for x in n)
            sh=0.35+0.65*abs(dot(n,(L[0]*R[0]+L[1]*U[0]+L[2]*T[0],L[0]*R[1]+L[1]*U[1]+L[2]*T[1],L[0]*R[2]+L[1]*U[2]+L[2]*T[2])))
            P=[((dot(v,R)-x0)*s+10,(y1-dot(v,U))*s+10,dot(v,T)) for v in (a,b,c)]
            mnx=max(int(min(p[0] for p in P)),0);mxx=min(int(max(p[0] for p in P))+1,W-1)
            mny=max(int(min(p[1] for p in P)),0);mxy=min(int(max(p[1] for p in P))+1,H-1)
            (ax,ay,az),(bx,by,bz),(cx,cy,cz)=P
            den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(den)<1e-12: continue
            for y in range(mny,mxy+1):
                for x in range(mnx,mxx+1):
                    w1=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/den; w2=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/den; w3=1-w1-w2
                    if w1<-1e-6 or w2<-1e-6 or w3<-1e-6: continue
                    z=w1*az+w2*bz+w3*cz; k=y*W+x
                    if z>zb[k]:
                        zb[k]=z; dz=0.45+0.55*(z-zmin)/zr; px[k*3:k*3+3]=[int(c*sh*dz) for c in col]
    import os
    if os.environ.get('GRID'):
        g=float(os.environ['GRID'])
        import math as M
        for gx in range(int(M.floor(x0/g)),int(M.ceil(x1/g))+1):
            X=int((gx*g-x0)*s+10)
            if 0<=X<W:
                for y in range(H):
                    k=y*W+X
                    if px[k*3:k*3+3]==[255,255,255]: px[k*3:k*3+3]=[255,170,170] if gx%5==0 else [225,225,255]
        for gy in range(int(M.floor(y0/g)),int(M.ceil(y1/g))+1):
            Y=int((y1-gy*g)*s+10)
            if 0<=Y<H:
                for x in range(W):
                    k=Y*W+x
                    if px[k*3:k*3+3]==[255,255,255]: px[k*3:k*3+3]=[255,170,170] if gy%5==0 else [225,225,255]
    return W,H,px,(x0,y1,s)
if __name__=='__main__':
    out=sys.argv[1]; view=sys.argv[2]; files=sys.argv[3:]
    W,H,px,info=render([load(f) for f in files],view)
    png(out,W,H,px); print(out,W,H,info)
