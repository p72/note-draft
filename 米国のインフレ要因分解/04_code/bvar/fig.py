import sys;sys.path.insert(0,'/tmp/w')
import numpy as np,pandas as pd,bvar,os
from go import jp,TAX
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
j=jp()[['ip','cpi']].dropna()
r=bvar.run(j,'1997-01',TAX[2:],ndraw=200000);x=bvar.summ(r);print(r['acc'],r['tried'],r['err'],r['lam'],r['mu'])
yy=r['yy'];ix=r['idx']
def rep(a,b,i,n):
    s=(ix>=pd.Period(a,'M'))&(ix<=pd.Period(b,'M'));z=yy[:,s,i].mean(1)
    print(n,a,b,'D %.2f [%.2f,%.2f] S %.2f [%.2f,%.2f] P(D>S)=%.2f'%(z[:,0].mean(),*np.percentile(z[:,0],[16,84]),z[:,1].mean(),*np.percentile(z[:,1],[16,84]),(z[:,0]>z[:,1]).mean()))
for a,b in(('2022-01','2026-10'),('2022-01','2022-12'),('2023-01','2023-12'),('2024-01','2024-12'),('2025-01','2025-12'),('2025-11','2026-10'),('2026-10','2026-10')):
    rep(a,b,1,'CPI');rep(a,b,0,'IP')
print(x[['生産_需要','生産_供給','生産_予測とのズレ','物価_需要','物価_供給','物価_予測とのズレ']].iloc[-24:].round(2).to_string())
out='/mnt/project-files/charts/需要と供給の分解/';os.makedirs(out,exist_ok=True)
y=x.copy();y.index.name='年月';y.round(3).to_csv(out+'日本_需要供給の分解_データ.csv',encoding='utf-8-sig')
plt.rcParams['font.family']=['IPAGothic'];plt.rcParams['axes.unicode_minus']=False
G,O,K='#2a78d6','#e34948','#16213A'
f,ax=plt.subplots(2,1,figsize=(14,10),sharex=True,facecolor='white');t=np.arange(len(x))
for a,v,n in zip(ax,('生産','物価'),('(a) 鉱工業生産指数','(b) 消費者物価指数（総合）')):
    s,d=x[v+'_供給'].values,x[v+'_需要'].values
    a.bar(t,s,.8,color=G,label='供給要因');a.bar(t,d,.8,bottom=np.where(s*d>0,s,0),color=O,label='需要要因')
    a.plot(t,x[v+'_予測とのズレ'],color=K,lw=2.4,label='予測からのズレ（合計）')
    a.axhline(0,color='#555',lw=.9);a.grid(axis='y',color='#e3e6ea');a.set_axisbelow(True)
    a.set_title(n,loc='left',fontsize=17,color=K,pad=9);a.set_ylabel('ポイント',fontsize=13);a.tick_params(labelsize=13)
    a.spines[['top','right']].set_visible(False)
ax[1].set_xticks([i for i,p in enumerate(ix) if p.month==1],[f'{p.year}年' for p in ix if p.month==1]);ax[1].set_xlim(-.8,len(x)-.2)
f.subplots_adjust(left=.07,right=.98,top=.83,bottom=.125,hspace=.2)
f.text(.07,.955,'日本の生産と物価：需要と供給への分解',fontsize=25,color=K,weight='bold')
f.text(.07,.92,'前年同月比が「2019年12月時点の予測」からどれだけズレたか、その要因（月次）',fontsize=14.5,color='#4a5568')
h,l=ax[0].get_legend_handles_labels();o=[l.index(q) for q in('供給要因','需要要因','予測からのズレ（合計）')]
f.legend([h[i] for i in o],[l[i] for i in o],loc='upper left',bbox_to_anchor=(.062,.912),ncol=3,frameon=False,fontsize=14)
f.text(.07,.018,f'注：2変数BVAR(12)、推計期間1997年1月〜2019年12月、符号制約（当月〜2か月後）、採択{r["acc"]:,}回の事後平均。{ix[0].year}年{ix[0].month}月〜{ix[-1].year}年{ix[-1].month}月。\n'
 '　　前年同月比は対数差×100。物価は税率変更の段差を考慮して独自に季節調整。2014年4月と2019年10月の消費増税はダミーで処理。\n'
 '出所：経済産業省「鉱工業指数」（内閣府「景気動向指数」収録値）、総務省「消費者物価指数」。手法はS. Surprenant氏のX投稿（米国版）にならった。',fontsize=11,color='#4a5568',linespacing=1.5)
f.savefig(out+'日本_需要供給の分解.png',dpi=150)
