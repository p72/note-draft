from model import *
import model
a,q,dp,om,off,N,lp,lq=pd.read_pickle('prep.pkl'); pol=policy(); R,S,E=decomp(a,q,pol); pts=[P(x) for x in('2022-12','2023-12','2024-12','2025-10','2026-10')]
# --- 高速プラセボ: 符号だけ乱数にして5000回
def placebo(sc,tp,n=5000,seed=1):
    cs=cats_for(sc); w=om.reindex(a.index); den={'総合':pd.Series(1.0,index=w.index),'コア':w['_core'],'コアコア':w['_cc']}[sc]
    T=a.index; e=T.get_loc(tp); K=12; est=~T.isin(COVID); G=[];Sg=[]
    for c in cs:
        isp=np.array([(c,t) in pol for t in T]); Y=np.c_[a[c],q[c]]; Z=np.where(isp[:,None],0.0,Y-Y[est&~isp].mean(0)); m=len(Z)
        X=np.hstack([np.vstack([np.full((j,2),np.nan),Z[:-j]]) for j in range(1,K+1)]); ok=est&~isp&(np.arange(m)>=K)
        Bm=np.linalg.lstsq(X[ok],Z[ok],rcond=None)[0]; W=np.zeros_like(Z); W[K:]=Z[K:]-X[K:]@Bm
        Psi=[np.eye(2)]
        for h in range(1,e+1): Psi.append(sum(Bm[2*(j-1):2*j].T@Psi[h-j] for j in range(1,min(K,h)+1)))
        Psi=np.array(Psi)[:,0,:]; g=np.zeros(m); ww=(w[c]/den).values
        for t in range(e-11,e+1): g[:t+1]+=ww[t]*np.einsum('sk,sk->s',Psi[t-np.arange(t+1)],W[:t+1])
        G.append(g*100); Sg.append((W[:,0]*W[:,1]<0))
    G=np.array(G).ravel(); G_=G[G!=0]; Sg=np.array(Sg).ravel()[G!=0]; act=G_[Sg].sum(); r=np.random.default_rng(seed)
    sim=np.array([G_[r.random(len(G_))<.5].sum() for _ in range(n)]); return act,G_.sum(),sim.mean(),np.percentile(sim,[5,95]),(sim<act).mean()
for sc in ('総合','コア','コアコア'):
    for t in pts:
        r=placebo(sc,t,2000); print(sc,t,'供給実際%.2f 需給計%.2f 乱数平均%.2f 5-95%%[%.2f,%.2f] 順位%.3f'%(r[0],r[1],r[2],*r[3],r[4]))
# --- 四半期版
Q=lambda s:s.groupby(s.index.asfreq('Q')).mean()
pa=Q(a.cumsum()).diff().iloc[1:]; qa=Q(q.cumsum()).diff().iloc[1:]; oq=Q(om); fq=Q(off)
c0=model.COVID; model.COVID=pd.period_range('2020Q1','2021Q4',freq='Q'); polq={(c,t.asfreq('Q')) for c,t in pol}
Rq,Sq,_=decomp(pa,qa,polq,K=4); model.COVID=c0
Rq={k:v.iloc[:-1] for k,v in Rq.items()}
A=agg(Rq,oq,fq,'コア',4); A['需要']=A['需要_当月']+A['需要_過去'];A['供給']=A['供給_当月']+A['供給_過去']
print('四半期版コア');print(A.loc[[pd.Period(x,'Q') for x in('2022Q4','2023Q4','2024Q4','2025Q3','2026Q1','2026Q2','2026Q3')]].round(2).to_string())
# --- 品目別 2026-10 コア
def item(tp,sc='コア'):
    cs=cats_for(sc); w=om.reindex(a.index); den=w['_core']; f=lambda k:((R[k][cs]*w[cs]).div(den,axis=0).rolling(12).sum()*100).loc[tp]
    d=pd.DataFrame({'需要':f('需要_当月')+f('需要_過去'),'供給':f('供給_当月')+f('供給_過去'),'政策':f('政策')}); d['名']=[NAME[c] for c in d.index]; d['群']=[GROUP[c] for c in d.index]; return d
for t in ('2025-10','2026-10'):
    d=item(P(t)); print(t); print(d.groupby('群')[['需要','供給','政策']].sum().round(2)); 
    for k in ('供給','需要','政策'): x=d.sort_values(k); print(k,'上',[(r.名,round(r[k],2)) for _,r in x.iloc[::-1].head(8).iterrows()],'下',[(r.名,round(r[k],2)) for _,r in x.head(5).iterrows()])
A=agg(R,om,off,'コア'); A['需要']=A['需要_当月']+A['需要_過去'];A['供給']=A['供給_当月']+A['供給_過去']; print(A.loc['2025-10':][['需要','供給','政策','趨勢','対象外・調整','公式']].round(2).to_string())
A=agg(R,om,off,'総合');print((A['対象外・調整']).loc['2011':].abs().describe().round(2).to_dict())
