"""e-Stat API からデータを取り直すスクリプト。

環境変数 ESTAT_APPID に e-Stat のアプリケーションIDを入れて実行する。
取得結果は data/ に保存する（保存済みファイルがあれば analyze.py と charts.py は再取得なしで動く）。

国交省「自動車燃料消費量調査」の総括表は e-Stat のファイル（Excel）で公開されているため、
mlit_gasoline_total.csv と mlit_passenger.csv は下記の Excel から手で転記した値である。
  総括表（１）燃料消費量の推移（ガソリン）2024年度 statInfId=000040284807
  総括表（２）走行キロの推移（ガソリン）  2024年度 statInfId=000040284810
"""
import os
import time

import pandas as pd
import requests

APPID = os.environ["ESTAT_APPID"]
URL = "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsData"
OUT = os.path.join(os.path.dirname(__file__), "data")


def get(params):
    params = {"appId": APPID, "limit": 100000, **params}
    for _ in range(2):
        r = requests.get(URL, params=params, timeout=90)
        if r.status_code == 403:
            time.sleep(20)
            continue
        r.raise_for_status()
        v = r.json()["GET_STATS_DATA"]["STATISTICAL_DATA"]["DATA_INF"]["VALUE"]
        time.sleep(3)
        return pd.DataFrame([(x["@cat01"], x["@time"], x["$"]) for x in v], columns=["cat", "time", "v"])
    raise RuntimeError("e-Stat 403")


# 家計調査（二人以上の世帯）品目分類（2025年改定）月次
# 数量: 0004023602 / 金額: 0004023601
# cat02 '01'=農林漁家世帯を除く(1985-2007) '03'=二人以上の世帯(2000-)
q = pd.concat([get({"statsDataId": "0004023602", "cdCat01": "070230010", "cdCat02": h, "cdArea": "00000"}).assign(hh=h)
               for h in ["01", "03"]])
q.to_csv(os.path.join(OUT, "fies_gas_q.csv"), index=False)
a = pd.concat([get({"statsDataId": "0004023601", "cdCat01": "070230010,001100000,000300000", "cdCat02": h,
                    "cdArea": "00000"}).assign(hh=h) for h in ["01", "03"]])
a.to_csv(os.path.join(OUT, "fies_amt.csv"), index=False)

# 消費者物価指数（2020年基準）全国 品目別 0003427113: 総合=0001, ガソリン=7301
get({"statsDataId": "0003427113", "cdTab": "1", "cdArea": "00000", "cdCat01": "0001,7301"}).to_csv(
    os.path.join(OUT, "cpi_m.csv"), index=False)
# 年平均（2019年・2024年）の品目別（SNA付表1の実質化に使用）
get({"statsDataId": "0003427113", "cdTab": "1", "cdArea": "00000",
     "cdCat01": "0157,0208,0155,0218,7301,3701,0108,0077,0147,0001",
     "cdTime": "2019000000,2024000000"}).pivot(index="cat", columns="time", values="v").to_csv(
    os.path.join(OUT, "cpi_annual_items.csv"))
print("done")
