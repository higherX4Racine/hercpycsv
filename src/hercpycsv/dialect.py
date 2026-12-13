## Copyright (C) 2026 by Higher Expectations for Racine County
r"""format information for reading csv files"""

from csv import QUOTE_STRINGS
from dataclasses import dataclass

__all__ = ["Dialect", ]

@dataclass(frozen=True)
class Dialect:
    r"""Format information for reading csv files

    Attributes
    ----------
    delimiter: str
        A one-character string used to separate fields. It defaults to ','.

    escapechar: str | None
        On reading, removes any special meaning from the following character.
        It defaults to None, which disables escaping.

    quotechar: str
        A one-character string used to quote fields containing special
        characters, such as the delimiter or the quotechar, or which contain
        new-line characters ('\r', '\n' or any of the characters in
        lineterminator). It defaults to '"'.

    quoting: int
        Controls when quotes should be recognised by the reader. It can take
        on any of the ``QUOTE_*`` constants and defaults to ``QUOTE_MINIMAL``
        if ``quotechar`` is not ``None``, and ``QUOTE_NONE`` otherwise.

    strict:
        When ``True``, raise exception ``Error`` on bad CSV input. Default is ``False``.

    Notes
    -----
    Details about Python's csv dialects are on its documentation site:
    <https://docs.python.org/3.13/library/csv.html#dialects-and-formatting-parameters>

    This docstring heavily uses that text, but only documents formatting
    parameters that seem relevant to this read-oriented task.
    """

    delimiter: str = ","
    escapechar: str | None = None
    quotechar: str = '"'
    quoting: int = QUOTE_STRINGS
    strict: bool = True

    def normalize_quotes(self, text: str) -> str:
        r"""Convert a quoted token into what it would look like in writing.

        This function does three things.

        1. Strips whitespace.
        2. Removes quotes from the start and end of the text if
           - the text starts **and** ends with quotes.
           - the text is not an empty string surrounded by quotes.
        3. Replaces doubled quote characters with a single quote character.
           - **IF** the original string was in quotes.

        Parameters
        ----------
        text: str
            A piece of text that may have quoting

        Returns
        -------
        str
            potentially simplified text.
        """
        text = text.strip()
        if (
            len(text) >= 2
            and text.startswith(self.quotechar)
            and text.endswith(self.quotechar)
        ):
            # Also unescape doubled quotes if present in a quoted string (e.g., "" -> ")
            return text[1:-1].replace(self.quotechar * 2, self.quotechar)
        return text
