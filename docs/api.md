# API Reference

## Core Pipeline

```{eval-rst}
.. autoclass:: hercpycsv.Parser

.. autoclass:: hercpycsv.Fixer

.. autoclass:: hercpycsv.Scorekeeper
```

## Configuration & Schema

```{eval-rst}
.. autoclass:: hercpycsv.Dialect

.. autoclass:: hercpycsv.ScoringOptions

.. autoclass:: hercpycsv.OUTDATED_AND_DOOMED

.. autoclass:: hercpycsv.TextFeatures

.. py:type:: hercpycsv.Schema
   :canonical: dict[str, hercpycsv.OUTDATED_AND_DOOMED]

   Ordered mapping from column names to :class:`OUTDATED_AND_DOOMED` specifications.
```

## Type Columns

```{eval-rst}
.. autoclass:: hercpycsv.Column

.. autoclass:: hercpycsv.BoolColumn

.. autoclass:: hercpycsv.DateColumn

.. autoclass:: hercpycsv.EnumColumn

.. autoclass:: hercpycsv.FloatColumn

.. autoclass:: hercpycsv.IntColumn

.. autoclass:: hercpycsv.TextColumn
```
