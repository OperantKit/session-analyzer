# 公表値との照合

[English](../en/reference-values.md)

`session_analyzer.analytics` の各分析を、出典とどう照合しているかの一覧です。analytics の 57 本のうち、公表値と一致 10 本、独立な参照実装と一致 4 本、原典の式と一致 6 本、公表値はあるが本文を取れていない 6 本、公表値の無い 31 本です。後ろの 37 本は閉形式・既知のパラメータの回復・手計算で確かめています。

各行は `@pytest.mark.reference(module=..., verdict=..., source=...)` を付けたテストです。`tests/test_reference_value_coverage.py` は、印の付いたテストを持たない analytics の module があるとき、`properties`・`not-retrieved` の module が理由付きの許可リストに無いとき、この表が印と食い違うときに失敗します。

判定:

- `published`: 原典、または参照パッケージの公表出力に載る値と一致。
- `reference-implementation`: 同じデータを独立なパッケージにかけた結果と一致。
- `definition`: 原典の式と一致 (原典に数値例が無い)。
- `not-retrieved`: 原典に値は載るが、本文を取れていない (スキャン PDF・有料)。それまでは性質で確かめる。
- `properties`: 公表値が無い。閉形式・既知のパラメータの回復・手計算で確かめる。

| module | 判定 | 出典 | 参照実装 | テストが確かめること |
|---|---|---|---|---|
| `aversive` | `published` | Azrin (1960) | — | 抑制比が本文の 1 日の反応数 900 / 2800 と一致、初回の罰セッションの毎分 40 → 15 未満 |
| `ddm` | `published` | Wagenmakers, van der Maas & Grasman (2007) | EZ-diffusion (R, appendix) | 付録の出力 v 0.09993853・a 0.1399702・Ter 0.30003 |
| `forgetting` | `published` | White (1985) | — | Table 1 の正答数から Table 2 の log d0・b・VAC・平均平方を再現、10 件とも差は 0.0015 以内。0.5 秒で誤答 0 の 1 羽は、その遅延を除くと一致 |
| `delay_reduction` | `published` | Fantino (1969) | — | Table II の予測値 4 つ（.90・.55・.75・1.00） |
| `discontinuous_recording` | `published` | Brereton, Tuke & Fernandez (2022) | — | Table 1: 5 秒と 50 秒のインターバルでの one-zero 記録の平均誤差 (6 欄) と一致 |
| `interobserver_agreement` | `published` | Reed & Azulay (2011); Hartmann (1977) | — | Reed & Azulay の計算例: 総数 100%・正確な数 66.7%・インターバルごと 71.4%・生起 50%・非生起 60%。Hartmann の表 2・3: 5 つの表の一致率・生起の一致・κ と、1 つの表の非生起の一致 |
| `pr_schedule` | `published` | Richardson & Roberts (1996) | — | 比率列の 1〜20 段が原著に印刷された列と一致 |
| `randomization_test` | `published` | Bulté & Onghena (2008, 2009); Heyvaert & Onghena (2014); Michiels & Onghena (2019); Yamada (1999) | — | AB: 21 通り・4.07・p = 1/21、ABAB: 165 通りで p = .0242、455 通りで p = .01318681。交替: 84 通りで p = .04761905、924 通りで p = 5/924。多層ベースライン: 15,000・24・28,561 通りと 11.02。公表の p とは照合できていない (1 つは標本の値、2 つは載っているデータから出てこない)。作り物のデータで、分数で数えた結果と一致 |
| `signal_detection` | `published` | Stanislaw & Todorov (1999) | — | 図 1: d′ 2.00・c −0.50・ln β −1.00・A′ .89・B″ −0.55 |
| `single_case` | `published` | Parker, Vannest & Davis (2011) | `scipy.stats.kendalltau` | NAP 38.5/42・PND 5/7・Tau 35/42・Tau-U 31/42。Tau-U の件数は Parker, Vannest, Davis & Sauber (2011) の表 1 と一致。傾向を含む行の tau-b は SciPy と一致 |
| `hierarchical_gml` | `reference-implementation` | Gelman & Hill (2007) | statsmodels `MixedLM` | 推定値・対数尤度・固定効果の標準誤差が statsmodels (最尤法) と一致 |
| `hmm_segment` | `reference-implementation` | Rabiner (1989) | hmmlearn `GaussianHMM` | 推定値・対数尤度・Viterbi 経路が hmmlearn と一致 |
| `psychometric` | `reference-implementation` | Wichmann & Hill (2001) | statsmodels binomial GLM | μ・σ・対数尤度が statsmodels と一致 (γ = 0・lapse = 0) |
| `survival` | `reference-implementation` | Kaplan & Meier (1958) | lifelines `KaplanMeierFitter` | Freireich の 6-MP 群で S(t)・中央値 23 が lifelines と一致 |
| `clock_drift` | `definition` | Riley (2008) | — | 傾きと切片が 5.18 節の最小二乗の直線と一致、既知の 100 ppm のずれを回復 |
| `peak` | `definition` | Roberts (1981); Balcı & Freestone (2020) | — | 頂点時刻は反復する中央値、頂点の率は原典の計算例の毎分 24 と一致。`analyze_peak_trial_lhl` は印刷された式の手計算と一致。式の元とされる Church, Meck & Gibbon (1994) は有料で未確認。`analyze_peak_trial_mle` と `analyze_peak_trial_binned` はこのパッケージ独自の方法で、既知の低-高-低の試行の回復だけを確認 |
| `monetary_choice` | `definition` | Kaplan et al. (2016) | — | 計算例 (式 6) の k、作り物の項目での採点の手計算。印刷された採点結果とは比べていない |
| `reversal_learning` | `definition` | Bari et al. (2010); Dalton et al. (2016) | — | 作り物の 14 試行 (逆転 2 回) で、すべての度数が手で数えた値と一致 (数値例なし) |
| `tracking` | `definition` | Meyer et al. (2012) | — | Table 1 の式と ±0.5 のしきい値 (数値例なし) |
| `preference_pulse` | `definition` | Krägeloh, Davison, & Elliffe (2005); Boutros, Elliffe, & Davison (2011) | — | 手続きの反応の窓・40 反応と 20 反応の下限・2 秒の区間・±3.5 に一致。pulse の大きさは図にしか無い。仕込んだ大きさと長さを回復 |
| `generalization` | `not-retrieved` | Guttman & Kalish (1956) | — | 有料で未取得。独立なプロファイル最小二乗と一致 |
| `killeen_law` | `not-retrieved` | Killeen (1994) | — | 当てはめ値の表は有料で未取得。β・γ の識別性 |
| `matching` | `not-retrieved` | Baum (1974) | `numpy.polyfit` | Table 1 の本文未取得。当てはめは最小二乗と一致、単一観測は手計算 |
| `momentum` | `not-retrieved` | Nevin (1992) | `numpy.linalg.lstsq` | 公表値は本文未取得。既知の m を回復 |
| `schneider_segment` | `not-retrieved` | Schneider (1969) | — | breakpoint の表は本文未取得。正確な 2 直線の記録から回復 |
| `time_matching` | `not-retrieved` | Baum & Rachlin (1969) | `numpy.polyfit` | データの表は本文未取得。最小二乗・`matching` と一致 |
| `demand` | `properties` | Hursh & Silberberg (2008); Kaplan et al. (2019) | beezdemand (R)、P_max のみ | 既知のパラメータを回復。log10 の当てはめは SciPy の最小二乗と一致。近似と厳密の P_max は beezdemand README の出力 (Pmaxd 8.453799、Omaxd 22.63159) と一致 |
| `discounting` | `properties` | Myerson & Green (1995) | — | 既知の k・s・h を回復。s = 1 で双曲線、h = 1 で期待値に一致 |
| `visual_analysis` | `properties` | Kratochwill et al. (2010) | — | 水準・傾向・変動・即時性・重なりを手計算 |
| `bout` | `properties` | Shull, Gaynor & Grimes (2001) | — | 既知の 2 成分混合を回復 (原著の対数生存法とは推定法が違う) |
| `breakpoint` | `properties` | Richardson & Roberts (1996) | — | 公表の比率列の上で最後に完了した比率 (閾値ちょうどを含む) |
| `change_point` | `properties` | Gallistel, Fairhurst & Balsam (2004) | — | 0/1・回数・事象の時刻の列で既知の率の段差を回復し、定常列で出る変化点の数を抑える |
| `choice` | `properties` | Herrnstein (1961) | — | 比率としきい値の手計算 |
| `concurrent_chains` | `properties` | Mazur (2001) | — | V = A/(1 + kD) の閉形式 |
| `cross_elasticity_matrix` | `properties` | Hursh & Roma (2013) | `numpy.polyfit` | 偏弾力性を回復、`unit_price` と一致 |
| `extinction_burst` | `properties` | Lerman & Iwata (1995) | — | しきい値と窓の境界の手計算 |
| `indifference` | `properties` | Mazur (1987) | — | 安定窓の手計算、滴定の収束 |
| `irt_spectrum` | `properties` | Wei (2006) | `numpy.correlate`, `scipy.signal.periodogram` | NumPy / SciPy の標準関数と一致 |
| `lag_variability` | `properties` | Page & Neuringer (1985) | — | Lag-N の合格率の手計算 |
| `latency` | `properties` | none cited | Python `statistics` | 対応付けと打ち切りの手計算、要約は `statistics` と一致 |
| `laws_of_covariance` | `properties` | Podlesnik & Baum (2024) | — | 閉形式 (点予測の式は本 module 独自) |
| `log_survivor` | `properties` | Shull (1991) | — | Poisson の IRT で傾き −rate の直線 |
| `matching_induction` | `properties` | Baum & Grace (2020) | — | 誘導項 = tanh(ln r / 2)、パラメータを回復 (式は本 module 独自) |
| `ngram_entropy` | `properties` | Towse & Neil (1998) | `scipy.stats.entropy` | de Bruijn 列で H_n = n ビット |
| `observing` | `properties` | Dinsmoor (1983) | — | 率と比の手計算 |
| `prp` | `properties` | Fry, Kelleher & Cook (1960) | — | 累積が t^p のとき quarter-life = 0.25^(1/p) |
| `renewal` | `properties` | Bouton (2004) | — | 文脈の設計の全組と比の手計算 |
| `rescorla_wagner` | `properties` | Rescorla & Wagner (1972) | — | V_n = λ(1 − (1 − αβ)^n)。複合 CS は誤差の和、A+ の後の AX+ での阻止 (blocking)、単一 CS は刺激 1 つの場合と一致 |
| `resurgence` | `properties` | Epstein (1985) | — | 窓つきの平均・差・比の手計算 |
| `run_length` | `properties` | Schlinger, Derenne & Baron (2008) | — | 休止とランの手計算 |
| `scalar_timing` | `properties` | Gibbon (1977) | — | 変動係数の手計算 |
| `stay_switch` | `properties` | Stubbs & Pliskoff (1969) | — | 切替と COD 遵守の手計算 |
| `stimulus_control` | `properties` | Hanson (1959) | — | 抑制比とピークシフトの手計算 |
| `td_learning` | `properties` | Sutton (1988) | — | 割引収益 (閉形式) に収束 |
| `unit_price` | `properties` | Hursh (1980) | `numpy.polyfit` | 単位価格の等価性、弾力性の回復、最小二乗と一致 |
| `variability` | `properties` | Page & Neuringer (1985) | `scipy.stats.entropy` | U = 1 / 0 / 2/3 の閉形式 |
| `within_session` | `properties` | McSweeney, Roll & Cannon (1994) | — | 既知の逆 U を回復 |

各出典の書誌は[分析カタログ](analyses/index.md)と各 module の docstring にあります。
