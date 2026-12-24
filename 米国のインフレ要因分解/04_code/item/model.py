"""日本版インフレ要因分解（Dupor-Hogan 2025, セントルイス連銀WP 2025-007 の方法を応用）
入力: cpi.pkl, fies.pkl, w.pkl, gas_exp.csv, rice_kg.csv（fetch.py で e-Stat API から取得）, 2020/2025年基準の品目情報一覧
"""
import numpy as np, pandas as pd, openpyxl, warnings
from statsmodels.tsa.seasonal import STL
warnings.filterwarnings('ignore')
D='/tmp/w/'
# CPI類符号: (家計調査コード, 短縮名, 大分類)
M={'0004':('062','米'),'0005':('063','パン'),'0006':('064','麺類'),'0007':('065','他の穀類'),'0009':('067','生鮮魚介'),'0010':('068','塩干魚介'),
'0011':('069','魚肉練製品'),'0012':('070','他の魚介加工品'),'0014':('072','生鮮肉'),'0015':('073','加工肉'),'0018':('075','牛乳'),'0019':('076','乳製品'),'0020':('077','卵'),
'0022':('079','生鮮野菜'),'0024':('080','乾物・海藻'),'0025':('081','大豆加工品'),'0026':('082','他の野菜加工品'),'0028':('084','生鮮果物'),'0029':('085','果物加工品'),
'0031':('087','油脂'),'0032':('088','調味料'),'0033':('089','菓子類'),'0035':('091','主食的調理食品'),'0036':('092','他の調理食品'),'0038':('094','茶類'),'0039':('095','コーヒー・ココア'),
'0040':('096','他の飲料'),'0041':('097','酒類'),'0042':('098','外食'),
'0165':('103','家賃'),'0052':('105','設備材料'),'0053':('106','工事サービス'),'0056':('108','電気代'),'0057':('109','ガス代'),'0058':('110','灯油など'),'0059':('111','上下水道料'),
'0062':('114','家事用耐久財'),'0063':('115','冷暖房用器具'),'0064':('116','一般家具'),'0066':('117','室内装備品'),'0070':('118','寝具類'),'0073':('119','家事雑貨'),'0077':('120','家事用消耗品'),'0081':('121','家事サービス'),
'0084':('123','和服'),'0085':('124','洋服'),'0090':('128','シャツ・セーター'),'0094':('132','下着類'),'0098':('138','履物類'),'0103':('136+137','他の被服'),'0106':('139','被服サービス'),
'0108':('141+142','医薬品・サプリ'),'0109':('143','保健医療用品'),'0110':('144','保健医療サービス'),
'0112':('146','交通'),'0114':('148','自動車'),'0115':('149','自転車'),'0116x':('150-G','自動車維持（ガソリン除く）'),'7301':('G','ガソリン'),'0117':('151','通信'),
'0119':('153','授業料等'),'0120':('154','教科書・参考書'),'0121':('155','補習教育'),
'0123':('157','教養娯楽用耐久財'),'0128':('158','教養娯楽用品'),'0134':('159','書籍・印刷物'),'0139':('161','宿泊料'),'0177':('162','パック旅行費'),'0140':('163','月謝類'),'0141':('164','他の教養娯楽サービス'),
'0146':('167','理美容サービス'),'0147':('168','理美容用品'),'0151':('169','身の回り用品'),'0155':('170','たばこ'),'0156':('171','他の諸雑費')}
CATS=list(M); NAME={k:v[1] for k,v in M.items()}
FRESH=['0009','0022','0028']; ENERGY=['0056','0057','0058','7301']
FOOD=[c for c in CATS if c<'0043' and c not in FRESH]
SERV=['0042','0165','0053','0081','0106','0110','0112','0117','0119','0121','0139','0177','0140','0141','0146','0156']
GROUP={c:('エネルギー' if c in ENERGY else '生鮮食品' if c in FRESH else '食料（生鮮除く）' if c in FOOD and c!='0042' else 'サービス' if c in SERV else 'その他の財') for c in CATS}
NOSA=['0056','0057','0058','0059','7301','0119','0155','0117','0165','0110']   # 価格に季節性がない/補助金で乱れる → 価格は季調しない
P=lambda s:pd.Period(s,'M')
def policy():
    """政策・制度ショックとして別枠にする（品目, 月）"""
    S=set(); add=lambda cs,ms:S.update((c,P(m)) for c in cs for m in ms)
    food8=[c for c in FOOD+FRESH if c not in('0041','0042')]
    add([c for c in CATS if c not in('0165','0119')],['2014-04']); add(['0056','0057','0059','0117'],['2014-05'])
    add([c for c in CATS if c not in food8+['0165']],['2019-10']); add(['0056','0057','0059'],['2019-11'])
    add(['0119'],['2010-04','2014-04','2020-04','2024-04','2025-01','2025-04','2026-04'])           # 授業料の無償化
    add(['0117'],['2021-04','2021-08','2021-10'])                                                     # 携帯料金の引下げ
    add(['0056','0057'],['2023-02','2023-05','2023-10','2024-05','2024-06','2024-07','2024-09','2024-11','2024-12','2025-02','2025-04','2025-05','2025-08','2025-09','2025-10','2025-11',
                         '2026-02','2026-04','2026-05','2026-08','2026-09','2026-10','2026-11'])       # 電気・ガス支援
    add(['7301','0058'],['2023-06','2023-07','2023-08','2023-09','2023-10','2024-12','2025-01','2025-05','2025-06'])
    add(['7301'],['2008-04','2008-05','2025-11','2025-12','2026-01','2026-04'])                          # 燃料油補助・暫定税率
    add(['0139','0177'],['2020-07','2020-08','2020-10','2020-12','2021-01','2022-10','2022-11','2023-01','2023-04','2023-07','2023-08'])  # GoTo・全国旅行支援
    add(['0177'],['2024-01'])                                                                         # 海外パック旅行の調査再開による段差
    add(['0155'],['2003-07','2006-07','2010-10','2018-10','2020-10','2021-10','2022-10','2026-04','2026-10'])               # たばこ税
    add(['0059'],['2022-07','2022-08','2022-09','2022-10','2025-06','2025-10','2026-06','2026-09'])   # 水道料金減免
    add(['0110'],['2003-04','2022-10'])
    return S
def wide(f):
    d=pd.read_pickle(D+f); return d.pivot_table(index='period',columns='cat01_code',values='value')
def weights():
    w=pd.read_pickle(D+'w.pkl'); out={}
    for i,b in (('0002050001',2005),('0003036792',2010),('0003143513',2015)):
        d=w[i].dropna(subset=['value']); out[b]=d[d.time_name.str.contains(str(b))].groupby('cat01_code').value.first() if d.time_name.str.contains(str(b)).any() else d.groupby('cat01_code').value.first()
    for f,b in (('w2020',2020),('4-1',2025)):
        ws=openpyxl.load_workbook(D+f'dl/x/{f}.xlsx',data_only=True)['品目情報一覧']; r={}
        hdr=[c.value for c in ws[3]]; iw=[str(x) for x in hdr].index('ウエイト')
        for row in ws.iter_rows(min_row=5,values_only=True):
            for v in row[:iw]:
                if isinstance(v,(str,int)) and str(v).strip().isdigit() and len(str(v).strip())==4 and isinstance(row[iw],(int,float)): r.setdefault(str(v).strip(),row[iw])
        out[b]=pd.Series(r)
    return out
def load():
    cp=wide('cpi.pkl'); fi=wide('fies.pkl'); g=pd.read_csv(D+'gas_exp.csv'); g=pd.Series(g.value.values,index=pd.PeriodIndex(g.period,freq='M'))
    W=weights()
    cp=cp.loc['1999-12':]; official=cp[['0001','0161','0178','0050']].copy(); y=pd.read_pickle(D+'yoy.pkl')
    for c in OFF.values(): official[c+'y']=y[c]
    V={}   # 各期のラスパイレス価額（基準ごと）
    base=lambda y:2005 if y<=2010 else 2010 if y<=2015 else 2015 if y<=2020 else 2020 if y<=2025 else 2025
    cols=[c for c in CATS if c!='0116x']+['0116','0050']
    dl={}; om={}
    idx=cp.index
    for t in idx[1:]:
        b=base(t.year); w=W[b].reindex(cols).copy()
        if b==2005 and pd.isna(w.get('0177')): pass
        ref=cp.loc[f'{b}-01':f'{b}-12',cols].mean() 
        v1=w*cp.loc[t,cols]/ref; v0=w*cp.loc[t-1,cols]/ref
        for v in (v1,v0): v['0116x']=v['0116']-v['7301']
        v1=v1.drop('0116');v0=v0.drop('0116')
        L=(v1-v0)/np.log(v1/v0); L=L.where((v1-v0).abs()>1e-12*v1,v1)
        LT=(v1.sum()-v0.sum())/np.log(v1.sum()/v0.sum()) if v1.sum()!=v0.sum() else v1.sum()
        dl[t]=np.log(v1/v0); om[t]=L/LT; V[t]=v1.sum()/v0.sum()
        om[t]['_core']=(v1.drop(FRESH).sum()+v0.drop(FRESH).sum())/(v1.sum()+v0.sum()); om[t]['_cc']=(v1.drop(FRESH+ENERGY).sum()+v0.drop(FRESH+ENERGY).sum())/(v1.sum()+v0.sum())
    dp=pd.DataFrame(dl).T.astype(float); om=pd.DataFrame(om).T.astype(float)
    dp.index=om.index=pd.PeriodIndex(dp.index,freq='M')
    N=pd.DataFrame(index=fi.index)
    for c,(f,_) in M.items():
        N[c]= fi['150']-g if f=='150-G' else g if f=='G' else sum(fi[x] for x in f.split('+'))
    lp=dp.cumsum().loc['2000-01':,CATS]; lq=np.log(N.where(N>0)).interpolate()-lp.reindex(N.index)
    kg=pd.read_csv(D+'rice_kg.csv'); lq['0004']=np.log(pd.Series(kg.value.values,index=pd.PeriodIndex(kg.period,freq='M'))).reindex(lq.index)   # 米だけは実質支出ではなく購入重量(kg)を数量に使う
    lp=lp.bfill(); lq=lq.bfill(); return lp,lq,dp,om,official,N
def sa(s): return s-STL(s,period=12,seasonal=13,robust=True).fit().seasonal
def prep(lp,lq,end='2026-10'):
    p=pd.DataFrame({c:(lp[c] if c in NOSA else sa(lp[c].loc[:end])) for c in CATS}).loc[:end]
    q=pd.DataFrame({c:sa(lq[c].loc[:end]) for c in CATS})
    return p.diff().iloc[1:],q.diff().iloc[1:]
COVID=pd.period_range('2020-02','2021-12',freq='M')
def decomp(dp,dq,pol,K=12,trend='full',shift=0.0,flip=None,rng=None,shapiro=False):
    """品目ごとVAR(K) → 残差の符号で分類 → 現在/過去の寄与に分解。戻り値 dict[成分]=DataFrame(月×品目)"""
    T=dp.index; est=~T.isin(COVID); names=['需要_当月','需要_過去','供給_当月','供給_過去','政策','初期値','趨勢']
    out={n:{} for n in names}; sig={}; eig={}
    win=est&((T<=P('2019-12')) if trend=='pre' else np.ones(len(T),bool))
    for c in dp:
        ispol=np.array([(c,t) in pol for t in T])
        Y=np.c_[dp[c].values,dq[c].values]; mu=Y[win&~ispol].mean(0); mu=mu+np.array([shift/1200,0]); Z=Y-mu
        PV=np.where(ispol,Z[:,0],0.0); Z=np.where(ispol[:,None],0.0,Z)   # 制度変更は一回限りの段差として取り除き、VARで波及させない
        n=len(Z); X=np.hstack([np.vstack([np.full((j,2),np.nan),Z[:-j]]) for j in range(1,K+1)])
        ok=est&~ispol&(np.arange(n)>=K); B=np.linalg.lstsq(X[ok],Z[ok],rcond=None)[0]
        F=np.zeros((2*K,2*K)); F[:2]=B.T; F[2:,:-2]=np.eye(2*K-2); eig[c]=abs(np.linalg.eigvals(F)).max()
        W=np.zeros_like(Z); W[K:]=Z[K:]-X[K:]@B; 
        sup=W[:,0]*W[:,1]<0
        if flip: sup=rng.random(n)<0.5
        src={'需要':~sup,'供給':sup}
        for k,m in src.items():
            z=np.zeros((n,2)); w=W*m[:,None]
            for t in range(K,n): z[t]=z[t-K:t][::-1].ravel()@B+w[t]
            out[k+'_当月'][c]=w[:,0]; out[k+'_過去'][c]=z[:,0]-w[:,0]
        out['政策'][c]=PV; out['趨勢'][c]=np.full(n,mu[0])
        sig[c]=np.where(ispol,'政',np.where(sup,'供','需'))
    R={k:pd.DataFrame(v,index=T) for k,v in out.items() if k!='初期値'}
    R['初期値']=dp-sum(R.values()); 
    return R,pd.DataFrame(sig,index=T),pd.Series(eig)
def cats_for(scope): return {'総合':CATS,'コア':[c for c in CATS if c not in FRESH],'コアコア':[c for c in CATS if c not in FRESH+ENERGY]}[scope]
OFF={'総合':'0001','コア':'0161','コアコア':'0178'}
def agg(R,om,official,scope='コア',h=12):
    """寄与度（%pt）。公式の前年比と合計が一致するよう、残りを「対象外・調整」に入れる"""
    cs=cats_for(scope); w=om.reindex(R['趨勢'].index); den={'総合':1,'コア':w['_core'],'コアコア':w['_cc']}[scope]
    A=pd.DataFrame({k:(v[cs]*w[cs]).sum(axis=1)/den for k,v in R.items()}).rolling(h).sum()*100
    o=official[OFF[scope]]; A['公式']=(official[OFF[scope]+'y'] if h==12 else (o/o.shift(h)-1)*100).reindex(A.index)
    A['対象外・調整']=A['公式']-A[list(R)].sum(axis=1); return A.dropna()
