from datetime import datetime, timezone
from pathlib import Path

from fpdf import FPDF

# The built-in PDF fonts can't render dashes, curly quotes or bullets.
_FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"
_FONT = "DejaVu"


def generate_report(session_id: str, messages: list[dict]) -> bytes:
    pdf = FPDF()
    pdf.add_font(_FONT, "", _FONT_DIR / "DejaVuSans.ttf")
    pdf.add_font(_FONT, "B", _FONT_DIR / "DejaVuSans-Bold.ttf")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_font(_FONT, "B", 16)
    pdf.cell(0, 10, "Cybersecurity Assessment Report", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font(_FONT, size=9)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    pdf.cell(0, 6, f"Session: {session_id}  |  Generated: {ts}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(4)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(6)

    for msg in messages:
        role = msg["role"]
        content = msg.get("content", "")

        if role == "user":
            pdf.set_font(_FONT, "B", 10)
            pdf.set_text_color(30, 80, 180)
            pdf.cell(0, 5, "User:", new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font(_FONT, "B", 10)
            pdf.set_text_color(20, 120, 60)
            pdf.cell(0, 5, "Assistant:", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font(_FONT, size=10)
        pdf.set_text_color(40, 40, 40)
        pdf.multi_cell(0, 5, content)
        pdf.ln(3)

    return bytes(pdf.output())