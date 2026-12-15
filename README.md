# csv-stats-cli

A tiny, dependency-free command-line tool that prints quick per-column summary statistics for any CSV file.

## Features

- Detects numeric and text columns automatically
- Numeric columns: min, max, mean, median, standard deviation, sum
- Text columns: unique count, most common values, value lengths
- Understands `1,450`, `15%` and common missing markers (`NA`, `null`, `-`, blank)
- Auto-detects `,` `;` tab and `|` delimiters
- Pick columns with `--columns`, or print JSON with `--json`
- Reads from a file or from stdin (`-`)

## How to run

Requires Python 3.9+ and nothing else.

```bash
python csvstats.py sample.csv
python csvstats.py sample.csv --columns price,city --json
cat sample.csv | python csvstats.py - --top 5
```

Example output:

```
== price (numeric) ==
  count 8   missing 0   unique 5
  min 15   max 1450   mean 379.75   median 120   stdev 519.63   sum 3038

== city (text) ==
  count 8   missing 0   unique 4
  length 4-9   top: 'Bengaluru' x3, 'Mysuru' x2, 'Pune' x2
```

## Tests

```bash
python -m unittest -v
```

## Tech

Python 3 standard library only (`csv`, `statistics`, `argparse`, `unittest`).
