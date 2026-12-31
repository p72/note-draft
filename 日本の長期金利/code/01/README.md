# 日本の10年金利の分解を再現する

[本文](https://github.com/p72/note-draft/blob/main/%E6%97%A5%E6%9C%AC%E3%81%AE%E9%95%B7%E6%9C%9F%E9%87%91%E5%88%A9/01_%E6%97%A5%E6%9C%AC%E3%81%AE10%E5%B9%B4%E9%87%91%E5%88%A9%E3%81%AF%E3%81%AA%E3%81%9C%E4%B8%8A%E3%81%8C%E3%81%A3%E3%81%9F%E3%81%AE%E3%81%8B.md)の推計と作図に必要なファイルを収録した。2026年11月までのデータを固定している。米国の公表値は推計の入力に使っていない。

## 実行方法

このディレクトリで次を実行する。作図には日本語フォントが必要である。標準は Noto Sans CJK JP とし、環境変数 `JP_FONT` で変更できる。動作確認は Python 3.12 で行った。

```sh
python -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 matplotlib==3.10.8 xlrd==2.0.1
python run.py
```

同梱の入力CSVを用い、ネットワークに接続せずに2階層上の本文と同じ場所にCSV 5点とPNG 4点を出力する。`python run.py --no-plots` なら表だけを更新する。数値計算では通常の実行モードを使う。Python の `-O` は検算の一部を無効にする。

原資料から入力を作り直す場合に限り、`python prepare.py .cache` を先に実行する。日本証券業協会の日別ファイル107本などを取得し、キャッシュがあれば再利用する。発行計画はPDFからの転記なので自動取得の対象に含めていない。配布元の改訂・形式変更により、後日の取得値が本稿と異なる可能性がある。

## 入力の出所

| ファイル | 内容・取得方法 |
|---|---|
| [nominal.csv](nominal.csv) | 財務省[国債金利情報・全期間CSV](https://www.mof.go.jp/jgbs/reference/interest_rate/data/jgbcm_all.csv)の1～10年（y1～y10）を毎月最終掲載日に抽出。日本銀行[コールレート](https://www.stat-search.boj.or.jp/ssi/mtshtml/fm02_m_1.html)の無担保翌日物の月末値（FM02'STRECLUCON）と月中平均（FM02'STRACLUCON）を年月で結合。1986年7月～2026年11月の485行。 |
| [benchmark.csv](benchmark.csv) | [中島上智氏の推計値](https://sites.google.com/site/jnakajimaweb/yieldj)の[日次データ、2026年12月版](https://github.com/jouchinakajima/program/blob/f3004229a7afeb6638ecdc8e56409e5508d83bd3/yield_D.csv)から、2018年1月以降の上記月末日の ExpectedRate-10Y と TermPremium-10Y を抽出。日本銀行の公式推計ではない。 |
| [pairs.csv](pairs.csv) | 日本証券業協会[公社債店頭売買参考統計値](https://market.jsda.or.jp/shijyo/saiken/baibai/baisanchi/)から名目債と物価連動債を抽出し、財務省[入札結果](https://www.mof.go.jp/jgbs/reference/appendix/jgb_historical_data.xls)の「10年物価連動」と突合。date は気配の基準日、publication は発表日付、url は原CSV。 |
| [tankan.csv](tankan.csv) | 日本銀行[短観](https://www.stat-search.boj.or.jp/info/tankan_code.html)の全規模・全産業、物価全般の見通し。DB は CO。1・3・5年後の前年比を[時系列統計API](https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=jp&db=CO&code=TK99F0000204HCQ00000,TK99F0000205HCQ00000,TK99F0000206HCQ00000)で取得。2017年12月～2026年9月調査。 |
| [issuance.csv](issuance.csv) | 財務省「[令和9年度国債管理政策の概要](https://www.mof.go.jp/jgbs/issuance_plan/fy2027/highlight261225.pdf#page=5)」5頁の短期債（1年以下）とカレンダーベース市中発行額の合計を兆円単位で転記。2018～2026年度は最終補正、2027年度は当初計画。政府短期証券は加えていない。 |

中島氏の原データには、2026年9月30日が2行ある。予想短期金利・タームプレミアムの順に、1行目は2.0650％・0.9920％、2行目は2.0676％・0.9894％で、いずれも合計は3.057％となる。元の2行を残して計算時に後の行を採った。仮に前の行を使うと、同日を端点とする寄与度がそれぞれ0.26bp動く。2024年2月末と2026年11月末の比較には影響しない。

## 名目金利の推計

[acm.py](acm.py) は Adrian, Crump and Moench の[スタッフレポート](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr340.pdf)の式（6）、（13）～（17）、（25）～（27）を参考にした日本向けの実装である。月次データ、年限、カーブの復元、短期金利の代理変数は本稿で選んだ。

1. [財務省の公表金利](https://www.mof.go.jp/faq/jgbs/04ha.htm)は固定利付国債の半年複利の最終利回りである。これを額面価格に対応する利率と近似する。無担保翌日物が1カ月続くと仮定して短期の端点を置き、半年刻みの利率を線形補間する。半年ごとの利払いを順に差し引いて割引係数を求め、連続複利のゼロ金利に直す。自然3次スプラインで1～120カ月の金利を用意する。
2. 3～120カ月の各金利から標本平均を引き、主成分を5個取り出す。切片付きVAR（1）を当てはめ、主成分の予想外の変動を求める。短期金利も定数と主成分に回帰する。
3. 6～120カ月の6カ月刻みの20年限で、各債券を1カ月保有した対数超過収益を作る。売却時には残存期間を1カ月短くする。これを前月の主成分と当月の予想外の変動に回帰し、年限間の回帰で分散補正を含むリスクの価格を求める。
4. 推定したリスクの価格を使う場合と、それをゼロと置く場合の債券価格をそれぞれ漸化式で120カ月まで計算する。前者の利回りが fit、後者が expected、差が tp である。expected は複利に伴う凸性の調整を含む。VARの各月の条件付き予想の単純平均 avg は基本推計の全月で expected より4.675bp高い。従って、同じ10年満期での変化幅は一致する。
5. 財務省の10年金利 mof と復元したゼロ金利 spot の差が quote_gap、spot と fit の差が fit_error である。両者の和 other を独立に残し、mof = expected + tp + other とする。基本推計の spot に対する当てはめの二乗平均平方根誤差は全標本で5.90bp、2020年以降で1.91bpである。これは各成分の推計誤差を表す値ではない。

基本推計における主成分の推移行列の固有値の最大絶対値は、現実の予想を表す側で0.991、価格付けの側で1.004である。本稿の計算は10年までに限定し、超長期の均衡には外挿しない。政策の枠組みの変化を直接モデル化しておらず、推計開始月にも敏感である。

## 物価連動債と短観

[bonds.py](bonds.py) と [run.py](run.py) で処理する。各月末の翌営業日付ファイルを用い、残存期間が最も長い物価連動債と、償還日が最も近い当初10年の固定利付国債を組み合わせる。発行日前取引（WI）は除いた。対象の107カ月すべてで名目債の償還日は10日後である。

- 物価連動債は連動元金100当たりの平均単価を使う。発表日付を受渡日とみなし、前後の利払日の実日数から経過利子を加える。半年ごとのクーポンと満期の100を現在価値に割り引き、経過利子込みの価格と一致する年率を数値的に解く。初回も通常の半年として扱い、休日による利払日の移動や元本保証のオプション価値は調整しない。第25回債の年0.2％は[財務省告示](https://www.mof.go.jp/about_mof/act/kokuji_tsuutatsu/kokuji/KO-20201209-0287-14.pdf)とも照合した。
- 名目債の平均複利利回りから上記の実質利回りを引いてBEIを求める。残存期間は約8.84～9.77年。別に8年半を挟む2本の物価連動債を線形補間し、財務省の8年・9年金利の平均と比べた。2026年3月末のBEIについて、財務省『[債務管理リポート2026](https://www.mof.go.jp/jgbs/publication/debt_management_report/2026/saimu2026.pdf)』137頁の1.740％と0.3bp以内で合うことを検算する。財務省の出所は日本相互証券である。
- 短観は3・6・9月調査を翌月から、12月調査は12月から使用した。各年の前年比として2・4年目を線形補間し、6年目以降は5年目の値を繰り返す。残存年数を最も近い月数 n に丸め、端数年は月数で按分して平均する。2024年2月は[2023年12月調査](https://www.boj.or.jp/statistics/tk/yoshi/tk2312.htm)を使用した。2026年11月は2026年9月調査の数値を使い、[2026年12月調査](https://www.boj.or.jp/statistics/tk/yoshi/tk2612.htm)の前回調査欄と照合した。
- 連続複利のモデル成分、半年複利の市場利回り、企業の前年比を年率のまま差し引く近似である。残差には表示方法の違い、銘柄差、流動性や元本保証の価値などが入る。投資家の期待や純粋なリスクプレミアムを識別するDKWモデルの推計ではない。

## 出力と検算

| 出力 | 読み方 |
|---|---|
| [01_acm.csv](../../01_acm.csv) | 月末の金利と寄与の水準、年率％。ex_nak と tp_nak は中島推計。 |
| [01_bei.csv](../../01_bei.csv) | 名目債 nominal、物価連動債 real、差額 bei、財務省10年金利と名目債の差 bridge。85 は残存8年半。expected_n は n カ月の予想短期金利成分、pi_ref は短観の仮定値、real_expectation_ref は両者の差。real_gap と inflation_gap は本文第5節の③と④。 |
| [01_change_bp.csv](../../01_change_bp.csv) | 各列の終点値から起点値を引き、100倍してbp表示。期間は from_date と to_date を参照。 |
| [01_sensitivity.csv](../../01_sensitivity.csv) | 基本推計と開始時期を変えた6通り、主成分3個・4個、超過収益の年限を12通りに削減、コール月平均、PCHIP補間、利回りを直接ゼロ金利と近似の計13仕様。各8期間。first は推定標本の開始日、start は変化幅の起点。末尾の水準は年率％、変化幅はbp。 |
| [01_issuance.csv](../../01_issuance.csv) | 年度、予算区分、短期債と全体の発行予定額（兆円）、短期債の割合（％）。 |

割引係数からの額面価格の復元、回帰行列のランク、予想金利の逐次計算との一致、月末日の突合、利回りからの価格の復元、各期間の寄与度の合計を実行時に検査する。数値計算ライブラリの違いで下位の桁が、フォントの違いで図の表示が変わることがある。

## 中島推計の参考文献

- 一上響・上野陽一（2013）「[ゼロ金利下におけるタームプレミアムの推計：日米英の長期金利の分析](https://www.boj.or.jp/research/wps_rev/wps_2013/wp13j06.htm)」日本銀行ワーキングペーパーシリーズ No.13-J-6。
- Nakajima, J.（2025）[Impact of US monetary policy spillovers and yield curve control policy](https://www.ier.hit-u.ac.jp/Common/publication/DP/DPS-A760.pdf), Discussion Paper Series A No.760, Institute of Economic Research, Hitotsubashi University.
