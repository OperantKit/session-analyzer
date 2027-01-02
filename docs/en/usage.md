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

Logs are OKL v1 files written by session-recorder (the format is specified in [OperantKitLog](https://github.com/OperantKit/OperantKitLog)). session-analyzer reads them through `session_recorder` (`iter_records`, `read_log`) and uses each record's `.timestamp` (seconds since session start), `.type`, and `.args`. Of the canonical event types it uses `response` and `reinforcer_start`; the cumulative-record plots and the commands below also read `state_change` and `phase_enter` / `phase_exit` to tell the session from habituation, and so do analyses that need phases (for example renewal). Other types are ignored.

## Command line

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

The analysis subcommands print JSON, except `clock-drift`, which prints a table and a warning when the drift is beyond `--threshold-ppm`. CSV inputs need the columns `delay,value` (`discounting`), `probability,value` (`probability-discounting`, probabilities as proportions between 0 and 1), `price,consumption` (`demand`), or `phase,value` with an optional `case` column (`single-case`, rows in session order). `operantkit-analyze <subcommand> --help` lists the options. A file that cannot be used (a value that is not a number, a file that is not an OKL log, a log without responses given to `plot` or `diff-plot`) is reported on one line on standard error. The exit status is 1 when its content is the problem, and 2 when a file cannot be opened or an option is wrong.

`plot`, `diff-plot`, `latency`, and `breakpoint` use only the time a schedule was in effect: from the `state_change` to `RUNNING` to the one to `FINISHED` or `IDLE`. Responses of a habituation or post-session period are left out, and a note on stderr says how many. Time 0 of the plots is the start of that stretch, and the terminal pause of `breakpoint` is measured to its end. Two options choose another part of the log:

```
operantkit-analyze latency session.txt --phase habituation
operantkit-analyze plot session.txt --whole-log
```

`--phase LABEL` uses the phase with that label, whether or not a schedule was in effect; `--whole-log` uses everything from the first record to the last. A log without `state_change` lines, like `fr5.txt` above, does not say when a schedule was in effect and is used whole. If a schedule ran several times in one log, or a label occurs several times, the plots draw the stretches end to end, `latency` pools the latencies measured within each, and `breakpoint` reports each one in a list under `sections`. No latency or inter-response time is taken from one stretch into the next. In Python, `plot_cumulative_record` and `plot_irt_coded_cumulative_record` have the same default and take `phase=` and `whole_log=`; the functions in `session_analyzer.analytics` take lists of times, so select the times first with `session_recorder.schedule_sections`.

## Reference

- Baum, W. M. (1974). On two types of deviation from the matching law: bias and undermatching. *Journal of the Experimental Analysis of Behavior*, 22(1), 231-242. https://doi.org/10.1901/jeab.1974.22-231
