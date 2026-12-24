from model import *
import model
a,q,dp,om,off,N,lp,lq=pd.read_pickle('prep.pkl'); pol=policy(); R,S,E=decomp(a,q,pol); print('基準の最大固有値',E.max().round(3))
c0=model.COVID; model.COVID=c0[:0]; Rc,_,Ec=decomp(a,q,pol); bad=list(Ec[Ec>=1].index); print('コロナ込みで発散',[(NAME[c],round(Ec[c],3)) for c in bad])
for c in bad:
    for k in Rc: Rc[k][c]=R[k][c]
A=agg(Rc,om,off,'コア'); print('コロナ込み（発散品目は基準値）',A.loc[[P('2025-10'),P('2026-10')]].round(2).to_string())
Q=lambda s:s.groupby(s.index.asfreq('Q')).mean()
pa=Q(a.cumsum()).diff().iloc[1:-1]; qa=Q(q.cumsum()).diff().iloc[1:-1]; oq=Q(om); fq=Q(off); model.COVID=pd.period_range('2020Q1','2021Q4',freq='Q'); polq={(c,t.asfreq('Q')) for c,t in pol}
r=np.random.default_rng(0); ps=[pd.Period(x,'Q') for x in('2023Q4','2025Q3','2026Q3')]
f=lambda R:[(lambda A:[A.loc[p,'供給_当月']+A.loc[p,'供給_過去'] for p in ps])(agg(R,oq,fq,'コア',4))][0]
Rq,_,Eq=decomp(pa,qa,polq,K=4); print('四半期 固有値',Eq.max().round(3)); act=np.array(f(Rq)); X=np.array([f(decomp(pa,qa,polq,K=4,flip=True,rng=r)[0]) for _ in range(200)])
print('四半期 実際',act.round(2),'乱数5-95%',np.percentile(X,[5,95],axis=0).round(2).tolist(),'順位',(X<act).mean(0))
A=agg(R,om,off,'総合'); print('総合',A.loc['2026-10'].round(2).to_dict())
for c in ('0004',):
    n=N['062']if '062' in N else N[c]; r_=N[c]/np.exp(lp[c]); print('米 実質支出YoY',((r_/r_.shift(12)-1)*100).loc['2025-06':].round(0).tolist())
