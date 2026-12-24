import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pdf_report import generate_report

ANSWER = "Use MFA \u2014 it\u2019s \u201ckey\u201d:\n\u2022 Patch monthly \u2265 95%\n\u2022 Budget \u20ac5k"


@pytest.mark.parametrize("text", [ANSWER, "Emoji \U0001f6e1\ufe0f and \u4e2d\u6587", "", "x" * 500])
def test_report_accepts_any_text(text):
    pdf = generate_report("abc", [{"role": "user", "content": text}, {"role": "assistant", "content": text}])
    assert pdf.startswith(b"%PDF")


def _run_app(messages):
    with patch("agent.agent.MCPAgent", MagicMock()), patch("chat_history.ChatHistory") as history:
        history.new_session_id.return_value = "test1234"
        app = AppTest.from_file(str(ROOT / "main.py"), default_timeout=30)
        app.session_state["messages"] = messages
        return app.run()


def test_chat_page_loads_with_typographic_characters():
    app = _run_app([{"role": "assistant", "content": ANSWER}])
    assert not app.exception
    assert not app.sidebar.warning


def test_chat_page_survives_pdf_failure():
    with patch("pdf_report.generate_report", side_effect=RuntimeError("boom")):
        app = _run_app([{"role": "assistant", "content": "hello there"}])
    assert not app.exception
    assert "PDF" in app.sidebar.warning[0].value
    assert any("hello there" in m.value for m in app.markdown)
