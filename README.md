# hercpycsv

[![GitHub Repository](https://img.shields.io/badge/GitHub-hercpycsv-181717?logo=github)](https://github.com/higherX4Racine/hercpycsv)
[![Organization](https://img.shields.io/badge/Org-higherX4Racine-181717?logo=github)](https://github.com/higherX4Racine/)
<!--
[![PyPI - Version](https://img.shields.io/pypi/v/hercpycsv.svg)](https://pypi.org/project/hercpycsv)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/hercpycsv.svg)](https://pypi.org/project/hercpycsv)
-->

-----

# hercpycsv

**Schema-guided CSV parser and row reconstructor for files with malformed quotes and unescaped delimiters.**

`hercpycsv` repairs broken CSV rows at parse time by combining known column types with dynamic programming—recovering misaligned records where standard parsers fail, skip rows, or corrupt downstream columns.

---

## Why `hercpycsv`?

Standard CSV tools assume every row in a file obeys a single valid quoting and escaping grammar. When an upstream exporter writes unescaped commas inside free-text notes or drops a closing quote, existing tools break down:

| Tool | What It Solves | Where It Falls Short on Broken Rows |
| :--- | :--- | :--- |
| **Python `csv`** | Fast, standard-library parsing for RFC-4180 compliant files. | Raises `csv.Error` on unclosed quotes, swallows subsequent rows, or shifts columns when an unescaped delimiter appears inside text. |
| **[CleverCSV](https://github.com)** | Detects the file's global dialect (delimiter, quotechar, escapechar) using pattern and type consistency. | Assumes the detected dialect holds consistently across every row—it does not repair individual rows with stray quotes or unescaped inner delimiters. |
| **pandas (`on_bad_lines`)** | Bulk tabular ingestion with options to skip or warn on malformed rows. | Drops corrupted rows (`"skip"`) rather than reconstructing where the extra delimiter belongs. |
| **`hercpycsv`** | **Row-level boundary reconstruction** guided by your column schema. | Merges split tokens back into the right columns—even across **two adjacent free-text fields**—and coerces values to native Python types. |

---

## How It Works

Instead of treating tokenization and type validation as separate steps, `hercpycsv` couples them:

1. **Quote-Agnostic Tokenization:** Reads raw lines with `quoting=csv.QUOTE_NONE` so an unclosed quote on one line never swallows subsequent records.
2. **Fast Path for Clean Rows:** Rows matching the expected column count skip reconstruction, normalize outer quotes, and coerce directly to Python types.
3. **Dynamic Programming Row Reconstruction:** When a row produces too many tokens due to unescaped delimiters, `Fixer` evaluates contiguous token merges across your schema using `Scorekeeper`:
   * **Type Columns (`Column[T]`):** Scores candidate cells against strict types (`int`, `float`, `date`, `bool`, `enum`) and generic text.
   * **Quote-Boundary Heuristics:** Rewards intact outer quote pairs (`"..."`) and heavily penalizes merging across an explicit `","` boundary.
   * **Prose & Length Priors:** Uses post-delimiter spacing (`", "`) and soft expected character limits (`max_expected_len`) to separate two adjacent free-text columns.
4. **Typed Output:** Yields `(line_num, row_dict)` tuples with values already coerced into `int`, `float`, `datetime.date`, `bool`, or `str`.

---

## Installation

Requires **Python 3.12+**.

```bash
pip install hercpycsv
```

---

## Quickstart

Suppose an export contains an unescaped comma and stray inner quotes inside a
`notes` column, or two adjacent free-text columns (`subject` and `description`):

```python
from hercpycsv import (
    Fixer,
    Parser,
    Scorekeeper,
    OUTDATED_AND_DOOMED,
    Schema,
    TextFeatures, 
    BoolColumn,
    DateColumn,
    EnumColumn,
    IntColumn,
    TextColumn,
)

# 1. Define your known schema in column order
schema: Schema = {
    "id": OUTDATED_AND_DOOMED(IntColumn()),
    "created_at": OUTDATED_AND_DOOMED(DateColumn("%Y-%m-%d")),
    "subject": OUTDATED_AND_DOOMED(
        TextColumn(),
        TextFeatures(is_free_text=True, max_expected_len=50),
    ),
    "description": OUTDATED_AND_DOOMED(
        TextColumn(),
        TextFeatures(is_free_text=True),
    ),
    "status": OUTDATED_AND_DOOMED(EnumColumn(["OPEN", "CLOSED", "PENDING"])),
    "active": OUTDATED_AND_DOOMED(BoolColumn()),
}

# 2. Initialize the parser (uses standard ',' and '"' dialect by default)
parser = Parser(schema=schema, fixer=Fixer(keeper=Scorekeeper()))

# 3. Stream repaired, type-coerced rows from any line iterable
raw_lines = [
    '101,2026-12-08,"Clean subject","Clean description",OPEN,true',
    '102,2026-12-08,"Urgent: Server, DB down","User reported "timeout, error 500" on login",PENDING,yes',
]

for line_num, row in parser(raw_lines):
    print(line_num, row)
```

**Output:**

```python
1 {'id': 101, 'created_at': datetime.date(2026, 12, 8), 'subject': 'Clean subject', 'description': 'Clean description', 'status': 'OPEN', 'active': True}
2 {'id': 102, 'created_at': datetime.date(2026, 12, 8), 'subject': 'Urgent: Server, DB down', 'description': 'User reported "timeout, error 500" on login', 'status': 'PENDING', 'active': True}
```

---

## Custom Dialects & Tuning

Pass a custom `Dialect` or `ScoringOptions` to `Scorekeeper` when working with pipe-delimited files, European decimal commas, or domain-specific text lengths:

```python
from hercpysis import (
    Dialect,
    Fixer,
    Parser,
    Scorekeeper,
    ScoringOptions,
)
dialect = Dialect(delimiter="|", quotechar="'")
options = ScoringOptions(overflow_penalty_cap=-0.75)

parser = Parser(
    schema=schema,
    fixer=Fixer(keeper=Scorekeeper(dialect=dialect, options=options)),
)
```

---

## License

MIT License — Copyright (c) 2026 Higher Expectations for Racine County.

## About & Contact

`hercpycsv` is developed and maintained by [Higher Expectations for Racine County](https://higherexpectationsracinecounty.org).

* **Questions & Bug Reports:** Open an issue on [GitHub](https://github.com/higherX4Racine/hercpycsv).
* **Organization Inquiries:** Visit our [website](https://higherexpectationsracinecounty.org) to learn more about our work or get in touch.