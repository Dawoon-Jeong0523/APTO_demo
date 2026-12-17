"""Trade accounting. Internally X and M are product by economy, F is product by supplier by destination."""
import numpy as np
import warnings

def ratio(a,b,empty=0.):
    a,b=np.broadcast_arrays(a,b)
    return np.divide(a,b,out=np.full(a.shape,empty,dtype=float),where=b>0)

def cagr(y,w=5):
    old,now=y[-w-1],y[-1]
    return np.where((old>0)&(now>0),np.clip((ratio(now,old)**(1/w)-1)/2,-.10,.10),0.)

def target(previous,baseline,base_previous,h,start,pp,usd=None):
    if h<start:return baseline
    if usd is not None:result=baseline+usd
    else:
        if not pp:return baseline
        if previous<=0 or base_previous<=0:raise ValueError("Zero prior level. Use a dollar deviation.")
        result=previous*(baseline/base_previous+pp/100.)
    if not np.isfinite(result) or result<0:raise ValueError("A scenario margin must be finite and nonnegative.")
    return result

def _project(a, v, pinned, sign, target):
    """Minimize 1/2 sum((z-a)^2/v) subject to sign @ z = target, z >= 0 and pins.

    With nonnegative centers only the decreasing side can hit zero. Removing a
    negative candidate increases the magnitude of the shift, so it stays at zero.
    The shift is also the derivative of minimized cost with respect to target.
    """
    z = np.where(pinned, a, 0.)
    free = np.flatnonzero(~pinned)
    target = float(target - sign @ z)
    if not free.size:
        if abs(target) > .001:
            raise ValueError("Incompatible pinned margins")
        return z, 0.
    if target <= 0 and np.all(sign[free] == 1):
        if target < -.001:
            raise ValueError("Pinned amounts exceed the available total")
        return z, float(np.min(-a[free] / v[free]))
    if target >= 0 and np.all(sign[free] == -1):
        if target > .001:
            raise ValueError("Pinned amounts exceed the available total")
        return z, float(np.max(a[free] / v[free]))
    while free.size:
        direction = sign[free]
        shift = (target - direction @ a[free]) / v[free].sum()
        candidate = a[free] + shift * direction * v[free]
        keep = candidate >= 0
        if keep.all():
            z[free] = candidate
            return z, shift
        free = free[keep]
    raise ArithmeticError("No free margins left for the required total")


def balance(x,m,vx,vm,pin=None,fixed=None):
    """Inverse-variance weighted projection with no domestic trade.

    After balancing totals, at most one country can violate X_i + M_i <= W.
    If it does, the optimum is on its capacity boundary. Every other country's
    inequality then follows from nonnegativity and equal world totals.
    """
    n = len(x)
    a = np.r_[x,m].astype(float)
    v = np.maximum(np.r_[vx,vm].astype(float),1.)
    if n < 3 or a.shape != (2*n,) or v.shape != a.shape or not np.isfinite(a).all() or np.min(a)<0:
        raise ValueError("Invalid margin universe")
    if not np.isfinite(v).all() or (fixed is not None and (fixed < 0 or not np.isfinite(fixed))):
        raise ValueError("Invalid variances or world total")
    locked = np.zeros(2*n,bool)
    if pin is not None:
        c,xx,mm = pin
        if not 0 <= c < n or min(xx,mm)<0 or not np.isfinite(xx+mm):
            raise ValueError("Invalid focal pair")
        if fixed is not None and xx+mm>fixed+1e-6:
            raise ValueError(f"Fixed world infeasible. X plus M may not exceed USD {fixed:,.2f}.")
        a[[c,n+c]] = xx,mm
        locked[[c,n+c]] = True
    pos = np.ones(n)
    if fixed is None:
        z,_ = _project(a,v,locked,np.r_[pos,-pos],0.)
    else:
        z = np.empty_like(a)
        for sl in (slice(0,n),slice(n,2*n)):
            z[sl],_ = _project(a[sl],v[sl],locked[sl],pos,fixed)
    world = z[:n].sum() if fixed is None else fixed
    i = int(np.argmax(z[:n]+z[n:]))
    if z[i]+z[n+i] > world + .0005:
        other = np.flatnonzero(np.arange(n) != i)
        if fixed is None:
            # On the boundary this country ships to all other buyers and
            # receives all other suppliers' exports. The two equalities are disjoint.
            signs = np.r_[1.,-pos[1:]]
            for idx in (np.r_[i,n+other],np.r_[n+i,other]):
                z[idx],_ = _project(a[idx],v[idx],locked[idx],signs,0.)
        else:
            # Let u = X_i = sum(M_others). Then M_i = sum(X_others) = W-u.
            # The derivative in u is increasing. Bisection preserves all pins.
            if locked[i]:
                raise ValueError("Fixed focal pair exceeds the world total")
            xs,ms = other,n+other
            lo = a[ms][locked[ms]].sum()
            hi = fixed - a[xs][locked[xs]].sum()
            for _ in range(80):
                u = lo+(hi-lo)/2
                w = fixed-u
                z[xs],dx = _project(a[xs],v[xs],locked[xs],pos[1:],w)
                z[ms],dm = _project(a[ms],v[ms],locked[ms],pos[1:],u)
                z[i],z[n+i] = u,w
                derivative = (u-a[i])/v[i] - (w-a[n+i])/v[n+i] + dm-dx
                if derivative == 0 or u == lo or u == hi:
                    break
                if derivative < 0:
                    lo = u
                else:
                    hi = u
    X,M = z[:n],z[n:]
    W = X.sum()
    if (not np.isfinite(z).all() or np.min(z)<0 or abs(W-M.sum())>.003
            or (fixed is not None and abs(W-fixed)>.003) or np.max(X+M)>W+.003):
        raise ArithmeticError("Margin projection failed the world or capacity check")
    if not np.array_equal(a[locked],z[locked]):
        raise ArithmeticError("Focal target changed")
    return X,M


def allocate(x,m,prior):
    """Entropy projection. Prior has full feasible support via a small independence component."""
    world=x.sum()
    if abs(world-m.sum())>.01:raise ValueError("World imbalance")
    if world==0:return np.zeros_like(prior,dtype=float)
    i=np.argmax(x+m)
    if x[i]+m[i]>=world-.005:
        f=np.zeros_like(prior,dtype=float)
        f[i]=m;f[:,i]=x;f[i,i]=0
    else:
        f=np.maximum(prior.astype(float),0)+.035*np.outer(x/world,m)
        np.fill_diagonal(f,0)
        for step in range(2500):
            f*=ratio(x,f.sum(1))[:,None]
            f*=ratio(m,f.sum(0))[None,:]
            if step%4==0 and np.max(abs(f.sum(1)-x))<=.008:break
        else:
            # Close to a binding singleton, ordinary scaling can converge slowly.
            from scipy.optimize import root
            keep=np.where(m>0)[0]
            k=f[:,keep];k*=ratio(x,k.sum(1))[:,None]
            def project(y):
                u=k*np.exp(np.clip(np.r_[0.,y],-70,70))
                return u*ratio(x,u.sum(1))[:,None]
            r=root(lambda y: (project(y).sum(0)-m[keep])[1:]/world,np.zeros(len(keep)-1))
            f[:,keep]=project(r.x)
    if (not np.isfinite(f).all() or np.min(f)<0 or np.diag(f).any() or
        max(abs(f.sum(0)-m).max(),abs(f.sum(1)-x).max())>.05):
        raise ArithmeticError("Bilateral fit failed the five-cent margin check")
    return f

def flow(x,m,prior):
    return np.stack([allocate(a,b,c) for a,b,c in zip(x,m,prior)])

def sourcing(hist,method="adaptive",window=5):
    if method=="lagged":return hist[-1]
    a=np.array(hist[-window:],dtype=float)
    w=2.**(np.arange(1-len(a),1)/2)
    return np.einsum('t,tijk->ijk',w/w.sum(),a)

def stable(history):
    return (np.array(history[-3:])>1).sum(0)>=2

def density(binary,which=None):
    """Rows are all countries, columns are all 5,047 goods, including those outside the basket."""
    m=binary.astype(float)
    u=m.sum(0)
    cols=np.arange(m.shape[1]) if which is None else np.asarray(which)
    out=np.empty((m.shape[0],len(cols)))
    for j in range(0,len(cols),512):
        ix=cols[j:j+512]
        phi=ratio(m.T@m[:,ix],np.maximum(u[:,None],u[ix]))
        phi[ix,np.arange(len(ix))]=0
        out[:,j:j+len(ix)]=ratio(m@phi,phi.sum(0),np.nan)
    return out

def activity(x,m,ai,full=True):
    """Country by all-HS6 merchandise, in USD."""
    def side(a):
        r=ratio(a*a.sum(),a.sum(1)[:,None]*a.sum(0),np.nan)
        return r,r>1
    rx,b=side(x);rm,c=side(m)
    seen=(x.sum(1)>0)&(m.sum(1)>0)
    eligible=(x.sum(1)>=1e9)&(m.sum(1)>=1e9)&b.any(1)&c.any(1)
    return dict(b=b,c=c,seen=seen,eligible=eligible,traded=(x.sum(0)>0)&(m.sum(0)>0),
                rx=rx[:,ai].T,rm=rm[:,ai].T,d=density(b,None if full else ai))

def pool_add(history):
    if len(history)<6:return np.array([])
    a,b,o,_,_,q=history[-6:]
    sel=(~a['b']&~b['b']&~o['b']&q['b']&o['traded'][None,:]&
        (o['eligible']&a['seen']&b['seen']&q['seen'])[:,None])
    return o['d'][sel&np.isfinite(o['d'])]

def classify(history,ai,common,archive=False):
    a,b,t=history[-3:]
    support=(a['seen']&b['seen']&t['eligible'])[None,:]&t['traded'][ai,None]
    supply=sum(z['b'][:,ai].T.astype(int) for z in (a,b,t))>=2
    need=sum(z['c'][:,ai].T.astype(int) for z in (a,b,t))>=2
    d=t['d']
    if d.shape[1]!=len(ai):d=d[:,ai]
    d=d.T.astype('f4' if archive else 'f8')
    mask=support&supply
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",RuntimeWarning)
        th=np.nanquantile(np.where(mask,d,np.nan),.25,axis=1)
    fallback=mask.sum(1)<5
    th[fallback]=common
    known=support & (~(need&~supply) | (np.isfinite(d)&np.isfinite(th[:,None])))
    locked=known&need&~supply&(d<th[:,None])
    return dict(rx=t["rx"],rm=t["rm"],eligible=t['eligible'],density=d,threshold=th,
                fallback=fallback,support=support,known=known,supply=supply,need=need,L=locked)

def network(state,f,group=False):
    shares=ratio(f,f.sum(1)[:,None,:])
    L=state['L']
    k=len(L)
    E=np.einsum('pij,pj->ij',shares,L)/k
    G=L.sum(0)
    residual=(L&(f.sum(1)==0)).sum(0)/k
    if group:
        ok=state['eligible'];E=np.vstack((E*ok[:,None],E[~ok].sum(0)))
    if not np.allclose(E.sum(0)+residual,G/k,rtol=1e-11,atol=1e-12):raise ArithmeticError("Exposure mass")
    return dict(E=E,G=G,residual=residual,unknown=(~state['known']).sum(0),shares=shares)

def decompose(before,after,focal):
    """Zero shares are an accounting convention on entry or exit. Retain support flags separately."""
    a,b=before,after
    k=len(b['L'])
    role=np.einsum('pij,pj->ij',a['shares'],b['L'].astype(int)-a['L'])/k
    mix=np.einsum('pij,pj->ij',b['shares']-a['shares'],b['L'])/k
    delta=b['E']-a['E']
    focus=(b['shares'][focal]*b['L'][focal]-a['shares'][focal]*a['L'][focal])/k
    if not np.allclose(role+mix,delta,atol=1e-12,rtol=1e-10):raise ArithmeticError("Decomposition")
    return dict(delta=delta,role=role,mix=mix,focus=focus,other=delta-focus)
