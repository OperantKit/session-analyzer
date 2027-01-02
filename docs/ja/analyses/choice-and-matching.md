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

### 選好パルス (preference pulse) — `PreferencePulse`

- **テーマ** — 並立スケジュールでは、強化子の直後に、それを生んだ選択肢への選好がしばらく高まる。Davison と Baum (2006) は 20〜30 反応の期間と述べ、Krägeloh ら (2005) は先行研究を引いて、約 20〜25 秒かけて無差別に近づくと述べている。どちらもハトを使った研究。`compute_preference_pulse` はこの局所的な選好を表にし、`preference_pulse_from_records` は OKL v1 の記録から同じ表を作る。
- **式** — `log10(P_k / N_k)`。`P_k` は直前に強化された選択肢への反応数、`N_k` は他方への反応数で、強化子について合計する
- **算出法** — 各強化子の後の反応を、次の強化子を生んだ反応まで (その反応を含めて) 数える。`index="response"` (既定) では `k` は強化子の後の反応の順位 (1, 2, ...) で、反応が 40 未満の順位には値を付けない (Krägeloh et al., 2005)。`index="time"` では `k` は 2 秒の区間 (0, 1, ...) で、反応が 20 未満の区間には値を付けず、片側だけの選好は ±3.5 とする (Boutros et al., 2011)。このモジュールは順位の集計にも ±3.5 を使う。出典は底を書かずに "log" としており、底を 10 とするのはこのモジュールの読み方。`reinforcer_side` を渡すと片側の強化子だけを数えるので、合算すると隠れる側の偏りが見える。
- **順位と時間の選び方** — 比べる出来事の間で最初の反応までの潜時が違うと、2 つの数え方で結論が変わることがある。Boutros ら (2010) は時間を勧めており、とくにその場合に勧めている。発表された選好パルスには両方の数え方がある。Davison と Baum (2002) は 5 秒ごとの時間で数えており、`index="time", bin_sec=5` (`--index time --bin-sec 5`) が同じ幅になる。
- **注意: 強化子の効果が無くても出るパルス** — 同じ選択肢に続けて反応する傾向のある個体では、強化子が何も変えなくてもパルスが出る。強化された反応そのものが P の側にあったため。McLean ら (2014) は、強化の局所的な効果を持たない滞在の模擬からパルスを得た。図は同じことを、何が強化されても反応ごとに確率 .1 で側を切り替える生成データで示す。最初の反応での `log10(P/N)` は log10(.9/.1) = 0.95 に近い。したがって、パルスが出ただけでは強化子の局所的な効果の証拠にならない。
- **対照** — 強化されなかった反応を起点に同じパルスを計算し、差を取る (*残差* のパルス)。その反応を `event_sides` / `event_times` に、強化子の時刻を `stop_times` に渡す。図の対照は、強化されなかった反応のすべてを起点にしている。どの反応を起点に選ぶかは、ここで引いた抄録には書かれていない。Gomes-Ng ら (2017) は、残差のパルスも強化子の効果を正しく表さないことがあると報告し、滞在の分析も行うよう勧めている (`analyze_stay_switch` は平均の滞在を返す)。
- **出力** — `PreferencePulse(index_kind='response', bin_sec=None, min_count=40, n_events=1055, points=(PulsePoint(index=1, n_p=949, n_n=106, log_ratio=0.95), ...))`
- **コマンドライン** — `operantkit-analyze preference-pulse session.okl --max-index 40 --plot pulse.png` は、表を JSON で出力し (下限の反応数に届かない `log_ratio` は `null`)、図を書き出す。`--index time --bin-sec 2` は時間で数え、`--min-count` は下限を変え、`--side 0` は operandum 0 の強化子だけを使う。対照は Python からだけ計算できる。
- **引用**
  - Boutros, N., Elliffe, D., & Davison, M. (2010). Time versus response indices affect conclusions about preference pulses. *Behavioural Processes*, 84(1), 450-454. <https://doi.org/10.1016/j.beproc.2009.11.007> (抄録のみ参照)
  - Boutros, N., Elliffe, D., & Davison, M. (2011). Examining the discriminative and strengthening effects of reinforcers in concurrent schedules. *JEAB*, 96(2), 227-241. <https://doi.org/10.1901/jeab.2011.96-227>
  - Davison, M., & Baum, W. M. (2002). Choice in a variable environment: Effects of blackout duration and extinction between components. *JEAB*, 77(1), 65-89. <https://doi.org/10.1901/jeab.2002.77-65>
  - Davison, M., & Baum, W. M. (2006). Do conditional reinforcers count? *JEAB*, 86(3), 269-283. <https://doi.org/10.1901/jeab.2006.56-05>
  - Gomes-Ng, S., Elliffe, D., & Cowie, S. (2017). How do reinforcers affect choice? Preference pulses after responses and reinforcers. *JEAB*, 108(1), 17-38. <https://doi.org/10.1002/jeab.260> (抄録のみ参照)
  - Krägeloh, C. U., Davison, M., & Elliffe, D. M. (2005). Local preference in concurrent schedules: The effects of reinforcer sequences. *JEAB*, 84(1), 37-64. <https://doi.org/10.1901/jeab.2005.114-04>
  - McLean, A. P., Grace, R. C., Pitts, R. C., & Hughes, C. E. (2014). Preference pulses without reinforcers. *JEAB*, 101(3), 317-336. <https://doi.org/10.1002/jeab.84> (抄録のみ参照)

![強化子の効果を持たない生成データのパルスと、対照を引いた残差](../../assets/figures/preference_pulse.png)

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
