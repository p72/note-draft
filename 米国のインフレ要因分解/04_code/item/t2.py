from model import *
a,q,dp,om,off,N,lp,lq=pd.read_pickle('prep.pkl'); pol=policy(); pts=[P(x) for x in('2022-12','2023-12','2024-12','2025-10','2026-10')]
def sh(R,sc='コア',h=12,o=om,f=off):
    A=agg(R,o,f,sc,h); d=A['需要_当月']+A['需要_過去']; s=A['供給_当月']+A['供給_過去']; return d,s,A
def show(n,R,**k):
    d,s,A=sh(R,**k); print(f'{n:22s}',' '.join(f'{d[t]:5.2f}/{s[t]:5.2f}/{A["政策"][t]:5.2f}/{A["趨勢"][t]:4.2f}' for t in pts))
print('需要/供給/政策/趨勢',[str(t) for t in pts])
R,S,E=decomp(a,q,pol); B=R
for sc in OFF: show('基準 '+sc,R,sc=sc)
show('ラグ6',decomp(a,q,pol,K=6)[0]); show('ラグ3',decomp(a,q,pol,K=3)[0]); show('趨勢=2001-19平均',decomp(a,q,pol,trend='pre')[0])
t0=sh(R)[2]['趨勢'].iloc[-1]; show('趨勢=2%',decomp(a,q,pol,shift=2-t0)[0]); show('政策区分なし',decomp(a,q,set())[0])
import model; c0=model.COVID; model.COVID=model.COVID[:0]; show('コロナ期も推計に含む',decomp(a,q,pol)[0]); model.COVID=c0
# 3か月に平均した残差で分類（数量ノイズ対策）は四半期版で代替
rng=np.random.default_rng(0); D_=[];X=[]
for i in range(60):
    d,s,A=sh(decomp(a,q,pol,flip=True,rng=rng)[0]); D_.append([d[t] for t in pts]); X.append([s[t] for t in pts])
D_=np.array(D_);X=np.array(X); print('プラセボ 供給: 平均',X.mean(0).round(2),'5-95%',np.percentile(X,[5,95],axis=0).round(2).tolist())
print('プラセボ供給の順位',[(X[:,j]<sh(R)[1][t]).mean().round(2) for j,t in enumerate(pts)])
dd=np.sign(1); corr=pd.Series({c:np.corrcoef(a[c],q[c])[0,1] for c in CATS}); print('価格×数量変化の相関 中央値',corr.median().round(3)); print('供給判定の割合',(S=='供').values.sum()/((S!='政').values.sum()))
