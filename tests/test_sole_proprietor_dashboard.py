"""A sole proprietor can review and export the books without a corporate filing."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from komptine.accounts import add_account
from komptine.api import create_app
from komptine.company import set_company
from komptine.db import get_connection, init_db
from komptine.journal import JournalEntryLine, create_journal_entry
from tests.synthetic import valid_vat


@pytest.fixture
def web(tmp_path, monkeypatch):
    db = tmp_path / "books.db"
    db.touch()
    monkeypatch.setenv("KOMPTINE_DB_PATH", str(db))
    monkeypatch.setenv("KOMPTINE_AUTH", "0")
    conn = get_connection()
    try:
        init_db(conn)
        set_company(
            conn,
            {"name": "Exemple", "legal_form": "PP", "enterprise_number": valid_vat(1)[2:]},
            username="tester",
        )
        add_account(conn, "550", "Bank", "asset")
        add_account(conn, "700", "Sales", "income")
        create_journal_entry(
            conn,
            "2025-03-15",
            "OD",
            "Sale",
            [
                JournalEntryLine("550", Decimal("120"), Decimal("0")),
                JournalEntryLine("700", Decimal("0"), Decimal("120")),
            ],
        )
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(), base_url="http://127.0.0.1:8000") as client:
        yield client


def test_books_and_year_end_stay_available_without_corporate_prompts(web):
    for path, expected in (
        ("", "/dashboard/vat?"),
        ("pnl", "Before personal income tax"),
        ("pnl-by-year", "Before personal income tax"),
        ("pnl-by-entity", "Before personal income tax"),
        ("balance-sheet", "Balance sheet"),
        ("year-end", "/fiscal-periods/close"),
        ("vehicles", "Vehicle Register"),
        ("vat", "VAT"),
        ("fixed-assets", "Register"),
        ("explications", "Excel"),
        ("export", "/export/saft.xml"),
    ):
        response = web.get(f"/dashboard/{path}?year=2025")
        assert response.status_code == 200, (path, response.text[:200])
        assert expected in response.text, path
        if path == "export":
            assert "/export/workbook.zip" in response.text
        for marker in (
            "BizTax",
            "275U",
            "275F",
            "tax provision",
            "After estimated tax",
            "/dashboard/biztax",
            "/dashboard/tax-advice",
            "/fiscal-periods/bnb/",
            "annual-accounts.xbrl",
            "NBB Annual Accounts",
        ):
            assert marker not in response.text, (path, marker)


def test_books_only_messages_follow_the_language_of_the_page(web):
    for language, result, form in (
        ("fr", "Avant impôt des personnes physiques", "indépendants en personne physique"),
        ("nl", "Vóór personenbelasting", "eenmanszaken"),
    ):
        web.cookies.set("komptine_lang", language)
        assert result in web.get("/dashboard/pnl?year=2025").text
        assert form in web.get("/dashboard/biztax?year=2025").json()["detail"]


def test_direct_links_and_form_posts_cannot_start_a_corporate_filing(web):
    for path in (
        "biztax",
        "biztax.pdf",
        "biztax/fill-sheet",
        "enrolled-tax",
        "tax-advice",
        "dna",
        "form-275f",
        "form-275f.pdf",
        "form-275f.xlsx",
        "form-275u",
        "form-275u.pdf",
        "form-275u.xlsx",
        "export/annual-accounts.xbrl",
        "export/annual-accounts.html",
    ):
        response = web.get(f"/dashboard/{path}?year=2025")
        assert response.status_code == 409, path
        assert "sole proprietor" in response.text
    for path in (
        "biztax/filing/IV",
        "biztax/filing/sme-rate",
        "biztax/filing/loss-deduction",
        "biztax/filing/va-majoration",
        "enrolled-tax",
        "enrolled-tax/write-off",
        "enrolled-tax/write-off/delete",
        "export/filing/identification",
        "export/debt-maturity",
        "export/debt-maturity/clear",
        "export/prior-xbrl",
        "export/prior-xbrl/clear",
    ):
        response = web.post(f"/dashboard/{path}", data={"year": "2025"})
        assert response.status_code == 409, path
