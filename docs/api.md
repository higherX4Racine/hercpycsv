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

.. autoclass:: hercpycsv.Column

.. autoclass:: hercpycsv.TextFeatures

.. py:type:: hercpycsv.Schema
   :canonical: dict[str, hercpycsv.Column]

   Ordered mapping from column names to :class:`Column` specifications.
```

## Type Validators

```{eval-rst}
.. autoclass:: hercpycsv.Validator

.. autoclass:: hercpycsv.ValidateBool

.. autoclass:: hercpycsv.ValidateDate

.. autoclass:: hercpycsv.ValidateEnum

.. autoclass:: hercpycsv.ValidateFloat

.. autoclass:: hercpycsv.ValidateInt

.. autoclass:: hercpycsv.ValidateText
```
