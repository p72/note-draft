import sys,glob
sys.path.insert(0,glob.glob('/root/.claude/skills/synced/*/estat-api')[0])
from scripts.estat_api import *
d=get_stats_df("0004052037",cdTab="3",cdArea="00000",cdCat01="0001,0161,0178",cdTimeFrom="2000000101",monthly=True)
d.pivot_table(index='period',columns='cat01_code',values='value').to_pickle('yoy.pkl')
