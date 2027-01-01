# 選択・マッチング

[← カタログ目次](index.md) · [English](../../en/analyses/choice-and-matching.md)

同時利用可能な 2 つ以上の選択肢間で応答 (または時間) がどう配分される
かを扱う分析群。

---

### `matching_law` — `MatchingParameters` (一般化マッチング法則)

- **テーマ** — 並立スケジュールでは応答配分が強化配分に比例する。一般化マッチング法則は厳密マッチングを感度 `a` と bias `log b` で緩める。実証的に `a < 1` (undermatching) が最頻。
- **式** — `log(B1/B2) = a · log(R1/R2) + log b` (Baum, 1974)。自然対数。論文は多くが `log10 b` (= `bias / ln 10`) で報告する
- **出力** — `MatchingParameters(sensitivity=0.84, bias=0.02, r_squared=0.97, n=6)`
- **引用** — Baum, W. M. (1974). On two types of deviation from the matching law. *JEAB*, 22(1), 231-242. <https://doi.org/10.1901/jeab.1974.22-231>

![一般化マッチング法則の log-log fit](../../assets/figures/matching_law.png)

### 単一選択肢マッチング — `SingleAlternativeMatchingParameters`

- **テーマ** — Herrnstein (1970) は単一 VI 上でも応答率 `B` が強化率 `R` の双曲線関数であることを示した。`k` は漸近応答率、`R_e` は外因性強化率。薬理研究では `k` を有効性指標として用いる。
- **式** — `B = k · R / (R + R_e)`
- **出力** — `SingleAlternativeMatchingParameters(k=82.3, r_e=24.1, r_squared=0.93, n=8)`
- **引用** — Herrnstein, R. J. (1970). On the law of effect. *JEAB*, 13(2), 243-266. <https://doi.org/10.1901/jeab.1970.13-243>

![Herrnstein 双曲線 fit](../../assets/figures/single_alternative_matching.png)

### 時間配分マッチング — `TimeMatchingParameters`

- **テーマ** — マッチング法則は応答数だけでなく **滞在時間** にも適用できる。応答トポグラフィーが選択肢ごとに異なる場合や応答が連続的な場合、時間配分のほうが選好の感度が高い。
- **式** — `log(T1 / T2) = a · log(R1 / R2) + log b` (Baum & Rachlin, 1969)。`matching_law` と同じく自然対数 (`log10 b` = `bias / ln 10`)
- **出力** — `TimeMatchingParameters(sensitivity=0.79, bias=0.05, r_squared=0.95, n=6)`
- **引用** — Baum, W. M., & Rachlin, H. C. (1969). Choice as time allocation. *JEAB*, 12(6), 861-874. <https://doi.org/10.1901/jeab.1969.12-861>

![時間配分マッチングの log-log fit](../../assets/figures/time_matching.png)

### `choice_allocation` — `ChoiceAllocation` / `ExclusiveChoiceResult`

- **テーマ** — operandum ごとの素の応答比率。マッチング法則をフィットする前のベースライン。配分が片側に潰れる「排他的選択」の検出にも使える (訓練不足・選好飽和の典型)。
- **出力** — `ChoiceAllocation(proportions=(0.62, 0.38), counts=(248, 152), total=400)`、`ExclusiveChoiceResult(is_exclusive=False, dominant_operandum=None, dominant_proportion=None, threshold=0.95)`
- **引用** — Catania, A. C. (1966). Concurrent operants. In W. K. Honig (Ed.), *Operant behavior: Areas of research and application* (pp. 213-270). Appleton-Century-Crofts.

![2-operandum 配分の棒グラフ](../../assets/figures/choice_allocation.png)

### Concurrent-chains 予測 — `ConcurrentChainsPrediction`

- **テーマ** — 並立連鎖スケジュールでは terminal-link の価値が双曲割引され、initial-link 効果と加算される。Mazur (2001) は terminal-link の遅延・強化子量を選好予測に変換する単一 `k` を与える。
- **式** — `V = A / (1 + k · D)`; predicted `P(left) = V_L / (V_L + V_R)`
- **出力** — `ConcurrentChainsPrediction(v_left=0.12, v_right=0.07, predicted_proportion_left=0.63, observed_proportion_left=0.58, deviation=-0.05, k=0.05)`
- **引用** — Mazur, J. E. (2001). Hyperbolic value addition and general models of animal choice. *Psychological Review*, 108(1), 96-112. <https://doi.org/10.1037/0033-295X.108.1.96>

![観測値と Mazur 予測の initial-link 配分比較](../../assets/figures/concurrent_chains.png)

### 遅延低減 — `DelayReductionPrediction`

- **テーマ** — 同じ選択を、スケジュールの値だけから予測する。終環の選好は、その開始によって強化までの期待時間がどれだけ縮むかに比例する。初環を長くすると予測は無差別に近づく。終環だけを比べる式では、この変化は出ない。
- **式** — 予測値 `P(left) = (T - t_L) / ((T - t_L) + (T - t_R))`。左の項だけが正なら 1、右の項だけが正なら 0。`t_L` と `t_R` は各終環の開始から強化子までの期待時間、`T` は初環の開始からの期待時間で、設定した間隔から計算する。
- **入力** — 4 つの環の平均間隔と、初環の間だけの反応数。
- **出力** — 初環 VI 120 秒、終環 VI 30 秒と VI 90 秒、反応 70 と 30 のとき `DelayReductionPrediction(time_to_reinforcement=120.0, reduction_left=90.0, reduction_right=30.0, predicted_proportion_left=0.75, observed_proportion_left=0.7, deviation=-0.05)`
- **限界** — 終環が等しければ、初環の値によらず 0.5 を予測する。キーごとの強化率でこれを補う Squires and Fantino (1971) の式 3 は実装していない。
- **引用**
  - Fantino, E. (1969). Choice and rate of reinforcement. *JEAB*, 12(5), 723-730. <https://doi.org/10.1901/jeab.1969.12-723>
  - Squires, N., & Fantino, E. (1971). A model for choice in simple concurrent and concurrent-chains schedules. *JEAB*, 15(1), 27-38. <https://doi.org/10.1901/jeab.1971.15-27>

![等しい初環を長くしたときの、VI 30 秒の終環の選択の予測値](../../assets/figures/delay_reduction.png)

### Stay-switch & COD — `StaySwitchMetrics` / `CODComplianceResult`

- **テーマ** — 並立スケジュールにおける changeover 行動。`analyze_stay_switch` は side ラベル付きの応答列を stay bout に分解し、changeover 数・平均 stay 長・分あたり changeover 率を返す。`check_cod_compliance` は事前指定 COD 窓を尊重した強化子の比率を返す。
- **出力** — `StaySwitchMetrics(n_changeovers=24, n_stays=25, mean_stay_responses=4.0, mean_stay_duration_sec=1.5, changeover_rate_per_min=12.4, ...)`、`CODComplianceResult(cod_sec=2.0, n_reinforcers=18, n_compliant=14, compliance_rate=0.78)`
- **引用** — Stubbs, D. A., & Pliskoff, S. S. (1969). Concurrent responding with fixed relative rate of reinforcement. *JEAB*, 12(6), 887-895. <https://doi.org/10.1901/jeab.1969.12-887>

![代替を交互する累積記録上の stay 区間可視化](../../assets/figures/stay_switch.png)

### 逆転学習 — `ReversalMetrics` / `WinStayLoseShift`

- **テーマ** — 逆転の手続きでは、強化の確率が高い選択肢がセッションの中で入れ替わる (例: その選択肢を 8 回続けて選んだあと)。入力は 1 試行に 1 つで、選択 (無反応は `None`)、強化されたか、確率が高いのはどちらの選択肢だったか。確率が高い側の選択を、強化されたかどうかによらず正答とする。
- **誤りと逆転の数** — `analyze_reversals(choices, richer_sides)`。保続の誤りは、逆転のあと最初の正答までの誤り。再獲得の誤りは、その相の残りの誤り (Eimas, 1967 の区分を紹介した Beale, 1970; Dalton et al., 2016)。逆転で終わった相の `n_errors` は、基準までの誤りの数にあたる。率は `100 · 逆転の数 / (試行数 − 無反応の数)` (Dalton et al., 2016)。
- **win-stay と lose-shift** — `analyze_win_stay_lose_shift(choices, reinforced)`。win-stay = 強化された選択のうち次も同じ選択だった数 / 強化された選択の数。lose-shift = 強化されなかった選択のうち次に別の選択をした数 / 強化されなかった選択の数 (Bari et al., 2010)。`previous_choice="correct"` か `"incorrect"` で、対の 1 試行目を正答か誤答に限る (Dalton et al., 2016 の分け方)。`richer_sides` が要る。
- **出典から決まらない点** — 次の試行が無反応のときと、2 つの試行の間に逆転があるときの扱いは、論文に書かれていない。既定では、定義の文のとおり、どちらも分母に残す。`no_next_choice="drop"` は次の選択が無い選択を除き、`"skip"` は無反応を飛ばして次の選択と比べる。`across_reversals=False` は逆転をまたぐ対を除く。使った設定を結果と一緒に報告する。
- **最後の試行** — 逆転は `richer_sides` が次の試行で変わることとして数える。最後の試行のあとに起きるはずだった逆転は数えない。
- **出力** — `ReversalMetrics(n_trials=14, n_omissions=2, n_reversals=2, reversals_per_100_trials=16.67, phases=(..., ReversalPhase(richer_side="R", first_trial=4, completed=True, n_correct=3, n_errors=3, n_omissions=1, perseverative_errors=2, reacquisition_errors=1), ...))` と `WinStayLoseShift(win_stay=0.714, lose_shift=0.4, n_win=7, n_win_stay=5, n_lose=5, n_lose_shift=2)`
- **引用** — Bari, A., Theobald, D. E., Caprioli, D., Mar, A. C., Aidoo-Micah, A., Dalley, J. W., & Robbins, T. W. (2010). Serotonin modulates sensitivity to reward and negative feedback in a probabilistic reversal learning task in rats. *Neuropsychopharmacology*, 35(6), 1290-1301. <https://doi.org/10.1038/npp.2009.233> / Beale, I. L. (1970). The effects of amount of training per reversal on successive reversals of a color discrimination. *Journal of the Experimental Analysis of Behavior*, 14(3), 345-352. <https://doi.org/10.1901/jeab.1970.14-345> / Dalton, G. L., Wang, N. Y., Phillips, A. G., & Floresco, S. B. (2016). Multifaceted contributions by different regions of the orbitofrontal and medial prefrontal cortex to probabilistic reversal learning. *Journal of Neuroscience*, 36(6), 1996-2006. <https://doi.org/10.1523/JNEUROSCI.3366-15.2016> / Verharen, J. P. H., den Ouden, H. E. M., Adan, R. A. H., & Vanderschuren, L. J. M. J. (2020). Modulation of value-based decision making behavior by subregions of the rat prefrontal cortex. *Psychopharmacology*, 237(5), 1267-1280. <https://doi.org/10.1007/s00213-020-05454-7>

### 階層 GML — `HierarchicalGMLFit`

- **テーマ** — 複数被験体の GML を経験ベイズ random-effects で同時推定。各被験体の `(a_i, b_i)` を `N(μ_a, τ_a²) × N(μ_b, τ_b²)` から引く階層モデルを仮定し、被験体内 Gaussian を解析的に積分消去して得た周辺尤度を Nelder-Mead で最大化 (最尤法。REML ではない)。グループ平均の Wald 95% CI は推定値での GLS の標準誤差から出す。推定値・対数尤度・標準誤差は statsmodels の `MixedLM` (ランダム切片と独立なランダム傾き、`reml=False`) と一致する。
- **出力** — `HierarchicalGMLFit(mu_sensitivity=0.85, sd_sensitivity=0.10, mu_bias=0.02, sd_bias=0.06, sigma_obs=0.05, sensitivity_ci=(0.78, 0.92), bias_ci=(-0.02, 0.06), n_subjects=8, n_observations=64, log_likelihood=...)`
- **引用** — Gelman, A., & Hill, J. (2007). *Data analysis using regression and multilevel/hierarchical models*. Cambridge University Press.

![被験体ごとの線とグループレベル fit のオーバーレイ](../../assets/figures/hierarchical_gml.png)

### Killeen MPR — `KilleenLawParameters`

- **テーマ** — Killeen (1994) は Herrnstein 双曲線に *coupling* パラメータ `δ` (response unit time) を加えた `B = (k a R) / (a R δ + 1)`。`R → ∞` での漸近応答率は `k / δ`。`(a, k, δ)` は `(R, B)` データだけでは識別不能なため、`δ` は外部入力 (典型的には観測 IRT の最小値) として与える必要がある。
- **式** — `B = (k · a · R) / (a · R · δ + 1)`
- **出力** — `KilleenLawParameters(k=2.0, a=0.5, delta=0.02, r_squared=0.99, n=7)`
- **引用** — Killeen, P. R. (1994). Mathematical principles of reinforcement. *Behavioral and Brain Sciences*, 17(1), 105-135. <https://doi.org/10.1017/S0140525X00033628>

![Killeen MPR の semilog fit と k/δ 漸近線](../../assets/figures/killeen_law.png)
