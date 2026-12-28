# 第4回　製造業の付加価値価格はなぜ下がったのか

「時間あたり実質賃金」ディレクトリで次のコマンドを実行する。Python 3.10以降と日本語フォント（Noto Sans CJK JP など）を使用する。

```sh
python -m pip install numpy pandas matplotlib
python code/04/analyse.py
```

入力は input/ と[第3回のSNA.csv](../03/SNA.csv)。ネット接続なしで図3点と次のCSVを作り直せる。2026年12月28日取得。

- SNA_deflators.csv は製造業の公表合計から求めた付加価値デフレーター、15業種を再集計したもの、電子関連2業種を除いたもの。各年の実質伸び率を前年名目額シェアで加重して連鎖した。すべて1994年＝100。
- price_contributions_pp.csv は前年からの価格指数の変化に対する各業種の寄与（1994年＝100のポイント）。各業種の当年名目額から前年名目額×実質伸び倍率を引き、製造業全体の前年価格評価額で割った上で、前年の製造業の価格指数を掛けた。年次の残差は絶対値で0.002ポイント未満。
- sector_indices.csv は付加価値価格・生産性・報酬の比較。製造業全体では公表合計を使用。除外系列は各業種の就業者数または雇用者数に雇用者の平均労働時間を掛けて合計した。付表の「その他の製造業」には印刷業を含む。内訳の時間を合計すると公表合計から計算した時間と若干異なる。第3回と同様、自営業者等の時間は同業種の雇用者と同じと仮定した。
- SNA_wages_periods.csv は第3回の製造業の期間変化率。実質化には持ち家の帰属家賃を除く家計最終消費支出デフレーターを用いる。
- IOPI_annual.csv と IOPI_periods.csv は日銀の7部門の投入・産出物価、固定投入比率での単位付加価値、寄与度等。CGPI_annual.csv と CGPI_periods.csv は円建てと契約通貨建ての輸出入物価。月次値の単純平均を年平均とした。22系列の各年の月数と重複、寄与の和、SNAの恒等式を検査する。

## 入力列を原資料から取り直す場合

- [内閣府「2025年度国民経済計算」](https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2025/2025_kaku_top.html)の主要系列表3（名目・実質）と付表2（名目）・3（暦年）。input/value_added.csv と input/factors.csv は製造業部分。金額は十億円、人数は万人、時間は雇用者1人あたり年間時間。番号0は合計である。主要系列表は内訳15分類、付表は14分類のため、最後の区分の扱いが異なる。
- [日本銀行・時系列統計データ検索API](https://www.stat-search.boj.or.jp/info/api_manual.pdf)の getDataCode を使用した。format=csv、lang=jp、startDate=200701、endDate=201512。db=PR03は製造業部門別投入・産出物価指数（2011年基準）、db=PR01は企業物価指数（2020年基準）。code は input/iopi_labels.csv、input/cgpi_labels.csv の SERIES_CODE をカンマで結ぶ。各回答の系列・年月・値を input/iopi.csv、input/cgpi.csv に収めた。
- [日銀の単位付加価値指数計算用ファイル](https://www.boj.or.jp/research/brp/ron_2016/ron160617a.htm)の data シート、単位付加価値指数の行のE列から7部門の中間投入比率を抽出したのが input/weights.csv である。
- 原表からの抽出は openpyxl と xlrd を追加し、python code/04/prepare.py を実行する。内閣府の原表は raw/ に自動取得する。日銀は raw/ に iopi.csv、cgpi.csv（API出力のままのCP932）、iopi160617.xls を置いたものだけ再抽出する。原表の照合用に checksums.txt を収録した。raw/sna03.csv は第3回のSNA.csvと同一で、再計算はリポジトリ内の第3回のファイルを直接参照する。
