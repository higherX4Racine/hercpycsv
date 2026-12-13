# API Reference

## Reading

A {py:class}`~hercpycsv.Parser` turns lines of text into rows of Python values.
Its {py:class}`~hercpycsv.Layout` names and types the columns and says whether
to look for a header, and its {py:class}`~hercpycsv.Dialect` says how the text
is delimited and quoted.

```{eval-rst}
.. autoclass:: hercpycsv.Parser
   :special-members: __call__

.. autoclass:: hercpycsv.Layout

.. autoclass:: hercpycsv.Dialect
```

## Columns

Each column checks how well a string fits its type and converts it.

```{eval-rst}
.. autoclass:: hercpycsv.Column

.. autoclass:: hercpycsv.BoolColumn

.. autoclass:: hercpycsv.DateColumn

.. autoclass:: hercpycsv.EnumColumn

.. autoclass:: hercpycsv.FloatColumn

.. autoclass:: hercpycsv.IntColumn

.. autoclass:: hercpycsv.TextColumn
```

## Repair Rules

When a row has more tokens than columns, the parser scores each way of joining
tokens back together with these rules and keeps the best one.

```{eval-rst}
.. automodule:: hercpycsv.rules
   :no-members:

.. autoclass:: hercpycsv.ScoringRule
   :special-members: __call__

.. autoclass:: hercpycsv.ScoreQuotes

.. autoclass:: hercpycsv.PromoteAbsorbingDelimiters

.. autoclass:: hercpycsv.CountQDQ

.. autoclass:: hercpycsv.RegexQDQ

.. autoclass:: hercpycsv.PromoteProse

.. autoclass:: hercpycsv.PunishLongText
```

## Writing

```{eval-rst}
.. autoclass:: hercpycsv.TableWriter
   :special-members: __call__

.. autoclass:: hercpycsv.OutputDialect

.. autoclass:: hercpycsv.Formatter
   :special-members: __call__
```

## Defaults

```{eval-rst}
.. automodule:: hercpycsv.defaults
   :no-members:

.. autofunction:: hercpycsv.defaults.build_standard_rules

.. autodata:: hercpycsv.defaults.STANDARD_FORMATTERS
   :no-value:

.. autodata:: hercpycsv.defaults.TRUTHY

.. autodata:: hercpycsv.defaults.FALSEY
```

## Type Aliases

```{eval-rst}
.. py:type:: hercpycsv.Schema
   :canonical: dict[str, hercpycsv.Column]

   Column names and their types, in the order the layout expects them.

.. py:type:: hercpycsv.parser.Row
   :canonical: collections.abc.Mapping[str, typing.Any]

   One parsed row: each column's name and its Python value.

.. py:type:: hercpycsv.layout.NumberedLine
   :canonical: tuple[int, collections.abc.Sequence[str]]

   A line number and the raw tokens read from that line.
```
