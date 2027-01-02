# -*- coding: utf-8 -*-
"""余った積立金を給付に回すルールの比較（非公式）。run.py の /tmp/run/*.pkl を読む。usage: python3 rules.py OUT.csv BASE TAG68 TAG68TOUGOU [TAG70 TAG70TOUGOU]
 上乗せは報酬比例（2035年度以降）。all: 受給者全員に同じ率 / late: 開始年齢が上がった世代だけ、遅れた年数に比例
 余りの大きさは、2120年度の積立度合がちょうど1になるように決める"""
import sys; A=sys.argv[:]; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); sys.argv=['x',A[2]]
import analyze as a, numpy as np, csv
from kosoku.stages.s5_emp_shushi.shushi import nendokan,balance,fund_margin,C
from kosoku.stages.s4_kiso_nenkin import run as KR
Y,AG,I=a.YEARS,a.AGES,a.I
yy=Y.labels()[:,None]; xx=AG.labels()[None]; coh=yy-xx
def W(D,kind):
    d=np.clip((coh-1970)//3+1,0,D)
    return np.where(yy>=2035,np.ones(d.shape) if kind=='all' else d,0.)*1.
def tougou(r): return r['s5'].inp.kokusyushi is not None
def evalu(r,w=None):
    s=r['s5']; n=s.inp; p=n.pol; Cc=s.Cc.copy(); ben=s.ben.copy()
    if w is not None: ben[:,0]*=1+w
    i0=I(n.ks)+1; ie=I(n.ke); k=I(p.get('shushi.years.kijun'))
    nendokan(Cc,ben,s.sol.Sh,s.sol.St,n.kra,n.krb,i0,ie,p.get('shushi.nendohosei'),tougou(r)); balance(Cc,s.E,k,i0,ie)
    return Cc,fund_margin(Cc,I(p.get('shushi.years.kend')),p.get('shushi.balance')['ca'])
def solve(r,D,kind):
    _,f0=evalu(r); w=W(D,kind); _,f1=evalu(r,w*.01); g=.01*f0/(f0-f1)
    Cc,f=evalu(r,w*g); assert abs(f)<1e-7*abs(f0),(f,f0); return g,w*g,Cc
def life(r,c,D,w=None):
    l=1.;t=0.
    for x in range(65,115):
        y=min(c+x,2120); i,j=I(y),AG.i(x); u=0 if w is None else w[i,j]
        if x>=65+a.dd(c,D,3): t+=l*(25.222*r['s5'].sol.Sh[i,j]*(1+u)+36.58*r['s5'].sol.St[i,j])
        l*=1-a.qp[min(i,70),x,1:3].mean()
    return t
def kokko(r,Cc,y):
    """公的年金の国庫負担 兆円、2024年度価格（賃金で割り戻し）。調整期間一致では国年分も Cc に入っている"""
    v=Cc[:,C.KOKKO,I(y)].sum()
    if not tougou(r): v+=sum(z[I(y)] for q,z in r['s4'].out.kekka['a']['収支見通し'].items() if q.startswith('国庫（'))
    return v/np.prod(1+r['s5'].E.h[I(2025):I(y)+1])/1e12
KN=None; CO=(1950,1960,1969,1970,1973,1976,1982,1990,2000)
if __name__=='__main__':
    L=a.L; base=L(A[2]); B=evalu(base)[0]; rows=[]
    print('h',base['s5'].E.h[[25,30,40]],'kokko unit',[ (y,base['s5'].Cc[:,C.KOKKO,I(y)].sum()) for y in (2024,2060)])
    for D,tags in ((3,A[3:5]),(5,A[5:7])):
        for t in tags:
            r=L(t); f=r['s5'].out.final_rate; Cc0,m0=evalu(r); print(t,'sol ok',r['s5'].sol.ok,'margin',m0/Cc0[:,C.SHISHUTU,I(2120)].sum())
            for kind in (None,'all','late'):
                if kind is None: w,g,Cc=None,0.,Cc0
                elif m0<1e-3*Cc0[:,C.SHISHUTU,I(2120)].sum(): continue
                else: g,w,Cc=solve(r,D,kind)
                u=0 if w is None else w[I(2118),AG.i(75)]
                row=[t,kind or 'なし',round(100*g,2),round(f['hirei']*(1+u),1),round(f['kiso'],1),round(f['hirei']*(1+u)+f['kiso'],1)]
                row+=[round(100*(life(r,c,D,w)/life(base,c,0)-1),1) for c in CO]+[round(float(Cc[:,C.TUMITATE,I(2119)].sum()/Cc[:,C.SHISHUTU,I(2120)].sum()),1)]
                row+=[round(float(kokko(r,Cc,y)),1) for y in (2035,2045,2060,2080)]; rows.append(row); print(*row)
