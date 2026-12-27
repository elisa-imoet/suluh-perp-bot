import json, math, statistics
coins=["bitcoin","ethereum","solana"]
P={}
for c in coins:
    d=json.load(open(f"/tmp/{c}.json"))["prices"]; P[c]=[p for _,p in d]
n=min(len(v) for v in P.values())
for c in coins: P[c]=P[c][-n:]
rets={c:[math.log(P[c][i]/P[c][i-1]) for i in range(1,n)] for c in coins}

def sim(thresh=0.005,tp=0.008,sl=-0.006,longshort=True,vol_size=True,corr_cap=True,vol_skip=0.04,check_every=12,dd_guard=0.005,trail=None):
    cash=100000.0; pos={}; fills=0; daily=[]; peak=100000; maxdd=0; day_start=100000
    for t in range(25,n):
        mv=sum(q*P[c][t] for c,(q,e) in pos.items()); equity=cash+mv
        peak=max(peak,equity); maxdd=min(maxdd,equity/peak-1)
        if t%24==0: daily.append(equity); day_start=equity
        if t%check_every!=0: continue
        for c in list(pos):
            q,e=pos[c]; pnl=(P[c][t]/e-1)*(1 if q>0 else -1)
            if pnl>=tp or pnl<=sl:
                cash+=q*P[c][t]; fills+=1; del pos[c]
        mv=sum(q*P[c][t] for c,(q,e) in pos.items()); equity=cash+mv
        if dd_guard and equity<day_start*(1-dd_guard): continue
        budget=equity*0.10-sum(abs(q*P[c][t]) for c,(q,e) in pos.items())
        cands=[]
        for c in coins:
            if c in pos: continue
            chg=P[c][t]/P[c][t-24]-1
            rv=statistics.pstdev(rets[c][t-24:t])*math.sqrt(24)
            cands.append((abs(chg),chg,c,rv))
        cands.sort(reverse=True); opened=0
        for achg,chg,c,rv in cands:
            if achg<=thresh: continue
            if not longshort and chg<0: continue
            if vol_skip and rv>vol_skip: continue
            clip=2000.0
            if vol_size: clip=max(500.0,min(2000.0,2000.0*0.02/max(rv,0.005)))
            if corr_cap and opened>=1: clip*=0.5
            if corr_cap and len(pos)>=2: break
            if budget<clip: continue
            side=1 if chg>0 else -1
            q=side*clip/P[c][t]; cash-=q*P[c][t]; pos[c]=(q,P[c][t]); fills+=1; budget-=clip; opened+=1
    equity=cash+sum(q*P[c][-1] for c,(q,e) in pos.items()); daily.append(equity)
    drets=[daily[i]/daily[i-1]-1 for i in range(1,len(daily))]
    g=10; m=sum((1+r)**(1-g) for r in drets)/len(drets); mppm=(1/(1-g))*math.log(m)*365
    return equity/100000-1,maxdd,fills,mppm

for name,kw in [
 ("LS thresh0.5 v2combo",dict()),
 ("LS thresh0.1",dict(thresh=0.001)),
 ("LS thresh1",dict(thresh=0.01)),
 ("LS thresh2",dict(thresh=0.02)),
 ("LS TP0.5 SL-0.4",dict(tp=0.005,sl=-0.004)),
 ("LS TP1.2 SL-0.8",dict(tp=0.012,sl=-0.008)),
 ("LS no volskip",dict(vol_skip=None)),
 ("LS no corrcap",dict(corr_cap=False)),
 ("LS no volsize",dict(vol_size=False)),
 ("LS plain clip2000x3",dict(vol_size=False,corr_cap=False,vol_skip=None,dd_guard=None)),
 ("longonly v2combo",dict(longshort=False)),
 ("LS check6h",dict(check_every=6)),
 ("LS ddguard0.3%",dict(dd_guard=0.003)),
]:
    r,dd,f,m=sim(**kw); print(f"{name:28s} ret {r:+.3%} maxDD {dd:.3%} fills {f} MPPM {m:.3f}")
