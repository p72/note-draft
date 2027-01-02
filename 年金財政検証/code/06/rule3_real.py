# -*- coding: utf-8 -*-
"""同時終了案の現実的な形: 2030年度まで調整 → 止める → 余りを2035年度から基礎・比例の両方に同率で上乗せ。と、65歳のまま同時終了した場合の世代別"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); sys.argv=['x','x','z65f']
import rules as R, analyze as a, numpy as np
from kosoku.stages.s5_emp_shushi.solve import shift_forward
from kosoku.stages.s5_emp_shushi.shushi import nendokan,balance,fund_margin,C
I,AG=a.I,a.AGES; CO=(1950,1960,1969,1970,1973,1976,1982,1990,2000)
b=a.L('z65f'); t65=a.L('t65'); print('65歳のまま同時終了',t65['s5'].out.final_rate['total'],[round(100*(R.life(t65,c,0)/R.life(b,c,0)-1),1) for c in CO])
r=a.L('t68'); s=r['s5']; n=s.inp; p=n.pol; Sh=t65['s5'].sol.Sh.copy(); shift_forward(Sh,I(2030),I(n.ke)); s.sol.Sh=s.sol.St=Sh
w=R.W(3,'all')
def ev(g):
    Cc=s.Cc.copy(); ben=s.ben.copy()
    for j in (0,6,7,10,11): ben[:,j]*=1+w*g
    i0=I(n.ks)+1; ie=I(n.ke)
    nendokan(Cc,ben,Sh,Sh,n.kra,n.krb,i0,ie,p.get('shushi.nendohosei'),True); balance(Cc,s.E,I(p.get('shushi.years.kijun')),i0,ie)
    return Cc,fund_margin(Cc,I(p.get('shushi.years.kend')),p.get('shushi.balance')['ca'])
f0=ev(0)[1]; f1=ev(.01)[1]; g=.01*f0/(f0-f1); Cc,f=ev(g); assert abs(f)<1e-6*abs(f0)
x=Sh[I(2110),AG.i(67)]; print('g%',100*g,'比例',25.222*x*(1+g),'基礎',36.58*x*(1+g),'計',61.802*x*(1+g),'上乗せ前',61.802*x)
def life(c):
    l=1.;t=0.
    for y0 in range(65,115):
        y=min(c+y0,2120); i,j=I(y),AG.i(y0)
        if y0>=65+a.dd(c,3,3): t+=l*61.802*Sh[i,j]*(1+w[i,j]*g)
        l*=1-a.qp[min(i,70),y0,1:3].mean()
    return t
print([round(100*(life(c)/R.life(b,c,0)-1),1) for c in CO],'国庫',[round(float(R.kokko(r,Cc,y)),1) for y in (2035,2045,2060,2080)])
