import base64
import mimetypes
from html import escape
from pathlib import Path

from markdown_notes.exporters.base import Exporter
from markdown_notes.markup.html_renderer import to_html

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto;
         padding: 0 16px; line-height: 1.6; color: #1f2328; }}
  h1, h2, h3 {{ line-height: 1.25; }}
  code, pre {{ font-family: Consolas, Menlo, monospace; background: #f0f2f4; border-radius: 4px; }}
  code {{ padding: 1px 4px; }}
  pre {{ padding: 12px; overflow-x: auto; }}
  blockquote {{ margin: 0; padding-left: 16px; border-left: 4px solid #d0d7de; color: #57606a; }}
  img {{ max-width: 100%; }}
  .tag {{ background: #d8f3f1; color: #1b7c83; padding: 1px 6px; border-radius: 10px; }}
</style>
</head>
<body>
{body}
</body>
</html>
"""


class HtmlExporter(Exporter):
    label = "Web page"
    extension = ".html"

    def export(self, title: str, text: str, notes_folder: str | Path, path: str | Path) -> None:
        body = self.fix_image_paths(to_html(text), notes_folder, self.embed)
        page = PAGE.format(title=escape(title), body=body)
        Path(path).write_text(page, encoding="utf-8")

    @staticmethod
    def embed(image_path: Path) -> str | None:
        """Put the picture inside the page itself (a "data URL"), so the one .html
        file works anywhere, even without the images folder."""
        try:
            data = image_path.read_bytes()
        except OSError:
            return None                                  # missing: show the alt text instead
        kind = mimetypes.guess_type(image_path.name)[0] or "image/png"
        return f"data:{kind};base64,{base64.b64encode(data).decode('ascii')}"
