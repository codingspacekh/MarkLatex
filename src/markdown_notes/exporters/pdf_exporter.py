import re
from pathlib import Path

from fpdf import FPDF

from markdown_notes.exporters.base import Exporter
from markdown_notes.markup.html_renderer import to_html


class PdfExporter(Exporter):
    label = "PDF document"
    extension = ".pdf"

    def export(self, title: str, text: str, notes_folder: str | Path, path: str | Path) -> None:
        html = self.fix_image_paths(to_html(text), notes_folder, self.check_image)
        html = html.replace("<img ", '<img width="300" ')   # keep pictures a sensible size
        html = plain_table_cells(html)
        pdf = FPDF()
        pdf.set_title(safe(title))
        pdf.add_page()
        pdf.set_font("Helvetica", size=12)
        pdf.write_html(safe(html))                         # fpdf2 can draw simple HTML
        pdf.output(str(path))

    @staticmethod
    def check_image(image_path: Path) -> str | None:
        """fpdf2 needs the full path. A missing picture would stop the export,
        so we leave it out instead (None)."""
        return str(image_path) if image_path.is_file() else None


# <th> or <td>, with or without a style, but not <thead>.
TABLE_CELL = re.compile(r"(<t[hd](?:\s[^>]*)?>)(.*?)(</t[hd]>)", re.DOTALL)
TAG = re.compile(r"<[^>]+>")


def plain_table_cells(html: str) -> str:
    """fpdf2 can draw tables, but not bold or links inside a cell: keep just the words.
    It also reads align="right", not style="text-align: right;".
        <td style="text-align: right;"><strong>big</strong> cat</td>  ->  <td align="right">big cat</td>"""
    def plain(cell):
        start = cell[1].replace(' style="text-align: ', ' align="').replace(';"', '"')
        return start + TAG.sub("", cell[2]) + cell[3]
    return TABLE_CELL.sub(plain, html)


def safe(text: str) -> str:
    """The built-in PDF fonts only have Latin letters. Other letters become "?"
    instead of crashing. (fpdf2's add_font() can load a font with more letters.)"""
    return text.encode("latin-1", "replace").decode("latin-1")
