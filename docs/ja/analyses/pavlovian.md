# Pavlovian

[← カタログ目次](index.md) · [English](../../en/analyses/pavlovian.md)

条件刺激関連の指標：CS と目標位置のどちらに接近するか、刺激が条件性
強化子としてどれほど強くなっているか。

---

### `tracking_index` — `TrackingIndex`

- **テーマ** — レバー CS 課題では個体が「sign-tracker」 (CS レバーに接近) と「goal-tracker」 (餌皿に接近) に分かれる。PCA tracking index は response-bias / latency / probability を平均し `[-1, +1]` に正規化。
- **出力** — `TrackingIndex(response_bias=0.42, latency_score=0.35, probability_score=0.28, index=0.35, classification=TrackingType.SIGN_TRACKER)`
- **引用** — Meyer, P. J., et al. (2012). Quantifying individual variation in the propensity to attribute incentive salience to reward cues. *PLoS ONE*, 7(6), e38987. <https://doi.org/10.1371/journal.pone.0038987>

![被験体間の PCA tracking index 分布](../../assets/figures/tracking_index.png)

### 観察反応 — `ObservingMetrics`

- **テーマ** — *observing-response* 手続き (Wyckoff, 1952) では、必須でない応答が後続スケジュール期が強化 (S+) か消去 (S-) かを示す刺激を呈示する。観察反応の rate を弁別刺激の条件性強化子強度の指標とする。Dinsmoor (1983) の主張通り、観察は S+ 呈示によって維持される — `good_news_dominance` は `s_plus_proportion ≥ 0.6` で立つ。0.6 は本 module の既定値で、Wyckoff も Dinsmoor も数値のしきい値を定めていない。
- **出力** — `ObservingMetrics(observing_rate_per_min=12.0, s_plus_proportion=0.67, good_news_dominance=True, observing_count=120, s_plus_productions=80, s_minus_productions=40, observing_duration_sec=600.0)`
- **引用** — Wyckoff, L. B. (1952). The role of observing responses in discrimination learning. *Psychological Review*, 59(6), 431-442. <https://doi.org/10.1037/h0053932> / Dinsmoor, J. A. (1983). Observing and conditioned reinforcement. *Behavioral and Brain Sciences*, 6(4), 693-704. <https://doi.org/10.1017/S0140525X00017969>

![観察総 rate と S+ / S- 産出の内訳](../../assets/figures/observing.png)

### 条件性強化子の強度 — `ConditionedReinforcementStrength`

- **テーマ** — 完全相関条件 (S+ / S- が強化 / 消去を予測) と yoked / 無相関統制条件の間の観察 rate 比として、刺激の条件性強化子機能を定量化。`≥ 2` を経験則として「条件性強化子として獲得された」証拠とみなす (本 module の既定値)。
- **出力** — `ConditionedReinforcementStrength(strength_index=6.0, observing_rate_correlated=12.0, observing_rate_uncorrelated=2.0, is_conditioned_reinforcer=True)`
- **引用** — Dinsmoor, J. A. (1983). Observing and conditioned reinforcement. *Behavioral and Brain Sciences*, 6(4), 693-704. <https://doi.org/10.1017/S0140525X00017969>

### Rescorla-Wagner — `RescorlaWagnerParameters`

- **テーマ** — 単一 CS の試行ごとの連合強度更新: `ΔV_t = α·β·(λ_t - V_t)`。`simulate_rescorla_wagner` は与えたパラメータでトレースを生成、`fit_rescorla_wagner` は観測トレースから合成学習率 `α·β` と漸近値 `λ` を Nelder-Mead で復元する。US の提示から `λ` や `α·β` が決まらないとき (US のある試行が無い、または `initial_v` が 0 で US が最後の試行だけ) は `ValueError` を出す。図は獲得-消去-再獲得を示し、復元パラメータをオーバーレイ。
- **式** — `V_{t+1} = V_t + α·β·(λ_t - V_t)`
- **出力** — `RescorlaWagnerParameters(alpha_beta=0.25, lambda_=0.80, initial_v=0.0, sse=0.001, r_squared=0.999, n_trials=60)`
- **引用** — Rescorla, R. A., & Wagner, A. R. (1972). A theory of Pavlovian conditioning. In *Classical conditioning II* (pp. 64-99). Appleton-Century-Crofts.

![獲得 / 消去 / 再獲得を通じた Rescorla-Wagner トレース](../../assets/figures/rescorla_wagner.png)

### Rescorla-Wagner (複合 CS) — `CompoundTrace`

- **テーマ** — 同じ更新を複数の刺激の複合に当てる。提示された各刺激 `i` は `α_i·β·(λ_t − ΣV)` だけ変わり、和はその試行で提示された刺激についてとる。提示されなかった刺激は変わらない。各試行は `CompoundTrial(stimuli, us, stage)` で、文脈を要素として扱うときは `stimuli` に刺激を 1 つ足す。連合強度は US のラベルごとに別に持つ。US `u` を提示した試行は `u` の系を `lambda_by_us[u]` へ、他の系を 0 へ近づける。漸近値の無い US のラベルは US の無い試行として数える。`beta_nonreinforced` は US の無い試行の `β`。`simulate_rescorla_wagner` は `α = alpha_beta`、`β = 1` の刺激 1 つの場合で、同じトレースを返す。
- **式** — `i ∈ S_t` について `V_i ← V_i + α_i·β·(λ_t − Σ_{j∈S_t} V_j)`
- **出力** — `α = 0.3`、`λ = 1` で `A+` を 40 試行、`AX+` を 10 試行行った後の `trace.final()` ≈ `{"A": 1.0, "X": 0.0}` (阻止 (blocking))
- **引用** — Rescorla, R. A., & Wagner, A. R. (1972). A theory of Pavlovian conditioning. In *Classical conditioning II* (pp. 64-99). Appleton-Century-Crofts.

```python
from session_analyzer.analytics import (
    CompoundRescorlaWagner,
    CompoundTrial,
    simulate_compound_rescorla_wagner,
)

a = CompoundTrial(frozenset({"A"}), "us", stage="pretraining")
ax = CompoundTrial(frozenset({"A", "X"}), "us", stage="compound")
model = CompoundRescorlaWagner({}, alpha_default=0.3, lambda_by_us={"us": 1.0})
trace = simulate_compound_rescorla_wagner([a] * 40 + [ax] * 10, model)
trace.final()  # X は 0 の近くに留まる
```
