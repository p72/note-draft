from model import *
import time; t0=time.time()
W=weights()
for b,w in W.items():
    miss=[c for c in CATS if c not in('0116x',) and c not in w.index]; s=w.reindex([c for c in CATS if c not in('0116x','7301')]+['0116','0050']).sum()/w['0001']; print(b,'欠',miss,'被覆率',round(s,4))
lp,lq,dp,om,off,N=load(); print(lp.shape,lq.shape,lq.isna().sum().sum(),(N<=0).sum().sum(), om[CATS+['0050']].sum(axis=1).describe()[['min','max']].tolist())
# 集計の検算
i=np.exp((dp*om[dp.columns]).sum(axis=1).cumsum()); y=(i/i.shift(12)-1)*100; o=(off['0001']/off['0001'].shift(12)-1)*100
e=(y-o.reindex(y.index)).dropna(); print('総合YoY誤差 max/mean abs',e.abs().max().round(3),e.abs().mean().round(3)); print(e[e.abs()>.12])
a,q=prep(lp,lq); pickle_=(a,q,om,off); pd.to_pickle((a,q,dp,om,off,N,lp,lq),'prep.pkl')
R,S,E=decomp(a,q,policy()); print('eig',E.sort_values().tail(5)); 
for sc in OFF:
    A=agg(R,om,off,sc); A['需要']=A['需要_当月']+A['需要_過去'];A['供給']=A['供給_当月']+A['供給_過去']; print(sc); print(A.loc[[P(x) for x in('2008-08','2014-05','2019-12','2021-12','2022-12','2023-01','2023-12','2024-12','2025-05','2025-10','2026-05','2026-10')]].round(2).to_string())
print(time.time()-t0)
