"""Render delimited text as a GitHub-style reading table."""
import csv
from html import escape
from io import StringIO

from .renderer import _render_page


def render_tabular(source, path, theme, *, delimiter, **options):
    file_type = path.suffix[1:].upper()
    reader = csv.reader(StringIO(source.removeprefix("\ufeff"), newline=""),
                        delimiter=delimiter, strict=True)
    try:
        rows = [row for row in reader if row]
    except csv.Error as error:
        raise ValueError(f"Cannot read {file_type} near line {reader.line_num}: {error}") from error

    columns = max(map(len, rows), default=0)
    data_count = max(0, len(rows) - 1)
    info = {"Type": file_type, "Rows": f"{data_count:,}", "Columns": f"{columns:,}"}
    if not rows:
        return _render_page("<p>No records to display.</p>", source, path, theme, [], info=info, **options)

    header = rows[0]
    headings = "".join(f'<th scope="col">{escape(value)}</th>' for value in header)
    headings += '<th scope="col"></th>' * (columns - len(header))
    records = "".join(
        "<tr>" + "".join(f"<td>{escape(value)}</td>" for value in row) + "</tr>"
        for row in rows[1:]
    )
    body = (
        '<div class="reader-data-filter">'
        '<label for="reader-data-query">Filter rows</label>'
        '<input id="reader-data-query" type="search" autocomplete="off">'
        '<span class="reader-data-count" role="status"></span></div>'
        '<table class="reader-data-table">'
        f"<thead><tr>{headings}</tr></thead><tbody>{records}</tbody></table>"
    )
    return _render_page(body, source, path, theme, [], info=info, **options)
