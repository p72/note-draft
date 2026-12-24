import sys,glob
sys.path.insert(0,glob.glob('/root/.claude/skills/synced/*/estat-api')[0])
from scripts.estat_api import *
import pandas as pd
w=pd.read_pickle('w.pkl')
for i in w:
    d=get_stats_df(i,cdTab="5",cdArea="00000",cdCat01="7301"); print(i,d[['time_name','value','cat01_name']].head(3).values.tolist())
    print(w[i][w[i].cat01_code=='0116'][['time_name','value']].drop_duplicates('value').values.tolist()[:8])
    w[i]=pd.concat([w[i],d])
w and pd.to_pickle(w,'w.pkl')
