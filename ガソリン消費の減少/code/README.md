# code/ — ガソリン消費はなぜ減ったのか

記事「[01_ガソリン消費はなぜ減ったのか](../01_ガソリン消費はなぜ減ったのか.md)」の再計算用コードとデータ。

## 再計算の手順

```bash
pip install pandas numpy statsmodels matplotlib openpyxl requests
python analyze.py   # 推計・要因分解。結果は results.txt、data/rolling.csv、data/decomp.csv
python charts.py    # 記事の図（01_chart_*.png）を親フォルダに出力
```

`data/` の保存済みファイルだけで動く。データを取り直すときは、e-Stat のアプリケーションIDを環境変数に入れて `fetch.py` を実行する。

```bash
export ESTAT_APPID=あなたのアプリケーションID
python fetch.py
```

## data/ の中身

| ファイル | 内容 | 出典 |
| --- | --- | --- |
| `fies_gas_q.csv` | ガソリン購入数量（L/世帯/月） | 家計調査 品目分類（2025年改定）数量 statsDataId 0004023602 |
| `fies_amt.csv` | ガソリン支出・消費支出・世帯人員 | 同 金額 0004023601 |
| `cpi_m.csv` | CPI 総合・ガソリン（月次） | 消費者物価指数（2020年基準）0003427113 |
| `cpi_annual_items.csv` | CPI 品目別の2019年・2024年平均 | 同上 |
| `monthly.csv` | 上を結合した推計用データ（analyze.py が作成） | — |
| `mlit_gasoline_total.csv` | ガソリン車全体の燃料消費量（kL）・走行キロ（千km）、年度 | 自動車燃料消費量調査 2024年度 総括表（１）（２） |
| `mlit_passenger.csv` | 自家用乗用車の車種別 燃料消費量（百万kL）・走行キロ（十億km） | 同上（自家用シート） |

自動車燃料消費量調査の値は、e-Stat で公開されている Excel（statInfId 000040284807、000040284810）から転記した。

## 推計の概要

- 前年同月比モデル：Δ12 ln(数量) を Δ12 ln(実質価格)、Δ12 ln(実質消費支出)、コロナ期ダミー3本で回帰（OLS、Newey-West 標準誤差、ラグ13）。
- 水準モデル：ln(数量) を ln(実質価格)、ln(実質消費支出)、線形トレンド、月ダミー、コロナ期ダミーで回帰。
- ローリング推計：前年同月比モデルを10年窓でずらして推計。
- 要因分解：2019年と2024年の年平均の対数差を、前年同月比モデルの弾力性と水準モデルのトレンド項で分解。
