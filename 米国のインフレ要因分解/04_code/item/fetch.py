import sys,glob,pickle
sys.path.insert(0,glob.glob('/root/.claude/skills/synced/*/estat-api')[0])
from scripts.estat_api import *
codes=[f"{i:04d}" for i in range(1,249)]
job=sys.argv[1]
if job=='w':
    out={}
    for i in ["0003143513","0003036792","0002050001"]:
        d=__import__('pandas').concat([get_stats_df(i,cdTab="5",cdArea="00000",cdCat01=",".join(c)) for c in (codes[:90],codes[90:180])])
        out[i]=d; print(i,len(d),d.time_name.unique()[:6])
    pickle.dump(out,open('w.pkl','wb'))
if job=='p':
    gas=[x['code'] for x in get_classes("0004052037")['cat01']['items'] if 'ガソリン' in x['name']]; print(gas)
    need=codes[:100]; L=[]
    for ch in (codes[:90],codes[90:180],codes[180:]+gas): L.append(get_stats_df("0004052037",cdTab="1",cdArea="00000",cdCat01=",".join(ch),cdTimeFrom="1999001212",monthly=True))
    d=pd.concat(L) if 'pd' in globals() else __import__('pandas').concat(L); d.to_pickle('cpi.pkl'); print(len(d),d.cat01_name.nunique())
if job=='f':
    L=[]
    for a,b in ((59,120),(121,186)): L.append(get_stats_df("0002070001",cdCat01=",".join(f"{i:03d}" for i in range(a,b+1)),cdCat02="03",cdArea="00000",cdTimeFrom="2000000101",monthly=True))
    d=__import__('pandas').concat(L); d.to_pickle('fies.pkl'); print(len(d),d.cat01_name.nunique())

if job=='g':   # ガソリンの支出額と米の購入重量（品目分類 2025年改定）
    for i,c,o in (("0004023601","070230010","gas_exp.csv"),("0004023602","010110001","rice_kg.csv")):
        d=get_stats_df(i,cdCat01=c,cdCat02="03",cdArea="00000",cdTimeFrom="2000000101",monthly=True)
        d=d.reset_index() if 'period' not in d.columns else d; d[['period','value']].to_csv(o,index=False); print(o,len(d))
