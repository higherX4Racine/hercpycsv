## Copyright (C) 2026 by Higher Expectations for Racine County

import pytest

from hercpycsv.dialect import Dialect


@pytest.mark.parametrize(
    "text,quote,should_be",
    [
        (r'"hello, world!"', '"', r"hello, world!"),
        (r"hello, world!", '"', r"hello, world!"),
        (r"'foo'", '"', r"'foo'"),
        (r"'foo'", "'", r"foo"),
        ('"The cow says, ""Moo!"""', '"', r'The cow says, "Moo!"'),
        ('The sheep says, ""Baa.""', '"', r'The sheep says, ""Baa.""'),
        (r"QArbitrary QQuoteQ", "Q", r"Arbitrary Quote"),
    ],
)
def test_normalizing_quotes(text: str, quote: str, should_be: str):
    dialect = Dialect(quotechar=quote)
    assert dialect.normalize_quotes(text) == should_be
