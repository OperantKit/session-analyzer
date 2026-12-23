# 時間制御

[← カタログ目次](index.md) · [English](../../en/analyses/temporal.md)

応答時刻の分析：応答がスケジュールの時間構造をどう追従しているか、
セッション内でどう推移するか。

---

### `analyze_peak_rate_function` — `PeakRateFunctionMetrics`

- **テーマ** — peak trial (強化子なし試行) では応答率が上昇し、期待時刻付近で最大になり、再び下降する。Roberts (1981) は、試行をまたいで合算した率関数の頂点時刻を「頂点時刻を中心にした区間での中央値」、頂点の率を「その時刻の率 (最も近い 2 つのビンの中心の間の線形補間)」と定義する。
- **数式** — 最初の中央値 `x` は記録範囲 `[0, T]` で取る。次は `x < T/2` なら `[0, 2x]`、それ以外は `[2x - T, T]` で取り直し、続く 2 つの中央値の差が 0.05 秒以下になるまで繰り返す。原典の通常の範囲は `T = 80` 秒で、ほかの `T` は一般化。試行をまたいで合算した率のための方法で、反応が少ないと中央値が空のビンに落ちることがある。
- **出力** — `PeakRateFunctionMetrics(peak_time=19.53125, peak_rate=0.401, interval_start=0.0, interval_end=39.125, n_medians=4, bin_width=5.0)` (反応数 `[14, 14, 14, 20, 30, 10, 10, 10]` の後に空の 5 秒ビンが 8 つ、各ビンの滞在時間 60 秒のとき)
- **引用** — Roberts, S. (1981). Isolation of an internal clock. *J. Exp. Psychol.: ABP*, 7(3), 242-268. <https://doi.org/10.1037/0097-7403.7.3.242>

### `analyze_peak_trial_lhl` — `PeakTrialLHLMetrics`

- **テーマ** — 1 試行を低・高・低の 3 区間に分け、高い区間の start と stop を返す。合算したビンではなく試行ごとの遷移時刻が得られる。
- **数式** — `t1 (r - r1) + t2 (r2 - r) + t3 (r - r3)` を最大にする。`r` は試行全体の率、`t1..t3` と `r1..r3` は各区間の長さと率。start と stop は反応時刻から選ぶ (この実装の決まりで、文献には書かれていない)。
- **出力** — `PeakTrialLHLMetrics(start_time=4.0, stop_time=6.0, high_rate=2.0, first_low_rate=0.5, second_low_rate=0.25, middle_time=5.0, spread=2.0, n_responses=7, area=5.2)` (10 秒の試行で 1、4、4.5、5、5.5、6、9 秒に反応があるとき)
- **引用** — Balcı, F., & Freestone, D. (2020). The peak interval procedure in rodents: A tool for studying the neurobiological basis of interval timing and its alterations in models of human disease. *Bio-protocol*, 10(17), e3735. <https://doi.org/10.21769/BioProtoc.3735> この文献は方法の出典を Church, R. M., Meck, W. H., & Gibbon, J. (1994). Application of scalar timing theory to individual trials. *J. Exp. Psychol.: ABP*, 20(2), 135-155. <https://doi.org/10.1037/0097-7403.20.2.135> としている。1994 年の論文の本文では確かめていない。

### `peak_procedure_binned` — `PeakTrialBinnedMetrics`

- **テーマ** — 1 試行の中で率が最大のビンと、その半分以上の率を持つ最も外側のビン (start と stop)。Roberts (1981) の頂点時刻ではない。そちらは `analyze_peak_rate_function` が計算する。
- **出力** — `PeakTrialBinnedMetrics(peak_time=4.5, peak_rate=2.0, start_time=1.0, stop_time=10.0, spread=9.0, middle_time=5.5, n_responses=7, bin_width=1.0)` (同じ試行のとき)

![peak-trial レートカーブ + peak / spread マーカ](../../assets/figures/peak_procedure.png)

### `peak_procedure_mle` — `PeakTrialMLEMetrics` (3 状態 MLE、**heavy tier**)

- **テーマ** — 試行を 3 つの Poisson 状態 (低・高・低。低い率は 1 つ、高い率も 1 つ) とみなし、2 つの切り替え時刻 `(s1, s2)` を最尤推定する。Balcı & Freestone (2020) は、尤度を使う方法を上の面積の和とは別の方法として挙げている。同じ試行でも 2 つの方法の時刻は異なることがある。尤度の式はこのパッケージが立てたもの。
- **出力** — `PeakTrialMLEMetrics(start_time=4.0, stop_time=6.0, high_rate=2.5, low_rate=0.25, middle_time=5.0, spread=2.0, n_responses=7, log_likelihood=-5.19)` (同じ試行のとき)
- **引用** — Balcı, F., & Freestone, D. (2020). The peak interval procedure in rodents: A tool for studying the neurobiological basis of interval timing and its alterations in models of human disease. *Bio-protocol*, 10(17), e3735. <https://doi.org/10.21769/BioProtoc.3735>

### セッション内ダイナミクス — `WithinSessionDynamics`

- **テーマ** — セッション内応答率は典型的に逆 U 字を辿る (McSweeney, Roll, & Cannon, 1994)：短い warm-up 上昇、ピーク、飽和による下降。bin 軌道と rise / fall 傾きでこの軌道を要約し、動機減衰と純粋な rate 制御を分離できる。
- **出力** — `WithinSessionDynamics(rates=[0.5, 1.4, 2.1, 2.4, 2.0, 1.5, 1.0, 0.7], peak_bin=3, peak_rate=2.4, rise_slope=0.62, fall_slope=-0.34, bilinear_r_squared=0.96, n_bins=8, n_responses=240)`
- **引用** — McSweeney, F. K., Roll, J. M., & Cannon, C. B. (1994). The generality of within-session patterns of responding. *Animal Learning & Behavior*, 22(3), 252-266. <https://doi.org/10.3758/BF03209833>

![逆 U 字の bin 軌道と peak マーカ](../../assets/figures/within_session.png)

### スカラー時間 — `ScalarTimingResult` / `ScalarPropertyTest`

- **テーマ** — Scalar Expectancy Theory (Gibbon, 1977) は時間弁別課題の応答分布が **scalar property** を満たすことを予測する：標準偏差が平均と比例し、変動係数 (CV) が criterion を超えて一定になる。
- **式** — `CV = σ / μ`; scalar 性は `std(CVs) / mean(CVs) <= tolerance` のとき成立。
- **出力** — `ScalarTimingResult(mean=30.0, std=7.5, coefficient_of_variation=0.25, n=500)`、`ScalarPropertyTest(criteria=(15.0, 30.0, 60.0), cvs=(0.25, 0.25, 0.25), mean_cv=0.25, cv_of_cvs=0.005, is_scalar=True, tolerance=0.20)`
- **引用** — Gibbon, J. (1977). Scalar expectancy theory and Weber's law in animal timing. *Psychological Review*, 84(3), 279-325. <https://doi.org/10.1037/0033-295X.84.3.279>

![criterion で正規化すると分布が重なる (scalar 性)](../../assets/figures/scalar_timing.png)

### Drift-diffusion (EZ-DDM) — `EZDiffusionParameters`

- **テーマ** — 拡散モデルの 3 主パラメータを精度・RT モーメントから閉形式で復元する Wagenmakers et al. (2007) の EZ 近似。フル尤度ベースの DDM が過剰なときに `(Pc, MRT, VRT)` の組から `(v, a, Ter)` を返す。
- **出力** — `EZDiffusionParameters(v=0.20, a=0.12, ter=0.30, s=0.1)`
- **引用** — Wagenmakers, E.-J., van der Maas, H. L. J., & Grasman, R. P. P. P. (2007). An EZ-diffusion model for response time and accuracy. *Psychonomic Bulletin & Review*, 14(1), 3-22. <https://doi.org/10.3758/BF03194023>

![drift に対する Pc と平均 RT、EZ 復元点の注釈付き](../../assets/figures/ez_diffusion.png)

### TD(0) 学習 — `TDLearningTrace`

- **テーマ** — 表形式 TD(0) 価値学習 (Sutton, 1988)。固定された state-reward 軌跡に対して `simulate_td_zero` が `δ_t = r + γ V(s_{t+1}) − V(s_t)`、`V(s_t) ← V(s_t) + α δ_t` を 1 パス実行する。Schultz, Dayan, & Montague (1997) のドーパミン予測誤差説の基盤として使える。
- **出力** — `TDLearningTrace(values=(1.0, 1.0, 0.0), errors=(0.0, 1.0), alpha=1.0, gamma=1.0, n_steps=2)`
- **引用** — Sutton, R. S. (1988). Learning to predict by the methods of temporal differences. *Machine Learning*, 3(1), 9-44. <https://doi.org/10.1007/BF00115009>

![エピソードを通じた V(s_0) と V(s_1) のバックアップ](../../assets/figures/td_learning.png)
