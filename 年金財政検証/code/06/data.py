# -*- coding: utf-8 -*-
"""run.py の結果から、記事の図に使う data.csv を作る。usage: python3 data.py data.csv
先に run.py を 5 通り（z65f 3003 2 65 FORCE=1／a68 3003 2 68／a70 3003 2 70／t65 3003 2 65 OPT=tougou／t68 3003 2 68 OPT=tougou）回す"""
import sys,os; OUT=os.path.abspath(sys.argv[1]); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import rule3_real as Z, rules as R, analyze as a, csv
b,r,t=Z.b,a.L('a68'),Z.t65; C=(1965,1970,1976,1982,1990,2000); KW=36.9915   # 現役男子の手取り（2024年度、万円/月）
rate=lambda x,w=None:(x['s5'].out.final_rate['hirei']*(1+(0 if w is None else w[a.I(2118),a.AGES.i(75)]))+x['s5'].out.final_rate['kiso'])
w1,w2=R.solve(r,3,'all')[1],R.solve(r,3,'late')[1]; x=Z.Sh[a.I(2110),a.AGES.i(67)]
T=[('今の制度（65歳）',rate(b),lambda c:R.life(b,c,0)),('68歳に上げるだけ',rate(r),lambda c:R.life(r,c,3)),('70歳に上げるだけ',rate(a.L('a70')),lambda c:R.life(a.L('a70'),c,5)),
   ('68歳＋案1',rate(r,w1),lambda c:R.life(r,c,3,w1)),('68歳＋案2',rate(r,w2),lambda c:R.life(r,c,3,w2)),('68歳＋案3',61.802*x*(1+Z.g),Z.life),('65歳のまま同時終了',rate(t),lambda c:R.life(t,c,0))]
with open(OUT,'w',encoding='utf-8-sig',newline='') as f:
    o=csv.writer(f); o.writerow(['制度','所得代替率(%)','2024年度の手取り37.0万円に当てはめた月額(万円)']+['%d年度生まれ 受取総額(今の制度=1000)'%c for c in C])
    for n,p,g in T: o.writerow([n,round(float(p),2),round(float(p)*KW/100,2)]+[round(float(1000*g(c)/R.life(b,c,0)),1) for c in C])
