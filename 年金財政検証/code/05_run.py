# -*- coding: utf-8 -*-
"""基礎年金の調整終了年度を、実績を入れて計算し直す（非公式）。
2024年財政検証プログラムのPython版（https://github.com/p72/nenkin-zaisei-kensyo-2024 の 検証/高速版）を使う。
厚生労働省が作成したものではない。先に同リポジトリで次を実行し、入力データを置く。
    ./fetch.sh program && SKIP_BUILD=1 STEPS=0 検証/実行/run_pipeline.sh 3002
    export NENKIN_REPO=<リポジトリの場所>
usage: python3 05_run.py TAG CASE JIN NC ROUDR [KEY=VAL ...]
 FUND=0/1          国民年金の積立金を実績に置き換える（2024年度末14.30兆円、2025年度末15.61兆円）
 ECON=0/1          2023〜2026年度の物価・実質賃金を実績に
 W26=x             2026年度の実質賃金上昇率（%）を上書き
 OPT=name          制度の選択（kakudai_2 = 200万人の適用拡大。2025年改正に対応）
 P26=x             2026年度の物価上昇率（%。既定2.0は仮置き）
 CASE 3001 高成長実現 / 3002 成長型 / 3003 過去30年投影 / 3004 1人当たりゼロ成長
 JIN 1 中位 3 低位、NC 0 16.4万人 2 25万人、ROUDR 1 進展 2 漸進 3 現状
 記事で使った引数は 05_data.csv にある。
 F25=x             2025年度末の積立金（億円）を上書き
"""
import sys, os, json, dataclasses
R=os.environ['NENKIN_REPO']
sys.path.insert(0, R+'/検証/高速版')
tag,case,jin,nc,roudr=sys.argv[1:6]; kw=dict(a.split('=') for a in sys.argv[6:])
from kosoku.policy.load import load_policy
from kosoku import pipeline
from kosoku.axis import YEARS
import kosoku.stages.s4_kiso_nenkin.tyousei as T, kosoku.stages.s4_kiso_nenkin.run as RR
import numpy as np
OUT=os.environ.get('OUT','/tmp/run'); out=OUT+'/'+tag; os.makedirs(out,exist_ok=True)
W=R+'/work/suuri/rev2024'
class Wk(pipeline.Work):
    def econ_csv(self,c): return out+'/econ.csv'
rows=[l.rstrip('\r\n').split(',') for l in open(W+'/emp/data/u-rev/econ/econ-%s.csv'%case)]
if kw.get('ECON')=='1':
    # 年度: (物価%, 実質賃金%)。2023・24年度の賃金は年金改定で公表された3年平均(▲0.4,▲1.1)に合う値
    act={23:(3.2,-1.36),24:(2.7,-0.86),25:(3.2,-0.1),26:(float(kw.get('P26','2.0')),float(kw.get('W26','-0.1')))}
    for r in rows:
        if r[0].isdigit() and int(r[0]) in act:
            p,w=act[int(r[0])]; r[6]=str(p); r[3]=r[4]=r[5]=str(w)
open(out+'/econ.csv','w').write('\n'.join(','.join(r) for r in rows)+'\n')
if kw.get('FUND')=='1':
    A={2024:143000e8, 2025:float(kw.get('F25','156132'))*1e8}
    def fp(t0,i0,inc,outgo,intr):
        o=np.zeros(YEARS.n); o[i0-1]=t0; p=t0
        for i in range(i0,YEARS.n):
            r=intr[i]; p=p*r+(inc[i]-outgo[i])*np.sqrt(r)
            for y,v in A.items():
                if i==YEARS.i(y): p=v
            o[i]=p
        return o
    T.fund_path=fp; RR.fund_path=fp
if kw.get('ECON')=='1':   # 調整率も実際の改定（2025年度▲0.4%、2026年度▲0.2%）に
    _r=RR.read_max_cut
    def rm(path,first_year=2001):
        o=_r(path,first_year).copy(); o[YEARS.i(2025)]=1.004; o[YEARS.i(2026)]=1.002; return o
    RR.read_max_cut=rm
pol=load_policy(*([kw['OPT']] if 'OPT' in kw else []))
r=pipeline.run(case,pol,Wk(W),out,jin=int(jin),nc=int(nc),roudr=int(roudr))
s4,s5=r['s4'],r['s5']
d=dict(tag=tag,kokatu=int(s4.kokatu_nendo),ok=bool(s4.sol.ok),args=sys.argv[2:],owari=str(s5.out.owari),rate=str(s5.out.final_rate),kiso_owari=int(s4.sol.s_c_nendo),kiso_cut=float(s4.sol.saisyu_cut),
 fund={y:round(float(s4.sol.tumitate[YEARS.i(y)])/1e12,2) for y in (2023,2024,2025,2026,2030,2040,2057,2119)},
 maxcut={y:round(float(s4.E.max_cut[YEARS.i(y)]),5) for y in (2025,2026,2027,2030)})
json.dump(d,open(out+'.json','w'),ensure_ascii=False); print(json.dumps(d,ensure_ascii=False))
import shutil; shutil.rmtree(out)
