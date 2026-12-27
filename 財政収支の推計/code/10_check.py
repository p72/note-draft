"""10_「経済を良くするって、どうすれば」のコラムで学ぶ、予算の読み方 の計算をたどる。

数字はすべて財務省の公表PDFから書き写したもの（単位：億円）。
実行：python 10_check.py
"""

# 資料A 令和7年度補正後予算フレーム（hosei251128d.pdf）
A = dict(tax=806_980, other=124_601, bonds=403_431, redemption=184_748, interest=93_626,
         pb=-125_057)          # 「政策的支出による赤字相当分」125,057 を符号付きにしたもの
A_tax_initial = 778_190         # 令和7年度当初の税収
A_hosei_alone = -117_241        # 当初→補正後の「赤字相当分」の増加 117,241

# 資料B 令和8年度2次補正後予算フレーム（hosei261225d.pdf）
B = dict(tax=940_590, other=127_718, bonds=326_975, redemption=191_942, interest=118_159,
         pb=-16_874)
B_pb_initial = 13_429           # 令和8年度当初の基礎的財政収支（黒字）
B_change = -30_303              # 当初→2次補正後の変化（1次補正と2次補正の合計）
# 令和8年度補正予算（第1号）フレーム（hosei260603a.pdf）：予備費など31,135を特例公債でまかなった
hosei1_alone = -31_135

# 資料C 令和8年度租税及び印紙収入補正後予算額概算（hosei261225e.pdf）「一般会計分計」
C = dict(kessan2025=842_226, initial2026=837_350, hosei2026=940_590)

# 資料D 令和9年度予算フレーム（seifuan2027/02.pdf）
D = dict(tax=997_610, other=123_857, bonds=395_120, redemption=183_934, interest=159_014,
         pb=-52_173)

# 資料E 令和9年度予算のポイント 16ページ（基金返納、一般会計分）
fund_return_2027 = 30_937
# 資料F 我が国の財政事情 注4（危機管理投資・成長投資促進債（仮称）の令和9年度末残高1.9兆円）
bridge_bonds_2027 = 19_000
# 資料G 令和8年度補正予算（第2号）の概要（hosei261225c.pdf）
defense_fund_transfer = 36_814
surplus_2025, fx_surplus = 13_034, 23_780


def pb_check(x):
    return x["redemption"] + x["interest"] - x["bonds"]


def policy_spending(x):
    return x["tax"] + x["other"] - x["pb"]


print("手順1 税収")
print("  当初比", C["hosei2026"] - C["initial2026"], " 決算比", C["hosei2026"] - C["kessan2025"])

print("手順2 基礎収支の検算（償還費+利払費-公債金）")
for name, x in [("A", A), ("B", B), ("D", D)]:
    print(f"  {name}: 計算 {pb_check(x):,}  資料 {x['pb']:,}")
print("  2025→2026 改善", B["pb"] - A["pb"], " 2026→2027 変化", D["pb"] - B["pb"])

print("手順3 2026年度の改善の内訳")
pA, pB, pD = policy_spending(A), policy_spending(B), policy_spending(D)
print(f"  政策経費 2025 {pA:,}  2026 {pB:,}  増加 {pB - pA:,}")
print("  税収", B["tax"] - A["tax"], " その他収入", B["other"] - A["other"], " 政策経費", -(pB - pA))
print("  繰入れの財源の合計", surplus_2025 + fx_surplus, "（繰入れ", defense_fund_transfer, "）")
print("  繰入れを除く政策経費の増減", pB - defense_fund_transfer - pA)

print("手順4 2027年度の悪化の内訳")
print(f"  政策経費 2027 {pD:,}")
print("  税収", D["tax"] - B["tax"], " その他収入", D["other"] - B["other"], " 政策経費", -(pD - pB))

print("手順5〜7 基金返納とつなぎ国債を足し戻す")
adj = D["pb"] - fund_return_2027 - bridge_bonds_2027
print(f"  2027年度 {adj:,}  2026年度からの悪化 {B['pb'] - adj:,}")

print("財務省の比べ方（補正単独の基礎収支＋翌年度当初）")
# 2次補正は公債金の増減がゼロ（建設+8,290、特例-8,290）。国債費は償還+13,044、利払-12,212（資料B・G）
B2_alone = (13_044 - 12_212) - 0
print("  1次補正+2次補正", hosei1_alone + B2_alone, "（資料Bの当初→2次補正後", B_change, "）")
print("  前の組", A_hosei_alone + B_pb_initial, " 後の組", B2_alone + D["pb"])
print("  税収の上振れを除く：前", A_hosei_alone + B_pb_initial - (A["tax"] - A_tax_initial),
      " 後", B2_alone + D["pb"] - (C["hosei2026"] - C["initial2026"]))
print("  後の組に1次補正も足す", hosei1_alone + B2_alone + D["pb"])
