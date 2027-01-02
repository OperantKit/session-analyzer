# session-analyzer

:jp: [日本語版 README](README.ja.md)

**From a session log to the numbers and figures in your paper.** Cumulative records, the matching law, demand curves: the analyses of behavior analysis in one Python library.

<table>
<tr>
<td align="center"><img src="docs/assets/figures/cumulative_record.png" width="250" alt="Cumulative record"><br>Cumulative record</td>
<td align="center"><img src="docs/assets/figures/matching_law.png" width="250" alt="Matching law"><br>Matching law</td>
<td align="center"><img src="docs/assets/figures/demand_curve.png" width="250" alt="Demand curve"><br>Demand curve</td>
</tr>
<tr>
<td align="center"><img src="docs/assets/figures/delay_discounting.png" width="250" alt="Delay discounting"><br>Delay discounting</td>
<td align="center"><img src="docs/assets/figures/generalization_gradient.png" width="250" alt="Generalization gradient"><br>Generalization gradient</td>
<td align="center"><img src="docs/assets/figures/resurgence.png" width="250" alt="Resurgence"><br>Resurgence</td>
</tr>
</table>

<p align="center"><i>Fitting the curves and computing the values is this library's job. The data were made up for the examples. <a href="docs/generate_figures.py">The script that draws them</a></i></p>

- **Give it a log, get a figure.** A cumulative record takes one command and no settings.
- **One function per measure.** Post-reinforcement pauses, or the sensitivity and bias of the generalized matching law: just pass in lists.
- **It tells you what to analyze.** From the schedule expression, it names the analyses that suit the design.
- **You can see where each equation comes from.** A [table](docs/en/reference-values.md) lists the source paper of each analysis and how its results were checked.

```bash
pip install operantkit-session-analyzer
operantkit-analyze plot session.txt -o record.png    # cumulative record
```

Python 3.11 or newer. Import it as `session_analyzer`.

## A list of times becomes a measure

You can start without a log. Copy the times from your spreadsheet, and that is enough.

```python
from session_analyzer.analytics import compute_prps, estimate_matching_parameters

# Post-reinforcement pauses: seconds from each reinforcer to the next response
responses = [4, 5, 6, 7, 8, 15, 16, 17, 18, 19, 29, 30, 31, 32, 33]
print(compute_prps([8, 19, 33], responses))
# [7, 10]

# Generalized matching law: response ratios and reinforcer ratios of four conditions
fit = estimate_matching_parameters([0.36, 0.63, 1.92, 3.35], [0.25, 0.5, 2.0, 4.0])
print(round(fit.sensitivity, 2), round(fit.bias, 2))
# 0.8 0.09
```

## The expression decides which figures to look at

| Schedule | Examples of suggested analyses |
|---|---|
| `Conc(VI 30-s, VI 60-s, COD=2-s)` | Matching law, post-reinforcement pause, distribution of interresponse times |
| `PR 5` | Breakpoint, demand curve |
| `DRL 10-s` | Distribution of interresponse times |

Each suggestion comes with its reason. [Analysis suggestions →](docs/en/suggestions.md)

## Start from your question

| What you want to know | Examples of analyses |
|---|---|
| When did responses come, and in what clusters? | Post-reinforcement pause, interresponse times, bouts, ratio runs |
| Which side was chosen, and how much? | Generalized matching law, time allocation, concurrent chains |
| How much is it worth? | Breakpoint, demand curve, delay and probability discounting |
| How were times and stimuli told apart? | Peak procedure, generalization gradient, signal detection |
| Does the old behavior come back? | Resurgence, renewal, behavioral momentum |
| What was learned about the CS? | Sign- and goal-tracking, Rescorla–Wagner model |
| Did the intervention work? | Level, trend, and overlap in [single-case designs](docs/en/analyses/single-case.md) |
| Can you trust the observers' records? | Interval recording, interobserver agreement |

[The full list, with sources →](docs/en/modules.md) [Equations and figures →](docs/en/analyses/index.md)

## Where the logs come from

| Source | Package |
|---|---|
| A session you are about to run | [operantkit-cli →](https://github.com/OperantKit/operantkit-cli) |
| MED-PC data you already have | [session-recorder →](https://github.com/OperantKit/session-recorder) (installed with this one) |

To watch a session while it runs, use [session-visualizer →](https://github.com/OperantKit/session-visualizer)

The commands `plot`, `diff-plot`, `latency`, and `breakpoint` use only the time a schedule was in effect. Responses during habituation are left out, and a note says how many. [Choosing another part →](docs/en/usage.md#command-line)

## Before you report

- How far an analysis is checked differs. In the table of reference values, `not-retrieved` and `properties` mark the ones not compared with numbers printed in a source. Compare those results with the original paper. [How each analysis is checked →](docs/en/reference-values.md)
- NaN and negative times are not checked in most functions. Remove them first.

## More

- [Reading logs and using the command line](docs/en/usage.md)
- [Notes for AI coding agents](AGENTS.md)

To work on this package, run `pip install -e ".[dev]"` and `pytest` in a clone.

MIT License. See [LICENSE](LICENSE).
