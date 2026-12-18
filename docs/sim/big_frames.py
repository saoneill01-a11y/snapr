import numpy as np
rng=np.random.default_rng(1);c0=lambda T:331.3*np.sqrt(1+T/273.15)
def times(mic,h,c,v,w):          # mic (4,2) m, straight-on bullet, wind w (2,) m/s in the plane
    k=np.sqrt(1/c**2-1/v**2);rho=np.hypot(*(mic-h).T)
    for _ in range(6): rho=np.hypot(*(mic-h-w[None]*(k*rho)[:,None]).T)
    return k*rho
def solve(mic,t,c,v,use):
    k=np.sqrt(1/c**2-1/v**2);M=mic[use];tt=t[use]-t[use].min();best=None
    R=np.abs(mic).max()*1.3
    g=np.linspace(-R,R,41);X,Y=np.meshgrid(g,g);P=np.stack([X.ravel(),Y.ravel()],1)
    d=k*np.hypot(P[:,None,0]-M[None,:,0],P[:,None,1]-M[None,:,1])-tt;d-=d.mean(1,keepdims=True)
    for i in np.argsort((d**2).sum(1))[:3]:
        p=np.r_[P[i],0.];p[2]=(tt-k*np.hypot(*(M-p[:2]).T)).mean()
        for _ in range(25):
            D=p[:2]-M;r=np.maximum(np.hypot(*D.T),1e-6);J=np.c_[k*D/r[:,None],np.ones(len(M))];e=tt-(k*r+p[2])
            s=np.linalg.lstsq(J,e,rcond=None)[0];n=np.hypot(*s[:2])
            if n>.4:s*=.4/n
            p+=s
            if n<1e-7:break
        q=((tt-(k*np.hypot(*(M-p[:2]).T)+p[2]))**2).sum()
        if best is None or q<best[0]:best=(q,p)
    return best[1][:2]
def run(W,H,wind=0,win=8e-3,n=1500,where='all',v=2600*.3048,micerr=1.5e-3):
    w=W*.3048;h=H*.3048;m=np.array([[-w/2,h/2],[w/2,h/2],[-w/2,-h/2],[w/2,-h/2]]);err=[];late=0
    for _ in range(n):
        p=np.array([rng.uniform(-.46,.46)*w,rng.uniform(-.46,.46)*h]) if where=='all' else rng.normal(0,.05,2)
        c=c0(15+rng.normal(0,1.5));vv=v+rng.normal(0,4.6)
        a=rng.uniform(0,2*np.pi);ww=wind*.447*np.array([1,0.])*(1 if a<np.pi else -1)
        real=m+rng.normal(0,micerr,m.shape);t=times(real,p,c,vv,ww)
        rr=np.hypot(*(m-p).T);t=t+rng.normal(0,2e-6,4)+3e-6*(rr/.5)**.75      # quiet cracks trigger a bit later
        use=(t-t.min())<win
        if not use.all():late+=1
        if use.sum()<3:err.append(np.nan);continue
        err.append(np.hypot(*(solve(m,t,c0(15),v,use)-p))/.0254)
    e=np.array(err);ok=e[~np.isnan(e)]
    return f"half {np.percentile(ok,50):.2f}  95% {np.percentile(ok,95):.2f} in | a mic too late {late/n*100:.0f}% | no hit {np.isnan(e).mean()*100:.0f}%"
for W,H in((2,3),(4,4),(6,6),(8,8),(10,10)):
    print(W,H,"now      ",run(W,H));print(W,H,"longer   ",run(W,H,win=16e-3))
    for wd in(5,10):print(W,H,f"wind {wd:2d}  ",run(W,H,wd,16e-3))
    print(W,H,"center, 10 mph",run(W,H,10,16e-3,400,'c'))
