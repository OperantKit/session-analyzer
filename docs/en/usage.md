# Reading logs and using the command line

:jp: [日本語版](../ja/usage.md)

## From a log to a figure and a fit

Write a short FR 5 session with session-recorder, measure the post-reinforcement pauses (PRP), draw the cumulative record, and fit the generalized matching law:

```python
import math
from pathlib import Path

from session_recorder import OklSink, ReinforcerStartEvent, ResponseEvent, iter_records
from session_analyzer import plot_cumulative_record
from session_analyzer.analytics import analyze_prps, compute_prps, estimate_matching_parameters

# A short FR 5 log: a pause, a run of five responses 0.5 s apart, a reinforcer.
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

# Generalized matching law over four concurrent VI VI conditions
# (illustrative ratios generated with a = 0.8, log b = 0.1):
r_ratios = [0.25, 0.5, 2.0, 4.0]
b_ratios = [math.exp(0.8 * math.log(r) + 0.1) for r in r_ratios]
fit = estimate_matching_parameters(b_ratios, r_ratios)
print(round(fit.sensitivity, 3), round(fit.bias, 3), round(fit.r_squared, 3))  # 0.8 0.1 1.0
```

The pauses after the first and second reinforcers are 6 s and 8 s, and the generalized matching law fit (Baum, 1974) recovers the sensitivity (a = 0.8) and bias (log b = 0.1) the ratios were made with. In a real study the log comes from a session run with [session-runner](https://github.com/OperantKit/session-runner) or [operantkit-cli](https://github.com/OperantKit/operantkit-cli), and the matching ratios come from several such logs.

## What is read from a log

Logs are OKL v1 files written by session-recorder (the format is specified in [OperantKitLog](https://github.com/OperantKit/OperantKitLog)). session-analyzer reads them through `session_recorder.iter_records` and uses each record's `.timestamp` (seconds since session start), `.type`, and `.args`. Of the canonical event types it uses `response` and `reinforcer_start`; analyses that need phases (for example renewal) also read `phase_enter` / `phase_exit`. Other types are ignored.

## Command line

```
session-analyzer plot session.txt --output cumulative_record.png
session-analyzer diff-plot session.txt --irt-threshold 5.0 -o drl.png
session-analyzer latency session.txt --reference-type reinforcer_start
session-analyzer breakpoint session.txt --pause-threshold 300
session-analyzer discounting delays_values.csv --amount 100 --model hyperbolic
session-analyzer probability-discounting probabilities_values.csv --amount 100
session-analyzer demand prices_consumption.csv --k 3.0
session-analyzer single-case cases.csv --plot cases.png
session-analyzer clock-drift session.txt --threshold-ppm 150
```

The analysis subcommands print JSON, except `clock-drift`, which prints a table and a warning when the drift is beyond `--threshold-ppm`. CSV inputs need the columns `delay,value` (`discounting`), `probability,value` (`probability-discounting`, probabilities as proportions between 0 and 1), `price,consumption` (`demand`), or `phase,value` with an optional `case` column (`single-case`, rows in session order). `session-analyzer <subcommand> --help` lists the options. A file that cannot be used (a value that is not a number, a file that is not an OKL log, a log without responses given to `plot` or `diff-plot`) is reported on one line on standard error. The exit status is 1 when its content is the problem, and 2 when a file cannot be opened or an option is wrong.

## Reference

- Baum, W. M. (1974). On two types of deviation from the matching law: bias and undermatching. *Journal of the Experimental Analysis of Behavior*, 22(1), 231-242. https://doi.org/10.1901/jeab.1974.22-231
