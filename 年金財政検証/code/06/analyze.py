# -*- coding: utf-8 -*-
"""run.py の結果（/tmp/run/*.pkl）から、厚生年金側の余りと、世代別の生涯受給額の比を出す。
usage: python3 analyze.py BASE TAG..."""
import sys,os,pickle
R=os.environ.get('NENKIN_REPO','.'); sys.path.insert(0,R+'/検証/高速版')
import numpy as np
from kosoku.axis import YEARS,AGES
from kosoku.stages.s5_emp_shushi.shushi import C
from kosoku.stages.s2_emp_kyufu import inputs as IN
L=lambda t: pickle.load(open('/tmp/run/%s.pkl'%t,'rb'))
base=L(sys.argv[1]); I=YEARS.i
pol=base['s5'].inp.pol; ca=pol.get('shushi.balance')['ca']
qp=IN.read_qx(R+'/work/suuri/rev2024/emp/data/u-sinj/QX-M2023.csv',seiy=I(pol.get('kounen.flags.seiy')))
def surplus(r,y0=2035):
    """2120年度の条件をちょうど満たすまでの余り → 比例の一律増 %、保険料率の下げ幅 %pt"""
    s=r['s5']; Cc=s.Cc.sum(0); E=s.E; a,b=I(2119),I(2120)
    m=Cc[C.TUMITATE,a]-ca*Cc[C.SHISHUTU,b]
    def cost(v):
        F=0.
        for i in range(I(y0),a+1): F=F*(1+E.ri[i])+v[i]*(1+E.ri2[i])
        return F
    h=Cc[C.DOKUJI_HIREI]; w=Cc[C.SOHOSHU]
    return Cc[C.TUMITATE,a]/Cc[C.SHISHUTU,b], 100*m/(cost(h)+ca*h[b]), 100*m/cost(w)
def dd(c,D,step): return int(np.clip((c-1970)//step+1,0,D))
def real(r,c,x):
    y=c+x; s=r['s5'].sol
    if y>2120: y=2120
    return 25.222*s.Sh[I(y),AGES.i(min(x,115))]+36.58*s.St[I(y),AGES.i(min(x,115))]
def life(r,c,D,step=3,sex=(1,2)):
    """65歳時点の人の、65歳から死亡までの実質受給額の期待値（物価で割り引き、基礎＋比例の単身モデル）"""
    l=1.;t=0.
    for x in range(65,115):
        k=min(I(c+x),70)  # 死亡率の改善は 2070 年度まで
        if x>=65+dd(c,D,step): t+=l*real(r,c,x)
        l*=1-np.mean([qp[k,x,ss] for ss in sex])
    return t
if __name__=='__main__':
    print('St/Sh 最終（67歳）',[(t,[round(float(z[I(2110),AGES.i(67)]),4) for z in (L(t)['s5'].sol.Sh,L(t)['s5'].sol.St)]) for t in sys.argv[1:]])
    for t in sys.argv[1:]:
        r=L(t); D=int(t[1:3])-65; step=2 if t[0]=='s' else 3
        b=r['s5'].ben.sum(0); b0=base['s5'].ben.sum(0)
        print(t,'積立度合2119/2120 %.2f 比例増 %.1f%% 料率 %.2f%%pt'%surplus(r))
        print('  調整前の給付 対基準（比例・基礎拠出金）',{y:(round(b[0,I(y)].sum()/b0[0,I(y)].sum(),3),round(b[10,I(y)].sum()/b0[10,I(y)].sum(),3)) for y in (2034,2036,2045,2060,2100)})
        print('  月額比/生涯比',{c:(65+dd(c,D,step),round(real(r,c,75)/real(base,c,75),3),round(life(r,c,D,step)/life(base,c,0),3)) for c in (1950,1960,1965,1969,1970,1973,1976,1979,1982,1990,2000)})
