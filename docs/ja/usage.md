# ログの読み方とコマンドの使い方

:gb: [English](../en/usage.md)

## ログから図と当てはめまで

session-recorder で短い FR 5 のセッションを書き、強化後休止 (PRP) を測り、累積記録を描き、一般化マッチング法則を当てはめます。

```python
import math
from pathlib import Path

from session_recorder import OklSink, ReinforcerStartEvent, ResponseEvent, iter_records
from session_analyzer import plot_cumulative_record
from session_analyzer.analytics import analyze_prps, compute_prps, estimate_matching_parameters

# 短い FR 5 の記録：休止、0.5 秒間隔の 5 反応、強化子。
sink = OklSink("fr5.txt")
sink.write_header(session_name="fr5", clock_type="VirtualClock", session_start=0.0)
t, n = 0.0, 0
for pause in (4.0, 6.0, 8.0):
    t += pause
    for k in range(5):
        t += 0.5 if k else 0.0
        n += 1
        sink.emit(ResponseEvent(id=n, timestamp=t))
    sink.emit(ReinforcerStartEvent(id=n // 5, timestamp=t))

records = list(iter_records("fr5.txt"))
responses = [r.timestamp for r in records if r.type == "response"]
reinforcers = [r.timestamp for r in records if r.type == "reinforcer_start"]
print(compute_prps(reinforcers, responses))  # [6.0, 8.0]
print(analyze_prps(compute_prps(reinforcers, responses)).mean)  # 7.0

plot_cumulative_record(Path("fr5.txt"), Path("fr5.png"))

# 並立 VI VI の 4 条件に一般化マッチング法則を当てはめる
# （a = 0.8、log b = 0.1 から作った説明用の比）:
r_ratios = [0.25, 0.5, 2.0, 4.0]
b_ratios = [math.exp(0.8 * math.log(r) + 0.1) for r in r_ratios]
fit = estimate_matching_parameters(b_ratios, r_ratios)
print(round(fit.sensitivity, 3), round(fit.bias, 3), round(fit.r_squared, 3))  # 0.8 0.1 1.0
```

1 回目と 2 回目の強化子の後の休止は 6 秒と 8 秒です。一般化マッチング法則の当てはめ (Baum, 1974) は、比を作ったときの感度 (a = 0.8) と偏好 (log b = 0.1) を復元します。実際の研究では、ログは [session-runner](https://github.com/OperantKit/session-runner) や [operantkit-cli](https://github.com/OperantKit/operantkit-cli) で走らせたセッションから得られ、マッチングの比はそうしたログを複数集めて求めます。

## ログから読むもの

ログは session-recorder が書く OKL v1 のファイルです (形式の仕様は [OperantKitLog](https://github.com/OperantKit/OperantKitLog) にあります)。session-analyzer は `session_recorder` (`iter_records`、`read_log`) を通して読み、各レコードの `.timestamp` (セッション開始からの秒)・`.type`・`.args` を使います。正典の出来事の種類のうち使うのは `response` と `reinforcer_start` です。累積記録の図と下のコマンドは、セッションを馴化と区別するために `state_change` と `phase_enter` / `phase_exit` も読みます。フェイズが必要な分析 (たとえばリニューアル) も同じです。それ以外の種類は無視します。

## コマンドライン

```
operantkit-analyze plot session.txt --output cumulative_record.png
operantkit-analyze diff-plot session.txt --irt-threshold 5.0 -o drl.png
operantkit-analyze latency session.txt --reference-type reinforcer_start
operantkit-analyze breakpoint session.txt --pause-threshold 300
operantkit-analyze discounting delays_values.csv --amount 100 --model hyperbolic
operantkit-analyze probability-discounting probabilities_values.csv --amount 100
operantkit-analyze demand prices_consumption.csv --k 3.0
operantkit-analyze single-case cases.csv --plot cases.png
operantkit-analyze clock-drift session.txt --threshold-ppm 150
```

分析のサブコマンドは JSON を出力します。ただし `clock-drift` は表を出力し、ずれが `--threshold-ppm` を超えたときは警告の行も出力します。CSV の入力には、`delay,value` (`discounting`)、`probability,value` (`probability-discounting`、確率は 0 と 1 の間の割合)、`price,consumption` (`demand`)、または `phase,value` と省略可能な `case` (`single-case`、行はセッションの順) の列が必要です。オプションは `operantkit-analyze <サブコマンド> --help` で確認できます。使えないファイル (数でない値を含む CSV、OKL でないファイル、`plot`・`diff-plot` に渡した反応の無いログ) は、標準エラーに 1 行で示します。終了コードは、ファイルの内容の誤りなら 1、ファイルを開けないときとオプションの誤りなら 2 です。

`plot`・`diff-plot`・`latency`・`breakpoint` は、スケジュールが効いている時間だけを使います。`RUNNING` への `state_change` から、`FINISHED` か `IDLE` への `state_change` までです。馴化やセッション後の期間の反応は除き、その数を標準エラー出力に 1 行で知らせます。図の時間の 0 はこの区間の始まりで、`breakpoint` の最後の休止は区間の終わりまでで測ります。ログの別の部分は、次の 2 つのオプションで選びます。

```
operantkit-analyze latency session.txt --phase habituation
operantkit-analyze plot session.txt --whole-log
```

`--phase LABEL` は、スケジュールが効いているかどうかによらず、そのラベルのフェイズを使います。`--whole-log` は最初のレコードから最後のレコードまでの全部を使います。上の `fr5.txt` のように `state_change` の行が無いログは、スケジュールがいつ効いていたかを示さないので、全体を使います。1 つのログでスケジュールが複数回動いたとき、または同じラベルが複数回あるときは、図は区間の端と端をつないで描き、`latency` は区間ごとに測った潜時をまとめ、`breakpoint` は区間ごとの結果を `sections` のリストで返します。潜時や反応間時間を、ある区間から次の区間にまたがって測ることはありません。Python では、`plot_cumulative_record` と `plot_irt_coded_cumulative_record` の既定も同じで、`phase=` と `whole_log=` を渡せます。`session_analyzer.analytics` の関数は時刻のリストを受け取るので、先に `session_recorder.schedule_sections` で時刻を選んでください。

## 参考文献

- Baum, W. M. (1974). On two types of deviation from the matching law: bias and undermatching. *Journal of the Experimental Analysis of Behavior*, 22(1), 231-242. https://doi.org/10.1901/jeab.1974.22-231
