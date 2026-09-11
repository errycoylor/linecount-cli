# linecount-cli

Count code, comment and blank lines for the extensions you care about, and
nothing else. The scan is lexical: every line is blank, a comment, or code,
decided from the first non-space characters and a small marker table.

```console
$ linecount src/ --ext py,sh
path                              code  comment  blank  total
src/linecount/cli.py                58       10     17     85
src/linecount/counter.py            72       14     21    107
src/linecount/__main__.py            4        0      1      5
total                              134       24     39    197
```

## Install and run

Python 3.10 or newer, no dependencies:

```console
$ git clone https://github.com/errycoylor/linecount-cli
$ cd linecount-cli
$ python -m linecount src/ --ext py,sh
```

`--ext` accepts commas or semicolons and tolerates a leading dot, so `py,sh`,
`py;sh` and `.py,.sh` are the same filter. Extensions without a registered
marker table are rejected instead of guessed.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--ext` | required | Extensions to scan, for example `py,sh` |
| `--sort` | `path` | Row order: `path`, `code`, `comment`, `blank`, `total` |
| `--json` | off | Emit the file map and totals as JSON |
| `--quiet` | off | Print the total row only |

Exit codes: `0` when the scan completes, `2` for a bad filter or a path that
does not exist.

## Output

JSON mode keeps the same numbers in a stable shape:

```json
{
  "files": {"src/linecount/cli.py": {"blank": 17, "code": 58, "comment": 10, "total": 85}},
  "total": {"blank": 39, "code": 134, "comment": 24, "total": 197}
}
```

## How it works

`iter_files` walks each path with `pathlib`, skips dependency and build
directories, and yields only the requested suffixes in sorted order.
`classify_line` then tags each line, `count_file` tallies it, and `summarize`
folds the per-file `Counts` records into the total row.

## Project layout

```
linecount/counter.py   marker table, classification, tree walk
linecount/cli.py       argparse front end and table/JSON output
tests/                 unittest coverage for classification and the CLI
```

## Development and tests

```console
$ python -m unittest discover -s tests -v
```

## Limitations

Block comments and multi-line strings count as code, so a Python docstring is
reported as code rather than as a comment. Undecodable bytes fall back to
replacement characters instead of aborting the scan. Directories such as
`node_modules`, `target` and `__pycache__` are skipped by name.

Released under the MIT license; see `LICENSE`.
