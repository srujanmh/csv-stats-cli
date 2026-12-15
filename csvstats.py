#!/usr/bin/env python3
"""csvstats - quick per-column summary statistics for CSV files.

Usage:
    python csvstats.py data.csv
    python csvstats.py data.csv --columns price,qty --json
    cat data.csv | python csvstats.py -
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import statistics
import sys
from collections import Counter
from typing import Iterable

MISSING = {"", "na", "n/a", "null", "none", "nan", "-"}


def is_missing(value: str) -> bool:
    return value.strip().lower() in MISSING


def to_number(value: str) -> float | None:
    """Parse a cell as a number, allowing thousands separators and %, else None."""
    text = value.strip().replace(",", "").replace("_", "")
    if text.endswith("%"):
        text = text[:-1]
    try:
        number = float(text)
    except ValueError:
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def summarize_column(name: str, values: Iterable[str], top: int = 3) -> dict:
    """Return summary statistics for one column of raw string values."""
    raw = list(values)
    present = [v.strip() for v in raw if not is_missing(v)]
    numbers = [n for n in (to_number(v) for v in present) if n is not None]

    summary: dict = {
        "column": name,
        "count": len(raw),
        "missing": len(raw) - len(present),
        "unique": len(set(present)),
    }

    # Treat the column as numeric when every present value parses as a number.
    if present and len(numbers) == len(present):
        summary["type"] = "numeric"
        summary["min"] = min(numbers)
        summary["max"] = max(numbers)
        summary["mean"] = statistics.fmean(numbers)
        summary["median"] = statistics.median(numbers)
        summary["stdev"] = statistics.stdev(numbers) if len(numbers) > 1 else 0.0
        summary["sum"] = math.fsum(numbers)
    else:
        summary["type"] = "text" if present else "empty"
        counts = Counter(present)
        summary["top"] = counts.most_common(top)
        if present:
            lengths = [len(v) for v in present]
            summary["min_length"] = min(lengths)
            summary["max_length"] = max(lengths)
    return summary


def summarize_csv(text: str, columns: list[str] | None = None,
                  delimiter: str | None = None, top: int = 3) -> list[dict]:
    """Summarize every (or the selected) column of CSV text with a header row."""
    if not text.strip():
        raise ValueError("input is empty")
    if delimiter is None:
        try:
            delimiter = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|").delimiter
        except csv.Error:
            delimiter = ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    header = [h.strip() for h in next(reader)]
    rows = [row for row in reader if any(cell.strip() for cell in row)]

    wanted = columns or header
    unknown = [c for c in wanted if c not in header]
    if unknown:
        raise ValueError(f"unknown column(s): {', '.join(unknown)}")

    result = []
    for name in wanted:
        idx = header.index(name)
        values = [row[idx] if idx < len(row) else "" for row in rows]
        result.append(summarize_column(name, values, top=top))
    return result


def fmt(value) -> str:
    if isinstance(value, float):
        if value.is_integer() and abs(value) < 1e15:
            return str(int(value))
        return f"{value:.4g}" if abs(value) >= 1e6 else f"{value:.2f}"
    return str(value)


def render_table(summaries: list[dict]) -> str:
    lines = []
    for s in summaries:
        lines.append(f"== {s['column']} ({s['type']}) ==")
        lines.append(f"  count {s['count']}   missing {s['missing']}   unique {s['unique']}")
        if s["type"] == "numeric":
            lines.append("  " + "   ".join(
                f"{k} {fmt(s[k])}" for k in ("min", "max", "mean", "median", "stdev", "sum")))
        elif s["type"] == "text":
            top = ", ".join(f"{v!r} x{c}" for v, c in s["top"])
            lines.append(f"  length {s['min_length']}-{s['max_length']}   top: {top}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Per-column summary statistics for a CSV file.")
    parser.add_argument("file", help="CSV file path, or - for stdin")
    parser.add_argument("-c", "--columns", help="comma-separated column names to include")
    parser.add_argument("-d", "--delimiter", help="field delimiter (auto-detected if omitted)")
    parser.add_argument("-t", "--top", type=int, default=3, help="most common values to show for text columns")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)

    try:
        if args.file == "-":
            text = sys.stdin.read()
        else:
            with open(args.file, newline="", encoding="utf-8-sig") as fh:
                text = fh.read()
        columns = [c.strip() for c in args.columns.split(",")] if args.columns else None
        summaries = summarize_csv(text, columns, args.delimiter, args.top)
    except (OSError, ValueError, StopIteration) as exc:
        print(f"csvstats: error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(summaries, indent=2))
    else:
        sys.stdout.write(render_table(summaries))
    return 0


if __name__ == "__main__":
    sys.exit(main())
