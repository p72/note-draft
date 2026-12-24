import sys;sys.path.insert(0,'/tmp/w')
import numpy as np,pandas as pd,bvar,time
from statsmodels.tsa.seasonal import STL
def jp(col='cpi_nsa',ov=None):
    d=pd.read_csv('/tmp/w/jp.csv',index_col=0);d.index=pd.PeriodIndex(d.index,freq='M')
    l=np.log(d['cpi_nsa'].dropna());adj=l.copy()
    # 税率変更の段差を除いてから季節調整し、段差を戻す
    st=pd.Series(0.,l.index)
    for m in('1989-04','1997-04','2014-04','2019-10'):
        g=l.diff();mm=pd.Period(m,'M');s=g[mm]-g[[mm+12*k for k in(-3,-2,-1,1,2,3)]].median();st[l.index>=mm]+=s
    r=STL((l-st).values,period=12,seasonal=13,robust=True).fit();sa=np.exp(l-r.seasonal)
    o=pd.DataFrame({'ip':d['ip'],'cpi':sa});o['off']=d['cpi'];return o
TAX=('1989-04','1997-04','2014-04','2019-10')
if __name__=='__main__':
    w=sys.argv[1];t=time.time()
    if w=='us':
        u=pd.read_csv('/tmp/w/us.csv',index_col=0);u.index=pd.PeriodIndex(u.index,freq='M');u=np.exp(np.log(u.loc['1950':]).interpolate())
        cfg={f'US {s}':(u,s,()) for s in('1960-01','1985-01','1997-01')}
    else:
        j=jp();
        if w=='jp1':
            c=(np.log(j.cpi)-np.log(j.off)).dropna();print('SA vs official: diff sd(%)',100*c.std(), 'yoy maxdiff',100*c.diff(12).abs().max())
        j=j[['ip','cpi']].dropna()
        cfg={'jp1':{'JP 1997':(j,'1997-01',TAX[1:])},'jp2':{'JP 1985':(j,'1985-01',TAX),'JP 1975':(j,'1975-01',TAX)},
             'jp3':{'JP 1997 no dummies':(j,'1997-01',()),'JP 1997 +quake':(j,'1997-01',TAX[1:]+('2011-03','2011-04','2011-05'))}}[w]
    for k,(d,s,q) in cfg.items():
        q=[m for m in q if pd.Period(m,'M')>=pd.Period(s,'M')+12]
        r=bvar.run(d,s,q,ndraw=20000);x=bvar.summ(r)
        print('\n##',k,'lam %.2f mu %.2f acc %d/%d err %.1e'%(r['lam'],r['mu'],r['acc'],r['tried'],r['err']),'%.0fs'%(time.time()-t))
        a=x.groupby(x.index.year).mean();print(a.round(2).to_string());print(x.loc[['2020-05','2022-06','2022-12','2023-01','2025-01']+[str(x.index[-1])]].round(2).to_string())
