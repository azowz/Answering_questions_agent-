import re
from xhtml2pdf import pisa
import markdown
from utils.logger import setup_logger

logger = setup_logger(__name__)


def _post_process_html(html: str) -> str:
    """
    Post-processes HTML to right-align dates next to entry titles.
    Detects h3 + h4 patterns and wraps them in table rows.
    """
    # Pattern 1: <h3>Title</h3> followed by <h4>Date | Location</h4>
    pattern = r"<h3>(.*?)</h3>\s*<h4>(.*?)</h4>"

    def replace_entry(match):
        title = match.group(1)
        subtitle = match.group(2)
        parts = re.split(r"\s*[|]\s*", subtitle)
        if len(parts) >= 2:
            return (
                f'<table width="100%" cellpadding="0" cellspacing="0">'
                f'<tr><td width="65%" align="left" valign="top"><b>{title}</b></td>'
                f'<td width="35%" align="right" valign="top">{parts[0].strip()}</td></tr>'
                f'<tr><td></td><td align="right" valign="top" '
                f'style="font-size:9pt;color:#333;">{parts[1].strip()}</td></tr>'
                f"</table>"
            )
        return (
            f'<table width="100%" cellpadding="0" cellspacing="0">'
            f'<tr><td width="65%" align="left" valign="top"><b>{title}</b></td>'
            f'<td width="35%" align="right" valign="top">{subtitle}</td></tr>'
            f"</table>"
        )

    html = re.sub(pattern, replace_entry, html)

    # Pattern 2: <h3>Title</h3> followed by <p><em>Date – Location</em></p>
    pattern2 = r"<h3>(.*?)</h3>\s*<p><em>(.*?)</em></p>"

    def replace_entry2(match):
        title = match.group(1)
        meta = match.group(2)
        parts = re.split(r"\s*[|–—]\s*", meta)
        if len(parts) >= 2:
            return (
                f'<table width="100%" cellpadding="0" cellspacing="0">'
                f'<tr><td width="65%" align="left" valign="top"><b>{title}</b></td>'
                f'<td width="35%" align="right" valign="top">{parts[0].strip()}</td></tr>'
                f'<tr><td></td><td align="right" valign="top" '
                f'style="font-size:9pt;color:#333;">{parts[-1].strip()}</td></tr>'
                f"</table>"
            )
        return (
            f'<table width="100%" cellpadding="0" cellspacing="0">'
            f'<tr><td width="65%" align="left" valign="top"><b>{title}</b></td>'
            f'<td width="35%" align="right" valign="top">{meta}</td></tr>'
            f"</table>"
        )

    html = re.sub(pattern2, replace_entry2, html)

    return html


# ──────────── Template CSS ────────────

MODERN_CSS = """
@page { size: A4; margin: 1.8cm 2cm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 10pt; line-height: 1.4; color: #000; }
h1 { font-size: 24pt; font-weight: 700; color: #000; text-align: center; margin: 0 0 2px 0; }
h2 { font-size: 12pt; font-weight: 700; color: #000; text-transform: uppercase; letter-spacing: 1px; margin: 18px 0 4px 0; padding: 0 0 4px 0; border-bottom: 1.5pt solid #000; }
h3 { font-size: 10pt; font-weight: 700; color: #000; margin: 10px 0 1px 0; }
h4 { font-size: 9.5pt; font-weight: 400; color: #333; margin: 0 0 4px 0; font-style: italic; }
p { margin: 2px 0 5px 0; color: #000; line-height: 1.45; }
ul { margin: 2px 0 6px 0; padding-left: 16px; }
li { margin-bottom: 2px; color: #000; line-height: 1.4; }
strong { color: #000; font-weight: 700; }
em { color: #333; font-style: italic; }
hr { border: none; border-top: 0.5pt solid #ccc; margin: 10px 0; }
a { color: #000; text-decoration: underline; }
table { width: 100%; margin: 6px 0 2px 0; }
td { padding: 1px 0; font-size: 10pt; vertical-align: top; }
"""

CLASSIC_CSS = """
@page { size: A4; margin: 1.8cm 2cm; }
body { font-family: 'Times New Roman', Georgia, serif; font-size: 10.5pt; line-height: 1.45; color: #1a1a1a; }
h1 { font-size: 22pt; font-weight: 700; color: #1a365d; text-align: center; margin: 0 0 2px 0; letter-spacing: 1px; text-transform: uppercase; }
h2 { font-size: 11pt; font-weight: 700; color: #1a365d; text-transform: uppercase; letter-spacing: 0.8px; margin: 18px 0 4px 0; padding: 0 0 4px 0; border-bottom: 2pt solid #1a365d; }
h3 { font-size: 10.5pt; font-weight: 700; color: #2d3748; margin: 10px 0 1px 0; }
h4 { font-size: 10pt; font-weight: 400; color: #4a5568; margin: 0 0 4px 0; font-style: italic; }
p { margin: 2px 0 5px 0; color: #1a1a1a; }
ul { margin: 2px 0 6px 0; padding-left: 18px; }
li { margin-bottom: 3px; }
strong { color: #000; font-weight: 700; }
em { color: #718096; font-style: italic; }
hr { border: none; border-top: 0.5pt solid #cbd5e0; margin: 10px 0; }
a { color: #2b6cb0; text-decoration: none; }
table { width: 100%; margin: 6px 0 2px 0; }
td { padding: 1px 0; font-size: 10.5pt; vertical-align: top; }
"""

MINIMAL_CSS = """
@page { size: A4; margin: 2.5cm 2.8cm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 9pt; line-height: 1.55; color: #333; }
h1 { font-size: 20pt; font-weight: 300; color: #111; text-align: left; margin: 0 0 2px 0; letter-spacing: 2px; text-transform: uppercase; }
h2 { font-size: 8.5pt; font-weight: 600; color: #888; text-transform: uppercase; letter-spacing: 2px; margin: 22px 0 6px 0; }
h3 { font-size: 9.5pt; font-weight: 600; color: #222; margin: 10px 0 1px 0; }
h4 { font-size: 8.5pt; font-weight: 400; color: #999; margin: 0 0 4px 0; }
p { margin: 2px 0 5px 0; color: #444; }
ul { margin: 2px 0 6px 0; padding-left: 14px; }
li { margin-bottom: 2px; color: #444; font-size: 9pt; }
strong { color: #111; font-weight: 600; }
em { color: #999; font-size: 8.5pt; }
a { color: #333; text-decoration: none; }
table { width: 100%; margin: 6px 0 2px 0; }
td { padding: 1px 0; font-size: 9pt; vertical-align: top; }
"""

EXECUTIVE_CSS = """
@page { size: A4; margin: 1.5cm 2cm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 10pt; line-height: 1.45; color: #1a1a2e; }
h1 { font-size: 26pt; font-weight: 700; color: #0f3460; text-align: center; margin: 0 0 4px 0; letter-spacing: 1.5px; }
h2 { font-size: 11pt; font-weight: 700; color: #fff; background-color: #0f3460; text-transform: uppercase; letter-spacing: 1px; margin: 16px 0 6px 0; padding: 5px 10px; }
h3 { font-size: 10.5pt; font-weight: 700; color: #16213e; margin: 10px 0 1px 0; }
h4 { font-size: 9.5pt; font-weight: 500; color: #533483; margin: 0 0 4px 0; }
p { margin: 2px 0 5px 0; color: #1a1a2e; }
ul { margin: 2px 0 6px 0; padding-left: 16px; }
li { margin-bottom: 3px; color: #1a1a2e; }
strong { color: #0f3460; font-weight: 700; }
em { color: #533483; font-style: italic; font-size: 9.5pt; }
hr { border: none; border-top: 2pt solid #0f3460; margin: 12px 0; }
a { color: #0f3460; text-decoration: none; }
table { width: 100%; margin: 6px 0 2px 0; }
td { padding: 1px 0; font-size: 10pt; vertical-align: top; }
"""

TEMPLATES = {
    "modern": {
        "name": "Modern",
        "description": "Clean black & white with right-aligned dates",
        "css": MODERN_CSS,
    },
    "classic": {
        "name": "Classic",
        "description": "Traditional serif with navy headers",
        "css": CLASSIC_CSS,
    },
    "minimal": {
        "name": "Minimal",
        "description": "Ultra-clean with maximum whitespace",
        "css": MINIMAL_CSS,
    },
    "executive": {
        "name": "Executive",
        "description": "Bold, high-impact for senior roles",
        "css": EXECUTIVE_CSS,
    },
}


def get_available_templates():
    """Returns list of available templates with metadata."""
    return [
        {"id": tid, "name": t["name"], "description": t["description"]}
        for tid, t in TEMPLATES.items()
    ]


def generate_pdf(
    markdown_content: str, output_path: str, template: str = "modern"
) -> str:
    """
    Converts markdown to a professionally styled PDF resume.
    """
    try:
        html_content = markdown.markdown(
            markdown_content, extensions=["tables", "sane_lists"]
        )

        # Post-process: right-align dates next to titles
        html_content = _post_process_html(html_content)

        css = TEMPLATES.get(template, TEMPLATES["modern"])["css"]

        styled_html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>{css}</style></head>
<body>{html_content}</body>
</html>"""

        with open(output_path, "wb") as pdf_file:
            pisa_status = pisa.CreatePDF(src=styled_html, dest=pdf_file)

        if pisa_status.err:
            logger.error(f"Error generating PDF: {pisa_status.err}")
            raise Exception("PDF generation failed")

        logger.info(f"PDF generated successfully at {output_path}")
        return output_path

    except Exception as e:
        logger.error(f"Error generating PDF: {e}")
        raise e
