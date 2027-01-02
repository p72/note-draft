# -*- coding: utf-8 -*-
"""支給開始年齢の引き上げの試算（非公式）。財政検証の高速版（p72/nenkin-zaisei-kensyo-2024 検証/高速版）に重ねる。
usage: python3 run.py TAG CASE ROUDR TARGET [OPT=名前,名前] [C0=1970] [STEP=3]
  TARGET 65/68/70。C0 年度生まれから 66 歳、以後 STEP 生年度ごとに 1 歳ずつ上げる（男女同じ、基礎・比例とも）
やり方: 老齢年金の受け取り方（繰上げ・65歳・繰下げ）を全員そのまま d 年うしろへずらす。
  = 年齢 x < 受給開始年齢 + d の老齢給付を 0 にする。繰上げ・繰下げの率は新しい開始年齢から数える。
  就労・保険料・障害年金・遺族年金は動かさない。
計算プログラムは https://github.com/p72/nenkin-zaisei-kensyo-2024 。環境変数 NENKIN_REPO にその場所を入れる。
先に SKIP_BUILD=1 STEPS=0 検証/実行/run_pipeline.sh CASE で入力を置く。1 通り約 80 秒。
"""
import sys, os, json, shutil, pickle
R=os.environ.get('NENKIN_REPO','.'); sys.path.insert(0, R+'/検証/高速版')
import numpy as np
from copy import copy
tag,case,roudr,target=sys.argv[1:5]; kw=dict(a.split('=') for a in sys.argv[5:])
C0=int(kw.get('C0',1970)); STEP=int(kw.get('STEP',3)); D=int(target)-65
from kosoku.policy.load import load_policy
from kosoku import pipeline
from kosoku.axis import YEARS, AGES
import kosoku.stages.s2_emp_kyufu.shke as SH
import kosoku.stages.s3_nat.run as NAT
from kosoku.stages.s5_emp_shushi.shushi import C
def d_of(coh): return np.clip((np.asarray(coh)-C0)//STEP+1, 0, D)

# ② 厚生年金: t[x, xx, i]（xx 0〜5 = 65〜60歳、6〜10 = 66〜70歳で受給開始、i=1〜8 老齢）
def kmask(k):
    x=np.arange(SH.NX); xx=np.arange(SH.NXX); c=np.where(xx<=5,65-xx,60+xx)
    d=d_of(YEARS.label(k)-x)[:,None]
    return np.where((d>0)&(x[:,None]<c[None]+d),0.,1.)
def mk(a,m):
    a=a.copy(); a[:,:,1:9]*=m.reshape(m.shape+(1,)*(a.ndim-2)); return a
_juk,_kis=SH.shkejuk,SH.shkekiso
def juk(ctx,ag,k,t4k,hn2k,t6k,t4,hn2,t6):
    m=kmask(k); _juk(ctx,ag,k,mk(t4k,m),hn2k,mk(t6k,m),mk(t4,m),hn2,mk(t6,m))
def kis(ctx,ag,k,t4k,t6k,t4,t6):
    m=kmask(k); _kis(ctx,ag,k,mk(t4k,m),mk(t6k,m),mk(t4,m),mk(t6,m))
# ③ 国民年金（基礎）: rorei[x, j]（j = 受給開始年齢 − 60）
_agg=NAT.aggregate_year
def agg(inp,cls,st,yi,S):
    x=AGES.labels() ; j=60+np.arange(st.rorei.shape[1]); d=d_of(YEARS.label(yi)-x)[:,None]
    m=np.where((d>0)&(x[:,None]<j[None]+d),0.,1.)[...,None]
    s=copy(st); s.rorei=st.rorei*m; s.rorei_ichibu=st.rorei_ichibu*m
    _agg(inp,cls,s,yi,S)
if D or kw.get('FORCE'): SH.shkejuk,SH.shkekiso,NAT.aggregate_year=juk,kis,agg

out='/tmp/run/'+tag; os.makedirs(out,exist_ok=True)
pol=load_policy(*(kw['OPT'].split(',') if 'OPT' in kw else []))
r=pipeline.run(case,pol,R+'/work/suuri/rev2024',out,roudr=int(roudr))
s4,s5=r['s4'],r['s5']; f=s5.out.final_rate; o=s5.out.owari
pickle.dump(dict(s4=s4,s5=s5),open(out+'.pkl','wb'))
d=dict(tag=tag,args=sys.argv[2:],rate={k:float(v) for k,v in f.items()},hirei_end=int(o['kend_h']),kiso_end=int(o['kend_t']),kiso_ok=bool(s4.sol.ok))
json.dump(d,open(out+'.json','w')); print(json.dumps(d)); shutil.rmtree(out)
