"""Session-analyzer CLI.

Subcommands:

- ``plot``        — cumulative record from an OKL v1 session log
- ``diff-plot``   — IRT-coded cumulative record for DRL/DRO
- ``latency``     — response-latency summary from an OKL v1 log
- ``breakpoint``  — PR breakpoint detection from an OKL v1 log
- ``discounting`` — fit Mazur/Rachlin discounting from a CSV
- ``probability-discounting`` — fit the hyperbola of Rachlin et al. (1991) in
  odds against from a CSV of (probability, value)
- ``demand``      — fit exponential demand curve from a CSV
- ``clock-drift`` — apparatus clock against session time, as a table, with a
  warning when the drift is beyond a threshold
- ``single-case`` — visual-analysis aids, non-overlap indices and the graph
  of a single-case design from a CSV of (case, phase, value)
- ``preference-pulse`` — log response ratio by response position or time since
  the last reinforcer, from an OKL v1 log of a concurrent schedule

``plot``, ``diff-plot``, ``latency`` and ``breakpoint`` use the time a
schedule was in effect; ``--phase`` and ``--whole-log`` choose another part.

Implemented with ``argparse`` to keep install-time dependencies minimal
(no Typer / Click).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import warnings
from collections.abc import Callable, Iterable
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from session_recorder import EVENT_TYPE_RESPONSE, ParsedRecord, iter_records

from session_analyzer._log_sections import LogSection, PhaseSelectionError, select_sections

# Default of ``clock-drift --threshold-ppm``. The value is the one at which
# ibllib (International Brain Laboratory) logs a warning, for the drift between
# a Bpod and an FPGA (``BPOD_FPGA_DRIFT_THRESHOLD_PPM`` in
# ``ibllib/io/extractors/ephys_fpga.py``). It was not derived for an apparatus
# clock against a host clock.
_DEFAULT_DRIFT_THRESHOLD_PPM = 150.0


def _to_dict(record: ParsedRecord) -> dict[str, Any]:
    """Flatten a :class:`ParsedRecord` into the dict shape expected by
    legacy callers (``{"type", "timestamp", **fields}``)."""
    return {"type": record.type, "timestamp": record.timestamp, **record.args}


def _require_file(path: Path) -> None:
    """Exit with status 2 and one line on stderr when ``path`` does not exist."""
    if not path.exists():
        print(f"error: {path}: no such file", file=sys.stderr)
        raise SystemExit(2)


def _content_error(path: Path, message: str) -> SystemExit:
    """Report unusable content of ``path`` on one line; return the exit to raise."""
    print(f"error: {path}: {' '.join(message.splitlines())}", file=sys.stderr)
    return SystemExit(1)


def _read_log(log_path: Path) -> list[dict[str, Any]]:
    """Read every body record as a flat dict.

    Delegates to :func:`session_recorder.iter_records` so the format
    contract is owned by ``session-recorder``.
    """
    _require_file(log_path)
    return [_to_dict(r) for r in iter_records(log_path, on_unknown="warn")]


def _count_responses(records: Iterable[ParsedRecord]) -> int:
    return sum(r.type == EVENT_TYPE_RESPONSE for r in records)


def _select_sections(args: argparse.Namespace) -> list[LogSection]:
    """Return the sections of the log chosen by ``--phase`` / ``--whole-log``.

    A log or phase that is not there exits with status 2 and one line on
    stderr. Responses that the default leaves out are counted in a note on
    stderr.
    """
    log_path: Path = args.log_path
    _require_file(log_path)
    try:
        sections = select_sections(log_path, phase=args.phase, whole_log=args.whole_log)
    except PhaseSelectionError as exc:
        print(f"error: {log_path}: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
    if args.phase is None and not args.whole_log:
        total = _count_responses(iter_records(log_path, on_unknown="skip"))
        left_out = total - sum(_count_responses(s.records) for s in sections)
        if left_out > 0:
            print(
                f"note: {log_path}: {left_out} of {total} responses were made while no "
                "schedule was in effect and are not used (--phase LABEL or --whole-log "
                "includes them)",
                file=sys.stderr,
            )
    return sections


def _require_responses(args: argparse.Namespace) -> None:
    """Exit with status 1 when the chosen sections have no response, so no figure can be drawn.

    The plot functions return without a figure then, and an output file
    left by an earlier run makes its existence useless as a check.
    """
    # The plot function reads the log again and gives the reader's warnings.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sections = _select_sections(args)
    if any(_count_responses(s.records) for s in sections):
        return
    records = list(iter_records(args.log_path, on_unknown="skip"))
    if not records:
        missing = "no events in the log"
    elif args.phase is not None:
        missing = f"no responses in phase {args.phase!r}"
    elif _count_responses(records):
        missing = "no responses while a schedule was in effect"
    else:
        missing = "no responses in the log"
    raise _content_error(args.log_path, f"{missing}; {args.output} was not written")


def _finite_cell(row: dict[str, Any], column: str, line_num: int) -> float:
    raw = (row[column] or "").strip()
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"line {line_num}: {column} {raw!r} is not a number") from None
    if not math.isfinite(value):
        raise ValueError(f"line {line_num}: {column} {raw!r} is not finite")
    return value


def _read_two_column_csv(
    csv_path: Path, col_a: str, col_b: str
) -> tuple[list[float], list[float]]:
    _require_file(csv_path)
    a: list[float] = []
    b: list[float] = []
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or col_a not in reader.fieldnames or col_b not in reader.fieldnames:
            raise SystemExit(
                f"CSV must contain columns '{col_a}' and '{col_b}' "
                f"(found: {reader.fieldnames})"
            )
        for row in reader:
            a.append(_finite_cell(row, col_a, reader.line_num))
            b.append(_finite_cell(row, col_b, reader.line_num))
    return a, b


def _emit_json(obj: Any) -> str:
    if is_dataclass(obj):
        return json.dumps(asdict(obj), indent=2, default=str)
    return json.dumps(obj, indent=2, default=str)


def _threshold_ppm(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not (math.isfinite(value) and value >= 0.0):
        raise argparse.ArgumentTypeError(f"{raw!r} is not a finite number of at least 0")
    return value


def _positive_number(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not value > 0.0:
        raise argparse.ArgumentTypeError(f"{raw!r} is not a number above 0")
    return value


def _amount(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not (math.isfinite(value) and value > 0.0):
        raise argparse.ArgumentTypeError(f"{raw!r} is not a finite number above 0")
    return value


def _int_at_least(minimum: int) -> Callable[[str], int]:
    def parse(raw: str) -> int:
        try:
            value = int(raw)
        except ValueError:
            value = minimum - 1
        if value < minimum:
            raise argparse.ArgumentTypeError(f"{raw!r} is not an integer of at least {minimum}")
        return value

    return parse


def _add_section_options(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--phase",
        metavar="LABEL",
        default=None,
        help="Use the phase with this label instead of the time a schedule was in effect.",
    )
    group.add_argument(
        "--whole-log",
        action="store_true",
        help="Use the whole log, including habituation and post-session periods.",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="operantkit-analyze",
        description="Visualize and analyze session-recorder OKL v1 logs.",
        epilog="A file that cannot be used is reported on one line on standard error. "
        "The exit status is 1 when its content is the problem, and 2 when a "
        "file cannot be opened or an option is wrong.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    plot_p = subparsers.add_parser(
        "plot",
        help="Plot a cumulative record from a session log.",
    )
    plot_p.add_argument("log_path", type=Path)
    _add_section_options(plot_p)
    plot_p.add_argument(
        "--output", "-o", type=Path, default=Path("cumulative_record.png")
    )

    diff_p = subparsers.add_parser(
        "diff-plot",
        help="Plot an IRT-coded cumulative record (DRL / DRO).",
    )
    diff_p.add_argument("log_path", type=Path)
    _add_section_options(diff_p)
    diff_p.add_argument("--output", "-o", type=Path, default=Path("irt_coded.png"))
    diff_p.add_argument(
        "--irt-threshold",
        type=_positive_number,
        required=True,
        help="IRT threshold in seconds; responses below are flagged as short.",
    )

    lat_p = subparsers.add_parser(
        "latency",
        help="Compute response-latency summary from a session log.",
    )
    lat_p.add_argument("log_path", type=Path)
    _add_section_options(lat_p)
    lat_p.add_argument(
        "--reference-type",
        default="reinforcer_start",
        help="Event type used as latency reference (default: reinforcer_start).",
    )
    lat_p.add_argument(
        "--response-type",
        default="response",
        help="Event type treated as a response (default: response).",
    )
    lat_p.add_argument(
        "--max-latency",
        type=float,
        default=None,
        help="Optional upper cutoff in seconds.",
    )

    bp_p = subparsers.add_parser(
        "breakpoint",
        help="Detect progressive-ratio breakpoint from a session log.",
    )
    bp_p.add_argument("log_path", type=Path)
    _add_section_options(bp_p)
    bp_p.add_argument(
        "--pause-threshold",
        type=_positive_number,
        default=300.0,
        help="Pause threshold in seconds (default 300, the 5-min period of Rickard et al., 2009).",
    )
    bp_p.add_argument(
        "--completion-type",
        default="reinforcer_start",
        help="Event type that marks a completed ratio (default: reinforcer_start).",
    )
    bp_p.add_argument(
        "--ratio-field",
        default="ratio",
        help="JSON field on the completion event carrying the ratio value (default: ratio).",
    )

    disc_p = subparsers.add_parser(
        "discounting",
        help="Fit a delay-discounting model from a CSV of (delay, value).",
    )
    disc_p.add_argument("csv_path", type=Path)
    disc_p.add_argument("--amount", type=_positive_number, required=True)
    disc_p.add_argument(
        "--model",
        choices=["hyperbolic", "hyperboloid"],
        default="hyperbolic",
    )

    prob_p = subparsers.add_parser(
        "probability-discounting",
        help="Fit probability discounting from a CSV of (probability, value).",
        description="Fit v = V / (1 + h * theta), theta = (1 / p) - 1 (Rachlin, Raineri, & "
        "Cross, 1991, Equation 5), to indifference points. Probabilities are proportions "
        "strictly between 0 and 1.",
    )
    prob_p.add_argument("csv_path", type=Path)
    prob_p.add_argument(
        "--amount", type=_amount, required=True, help="Amount V of the probabilistic reinforcer."
    )

    dem_p = subparsers.add_parser(
        "demand",
        help="Fit an exponential demand curve from a CSV of (price, consumption).",
    )
    dem_p.add_argument("csv_path", type=Path)
    dem_p.add_argument(
        "--k",
        type=_positive_number,
        default=None,
        help="Fix the k span parameter; omit to estimate jointly.",
    )

    cd_p = subparsers.add_parser(
        "clock-drift",
        help="Tabulate the apparatus clock against session time from a session log.",
        description="Summarize device_time - timestamp over the responses of an OKL v1 "
        "log and fit its linear drift, separately for each run of the apparatus clock when "
        "it went back during the session. The difference contains every delay between the "
        "apparatus and the host, so in a short session the drift can be beyond the "
        "threshold without the clocks being so far apart.",
    )
    cd_p.add_argument("log_path", type=Path)
    cd_p.add_argument(
        "--threshold-ppm",
        type=_threshold_ppm,
        default=_DEFAULT_DRIFT_THRESHOLD_PPM,
        help="Warn when the drift, fast or slow, is beyond this many parts per million "
        "(default 150: the ibllib warning threshold between a Bpod and an FPGA).",
    )

    sc_p = subparsers.add_parser(
        "single-case",
        help="Level/trend/variability/immediacy/overlap and NAP/PND/Tau-U "
        "for a single-case design from a CSV of (case,) phase, value.",
    )
    sc_p.add_argument("csv_path", type=Path)
    sc_p.add_argument(
        "--improvement", choices=["increase", "decrease"], default="increase"
    )
    sc_p.add_argument(
        "--by",
        choices=["run", "label"],
        default="run",
        help="'run' = contiguous phases (reversal / multiple baseline); "
        "'label' = pool each label (alternating treatments).",
    )
    sc_p.add_argument(
        "--a", default=None, help="Comma-separated baseline labels (default: first label)."
    )
    sc_p.add_argument(
        "--b", default=None, help="Comma-separated intervention labels (default: second label)."
    )
    sc_p.add_argument(
        "--method",
        choices=["singlecasees", "parker_original", "scan_complete_b"],
        default="singlecasees",
        help="Tau-U denominator (default: singlecasees, m*n).",
    )
    sc_p.add_argument("--plot", type=Path, default=None, help="Also write the graph here.")
    sc_p.add_argument("--theme", default="readable")

    pp_p = subparsers.add_parser(
        "preference-pulse",
        help="Tabulate log10(P/N) by response position or time since a reinforcer "
        "from the log of a concurrent schedule.",
        description="Count the responses after each reinforcer, up to the next one, as "
        "on the just-reinforced alternative (P) or on the other (N), and print "
        "log10(P/N) for each response position or time bin as JSON. Behavior that "
        "stays on one alternative for several responses gives a pulse even when "
        "reinforcers have no local effect.",
    )
    pp_p.add_argument("log_path", type=Path)
    pp_p.add_argument(
        "--index",
        choices=["response", "time"],
        default="response",
        help="Count by response position (default) or by time since the reinforcer.",
    )
    pp_p.add_argument(
        "--max-index",
        type=_int_at_least(0),
        default=None,
        help="Last response position (from 1) or time bin (from 0) to report "
        "(default: the last one with a response).",
    )
    pp_p.add_argument(
        "--bin-sec",
        type=_positive_number,
        default=2.0,
        help="Bin width in seconds with --index time (default 2).",
    )
    pp_p.add_argument(
        "--min-count",
        type=_int_at_least(1),
        default=None,
        help="Responses a position or bin needs to get a value; below it the value is "
        "null (default: 40 by response, 20 by time).",
    )
    pp_p.add_argument(
        "--side",
        default=None,
        help="Use only the reinforcers on this operandum (default: both sides pooled).",
    )
    pp_p.add_argument("--plot", type=Path, default=None, help="Also write the graph here.")
    pp_p.add_argument("--theme", default="readable")

    return parser


def _cmd_plot(args: argparse.Namespace) -> int:
    from session_analyzer.visualizer.cumulative_record import plot_cumulative_record

    _require_responses(args)
    plot_cumulative_record(
        args.log_path, args.output, phase=args.phase, whole_log=args.whole_log
    )
    return 0


def _cmd_diff_plot(args: argparse.Namespace) -> int:
    from session_analyzer.visualizer.cumulative_diff import (
        plot_irt_coded_cumulative_record,
    )

    _require_responses(args)
    plot_irt_coded_cumulative_record(
        args.log_path,
        args.output,
        irt_threshold_sec=args.irt_threshold,
        phase=args.phase,
        whole_log=args.whole_log,
    )
    return 0


def _cmd_latency(args: argparse.Namespace) -> int:
    from session_analyzer.analytics.latency import (
        analyze_latencies,
        compute_latencies,
    )

    latencies: list[float] = []
    # One section at a time, so that no latency reaches from one into the next.
    for section in _select_sections(args):
        ref_times = sorted(
            float(r.timestamp) for r in section.records if r.type == args.reference_type
        )
        resp_times = sorted(
            float(r.timestamp) for r in section.records if r.type == args.response_type
        )
        latencies += compute_latencies(
            ref_times, resp_times, max_latency_sec=args.max_latency
        )
    metrics = analyze_latencies(latencies)
    if metrics is None:
        print(json.dumps({"n": 0, "message": "no valid latencies"}, indent=2))
        return 0
    print(_emit_json(metrics))
    return 0


def _cmd_breakpoint(args: argparse.Namespace) -> int:
    from session_analyzer.analytics.breakpoint import detect_breakpoint

    reports: list[dict[str, Any]] = []
    for section in _select_sections(args):
        completions: list[tuple[int, float]] = []
        for i, r in enumerate(section.records):
            if r.type != args.completion_type:
                continue
            ratio_val = r.args.get(args.ratio_field, i + 1)
            try:
                ratio_int = int(ratio_val)
            except (TypeError, ValueError):
                ratio_int = i + 1
            completions.append((ratio_int, float(r.timestamp) - section.start))
        result = detect_breakpoint(
            completions,
            session_end_time=section.end - section.start,
            pause_threshold_sec=args.pause_threshold,
        )
        reports.append(
            {"start_time": section.start, "end_time": section.end, **asdict(result)}
        )

    if not reports:
        recorded = any(True for _ in iter_records(args.log_path, on_unknown="skip"))
        print(_emit_json({"message": "no schedule was in effect" if recorded else "empty log"}))
    elif len(reports) == 1:
        print(_emit_json(result))
    else:
        # A breakpoint belongs to one run of a progressive ratio.
        print(_emit_json({"sections": reports}))
    return 0


def _cmd_discounting(args: argparse.Namespace) -> int:
    from session_analyzer.analytics.discounting import (
        fit_hyperbolic_discounting,
        fit_hyperboloid_discounting,
    )

    delays, values = _read_two_column_csv(args.csv_path, "delay", "value")
    if args.model == "hyperbolic":
        result = fit_hyperbolic_discounting(delays, values, amount=args.amount)
    else:
        result = fit_hyperboloid_discounting(delays, values, amount=args.amount)
    print(_emit_json(result))
    return 0


def _csv_result(csv_path: Path, analyze: Callable[[Path], Any]) -> int:
    """Print the JSON of ``analyze(csv_path)``, or one line on stderr when it fails."""
    try:
        result = analyze(csv_path)
    except FileNotFoundError:
        print(f"error: {csv_path}: no such file", file=sys.stderr)
        raise SystemExit(2) from None
    except OSError as exc:
        print(f"error: {csv_path}: {exc.strerror}", file=sys.stderr)
        raise SystemExit(2) from None
    except (ValueError, RuntimeError) as exc:  # RuntimeError: a fit that did not converge
        print(f"error: {csv_path}: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
    print(_emit_json(result))
    return 0


def _cmd_probability_discounting(args: argparse.Namespace) -> int:
    from session_analyzer.analytics.discounting import fit_hyperbolic_probability_discounting
    from session_analyzer.csv_input import read_probability_csv

    def analyze(path: Path) -> Any:
        probabilities, values = read_probability_csv(path)
        return fit_hyperbolic_probability_discounting(probabilities, values, amount=args.amount)

    return _csv_result(args.csv_path, analyze)


def _cmd_demand(args: argparse.Namespace) -> int:
    from session_analyzer.analytics.demand import fit_exponential_demand

    prices, consumption = _read_two_column_csv(args.csv_path, "price", "consumption")
    result = fit_exponential_demand(prices, consumption, k=args.k)
    print(_emit_json(result))
    return 0


def _cmd_clock_drift(args: argparse.Namespace) -> int:
    from session_analyzer.analytics.clock_drift import ClockDriftResult, clock_drift_from_okl

    _require_file(args.log_path)
    result = clock_drift_from_okl(args.log_path)

    def cell(value: float | None, spec: str) -> str:
        return "-" if value is None else format(value, spec)

    def measures(part: ClockDriftResult) -> list[tuple[str, str]]:
        return [
            ("min difference (s)", cell(part.min_difference, ".6f")),
            ("max difference (s)", cell(part.max_difference, ".6f")),
            ("median difference (s)", cell(part.median_difference, ".6f")),
            ("drift (ppm)", cell(part.drift_ppm, ".2f")),
            ("intercept (s)", cell(part.intercept, ".6f")),
        ]

    def warn(part: ClockDriftResult, where: str = "") -> None:
        if part.drift_ppm is not None and abs(part.drift_ppm) > args.threshold_ppm:
            print(
                f"WARNING: {where}drift {part.drift_ppm:.2f} ppm is beyond the threshold of "
                f"{args.threshold_ppm:g} ppm"
            )

    rows = [
        ("responses with device_time", str(result.n)),
        ("responses without device_time", str(result.n_missing)),
        *([] if result.segments else measures(result)),
    ]
    label_width = max(len(label) for label, _ in rows)
    value_width = max(len(value) for _, value in rows)
    for label, value in rows:
        print(f"{label:<{label_width}}  {value:>{value_width}}")
    if not result.segments:
        warn(result)
        return 0

    times = len(result.segments) - 1
    print(
        f"The apparatus clock went back {times} time{'' if times == 1 else 's'}; "
        "each run is fitted on its own."
    )
    table = [["run", "responses", *(label for label, _ in measures(result))]]
    for number, part in enumerate(result.segments, start=1):
        table.append([str(number), str(part.n), *(value for _, value in measures(part))])
    widths = [max(map(len, column)) for column in zip(*table, strict=True)]
    for line in table:
        print("  ".join(f"{value:>{width}}" for value, width in zip(line, widths, strict=True)))
    for number, part in enumerate(result.segments, start=1):
        warn(part, f"run {number}: ")
    return 0


def _read_single_case_csv(csv_path: Path, improvement: str) -> list[Any]:
    from session_analyzer.analytics.single_case import SingleCaseSeries

    _require_file(csv_path)
    cases: dict[str | None, tuple[list[float], list[str]]] = {}
    # utf-8-sig: spreadsheet exports often start with a byte-order mark.
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        reader.fieldnames = [name.strip() for name in reader.fieldnames or []]
        fields = reader.fieldnames
        if "phase" not in fields or "value" not in fields:
            raise SystemExit(
                f"CSV must contain columns 'phase' and 'value' (and optionally "
                f"'case'); found: {fields}"
            )
        for row in reader:
            where = f"{csv_path}: line {reader.line_num}"
            phase, raw = (row.get("phase") or "").strip(), (row.get("value") or "").strip()
            if not phase:
                raise SystemExit(f"{where}: empty phase")
            try:
                value = float(raw)
            except ValueError:
                raise SystemExit(f"{where}: value {raw!r} is not a number") from None
            if not math.isfinite(value):
                raise SystemExit(f"{where}: value {raw!r} is not finite (drop missing sessions)")
            name = (row.get("case") or "").strip() if "case" in fields else None
            values, phases = cases.setdefault(name, ([], []))
            values.append(value)
            phases.append(phase)
    return [
        SingleCaseSeries(values=tuple(v), phases=tuple(p), improvement=improvement, name=name)  # type: ignore[arg-type]
        for name, (v, p) in cases.items()
    ]


def _nan_to_none(obj: Any) -> Any:
    if isinstance(obj, float) and math.isnan(obj):
        return None
    if isinstance(obj, dict):
        return {k: _nan_to_none(v) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [_nan_to_none(v) for v in obj]
    return obj


def _split_labels(raw: str | None) -> tuple[str, ...] | None:
    return None if raw is None else tuple(s.strip() for s in raw.split(","))


def _cmd_single_case(args: argparse.Namespace) -> int:
    from session_analyzer.analytics.single_case import nonoverlap
    from session_analyzer.analytics.visual_analysis import visual_analysis

    cases = _read_single_case_csv(args.csv_path, args.improvement)
    report = []
    for series in cases:
        # A case that cannot be compared (e.g. a multiple-baseline tier still
        # in baseline) gets an error entry; the other cases are still reported.
        effect: dict[str, Any] | None = None
        error: str | None = None
        try:
            effect = asdict(
                nonoverlap(
                    series,
                    a=_split_labels(args.a),
                    b=_split_labels(args.b),
                    method=args.method,
                    trend_correction=False if args.by == "label" else None,
                )
            )
        except ValueError as exc:
            error = str(exc)
        report.append(
            {
                "name": series.name,
                "visual_analysis": asdict(visual_analysis(series, by=args.by)),
                "nonoverlap": effect,
                "error": error,
            }
        )
    print(json.dumps(_nan_to_none({"cases": report}), indent=2, allow_nan=False))
    if args.plot is not None:
        from session_analyzer.visualizer.single_case import render_single_case_plot

        render_single_case_plot(cases, args.plot, by=args.by, theme=args.theme)
    return 0


def _operandum_named(events: list[dict[str, Any]], name: str) -> Any:
    """Return the operandum whose text is ``name`` (OKL operanda are often integers)."""
    operanda = {
        str(e["operandum"]): e["operandum"]
        for e in events
        if e.get("type") in ("response", "reinforcer_start") and e.get("operandum") is not None
    }
    if name not in operanda:
        raise ValueError(f"no operandum {name!r} (found: {', '.join(sorted(operanda))})")
    return operanda[name]


def _cmd_preference_pulse(args: argparse.Namespace) -> int:
    from session_analyzer.analytics.preference_pulse import preference_pulse_from_records

    try:
        events = _read_log(args.log_path)
        side = None if args.side is None else _operandum_named(events, args.side)
        pulse = preference_pulse_from_records(
            events,
            index=args.index,
            max_index=args.max_index,
            bin_sec=args.bin_sec,
            min_count=args.min_count,
            reinforcer_side=side,
        )
        if args.plot is not None:
            from session_analyzer.visualizer.preference_pulse import render_preference_pulse_plot

            render_preference_pulse_plot(pulse, args.plot, theme=args.theme)
    except ValueError as exc:
        print(f"error: {args.log_path}: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
    print(_emit_json(pulse))
    return 0


_DISPATCH = {
    "plot": _cmd_plot,
    "diff-plot": _cmd_diff_plot,
    "latency": _cmd_latency,
    "breakpoint": _cmd_breakpoint,
    "discounting": _cmd_discounting,
    "probability-discounting": _cmd_probability_discounting,
    "demand": _cmd_demand,
    "clock-drift": _cmd_clock_drift,
    "single-case": _cmd_single_case,
    "preference-pulse": _cmd_preference_pulse,
}


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    handler = _DISPATCH.get(args.command)
    if handler is None:
        parser.error(f"Unknown command: {args.command}")
        return 2
    try:
        return handler(args)
    except ValueError as exc:
        # The readers and the analyses raise ValueError for content they cannot use.
        path: Path = args.csv_path if "csv_path" in args else args.log_path
        raise _content_error(path, str(exc)) from None
    except OSError as exc:
        if exc.filename is None:
            raise
        print(f"error: {exc.filename}: {exc.strerror}", file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    raise SystemExit(main())
