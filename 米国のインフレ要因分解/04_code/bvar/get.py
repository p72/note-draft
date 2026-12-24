import sys,glob,json,urllib.request
sys.path.insert(0,glob.glob('/root/.claude/skills/synced/*/estat-api')[0])
from scripts.estat_api import get_stats_df
import pandas as pd
ip=get_stats_df("0003446462",cdCat01="2010",monthly=True)
out={'ip':ip['value']}
for c,k in(("0901","cpi"),("0906","cc"),("0001","cpi_nsa")):
    d=get_stats_df("0004052037",cdTab="1",cdCat01=c,cdArea="00000",monthly=True); out[k]=d['value']
j=pd.DataFrame(out); j.to_csv('/tmp/w/jp.csv'); print(j.apply(lambda s:(s.first_valid_index(),s.last_valid_index()))); print(j.tail(6)); print(j['cpi'].isna().loc['1990':].sum())
u={}
for s in("INDPRO","CPIAUCSL"):
    r=json.load(urllib.request.urlopen(f"https://api.stlouisfed.org/fred/series/observations?series_id={s}&api_key={__import__("os").environ["FRED_API_KEY"]}&file_type=json",timeout=40))['observations']
    u[s]=pd.Series({x['date']:float('nan') if x['value']=='.' else float(x['value']) for x in r})
u=pd.DataFrame(u);u.index=pd.PeriodIndex(u.index,freq='M');u.to_csv('/tmp/w/us.csv');print(u.tail(3))
