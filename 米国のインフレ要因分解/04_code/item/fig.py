from model import *
import sys,glob; sys.path.insert(0,glob.glob('/root/.claude/skills/synced/*/estat-api')[0])
from scripts.estat_api import setup_japanese_font
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
setup_japanese_font(); import os; os.makedirs('/tmp/w/out',exist_ok=True); O='/tmp/w/out/'
a,q,dp,om,off,N,lp,lq=pd.read_pickle('prep.pkl'); R,S,E=decomp(a,q,policy())
C={'趨勢':'#c3c2b7','供給':'#2a78d6','需要':'#e34948','政策':'#eda100','対象外・調整':'#e1e0d9'}
LB={'趨勢':'趨勢（品目ごとの長期平均）','供給':'供給ショック','需要':'需要ショック','政策':'政策・制度（増税、補助金、無償化など）','対象外・調整':'対象外（帰属家賃）・調整'}
res=[]
for sc in OFF:
    A=agg(R,om,off,sc); A['需要']=A['需要_当月']+A['需要_過去'];A['供給']=A['供給_当月']+A['供給_過去']
    A=A[['公式','趨勢','需要','需要_当月','需要_過去','供給','供給_当月','供給_過去','政策','対象外・調整']]; A['対象外・調整']=A['公式']-A[['趨勢','需要','供給','政策']].sum(axis=1)
    B=A.loc['2011-01':].rename(columns={'公式':'前年同月比（公表値）'}).copy(); B.insert(0,'系列',{'総合':'総合','コア':'生鮮食品を除く総合','コアコア':'生鮮食品及びエネルギーを除く総合'}[sc]); res.append(B)
    if sc=='コア': K_=A
pd.concat(res).round(3).to_csv(O+'要因分解_月次.csv',encoding='utf-8-sig',index_label='年月')
fig,ax=plt.subplots(figsize=(12,6.6),dpi=150); A=K_.loc['2012-01':]; x=np.arange(len(A)); pos=np.zeros(len(A));neg=np.zeros(len(A))
for k in C:
    v=A[k].values; b=np.where(v>=0,pos,neg); ax.bar(x,v,bottom=b,color=C[k],width=.86,label=LB[k],lw=0); pos+=np.where(v>=0,v,0);neg+=np.where(v<0,v,0)
ax.plot(x,A['公式'],color='#0b0b0b',lw=2,label='前年同月比（公表値、%）'); ax.axhline(0,color='#52514e',lw=.8)
i=[j for j,t in enumerate(A.index) if t.month==1]; ax.set_xticks(i,[A.index[j].year for j in i]); ax.set_xlim(-1,len(A)+9)
l=A.iloc[-1]; ax.annotate(f"2026年10月\n{l['公式']:.1f}%",(x[-1],l['公式']),xytext=(x[-1]+2,l['公式']+.1),fontsize=10,va='bottom',ha='left',annotation_clip=False)
ax.set_ylabel('前年同月比への寄与（%ポイント）'); ax.grid(axis='y',color='#e1e0d9',lw=.6); ax.set_axisbelow(True); [ax.spines[s].set_visible(False) for s in('top','right')]
h,lab=ax.get_legend_handles_labels(); ax.legend(h,lab,loc='upper left',bbox_to_anchor=(0,1.16),frameon=False,fontsize=10,ncol=3)
fig.suptitle('足元の物価上昇は供給ショックがやや優勢：コアCPI（生鮮食品を除く総合）の要因分解',x=.06,ha='left',fontsize=14.5,weight='bold')
fig.text(.06,.012,f'注：{len(cats_for("コア"))}品目群の価格と実質支出（米は購入重量）を2変量VAR（12か月ラグ）にかけ、予想外の動きが同じ向きなら需要、逆向きなら供給と分類（Dupor and Hogan 2025の方法を応用）。\n　　「政策」は制度変更のあった月の価格変動をまとめたもので、補助金がなかった場合との差ではない。\n出所：総務省「消費者物価指数」（2025年基準）「家計調査」（二人以上の世帯）から計算。2026年10月まで。',fontsize=8.5,color='#52514e')
fig.subplots_adjust(left=.06,right=.95,top=.82,bottom=.15); fig.savefig(O+'要因分解_コアCPI推移.png'); plt.close()
# 品目
cs=cats_for('コア'); w=om.reindex(a.index); T=P('2026-10'); f=lambda k:((R[k][cs]*w[cs]).div(w['_core'],axis=0).rolling(12).sum()*100).loc[T]
d=pd.DataFrame({'品目':[NAME[c] for c in cs],'グループ':[GROUP[c] for c in cs],'需要':f('需要_当月')+f('需要_過去'),'供給':f('供給_当月')+f('供給_過去'),'政策':f('政策'),'趨勢':f('趨勢')},index=cs); d['計（趨勢除く）']=d[['需要','供給','政策']].sum(axis=1)
d.sort_values('供給',ascending=False).round(3).to_csv(O+'品目別寄与_2026年10月_コアCPI.csv',encoding='utf-8-sig',index_label='CPI類符号')
z=d.assign(m=d[['需要','供給','政策']].abs().max(axis=1)).nlargest(18,'m').sort_values('計（趨勢除く）'); fig,ax=plt.subplots(figsize=(10,8),dpi=150); y=np.arange(len(z));pos=np.zeros(len(z));neg=np.zeros(len(z))
for k in('供給','需要','政策'):
    v=z[k].values; ax.barh(y,v,left=np.where(v>=0,pos,neg),color=C[k],height=.66,edgecolor='white',lw=1,label=LB[k]); pos+=np.where(v>=0,v,0);neg+=np.where(v<0,v,0)
for j,v in enumerate(z['計（趨勢除く）']): ax.text(pos[j]+.008,j,f'{v:+.2f}',va='center',fontsize=9)
ax.set_yticks(y,z['品目']); ax.axvline(0,color='#52514e',lw=.8); ax.grid(axis='x',color='#e1e0d9',lw=.6); ax.set_axisbelow(True); [ax.spines[s].set_visible(False) for s in('top','right','left')]; ax.tick_params(axis='y',length=0)
ax.set_xlabel('コアCPI前年同月比への寄与（趨勢を除く、%ポイント）'); ax.legend(frameon=False,loc='lower left',bbox_to_anchor=(-.02,1),ncol=3,fontsize=10)
fig.suptitle('供給要因の上位はガソリンと通信、米は主に需要側で押し下げ（2026年10月）',x=.03,ha='left',fontsize=14,weight='bold'); fig.text(.03,.012,'注：寄与の大きい18品目群。右の数字は3要因の合計。出所：総務省「消費者物価指数」「家計調査」から計算。',fontsize=8.5,color='#52514e')
fig.subplots_adjust(left=.22,right=.96,top=.89,bottom=.1); fig.savefig(O+'品目別寄与_2026年10月.png')
print(len(CATS),(d['計（趨勢除く）'].sum(),d[['需要','供給']].sum().tolist()))
