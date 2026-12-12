from collections.abc import Mapping
from datetime import date
from hercpycsv.table_writer import Formatter

JUSTIFIED_FORMATTERS: Mapping[type, Formatter] = {
    bool: Formatter(alignment="r"),
    date: Formatter(alignment="r"),
    int: Formatter(alignment="r"),
    float: Formatter(alignment="r"),
    str: Formatter(alignment="l"),
}