"""Exercise the HTTP response using the existing isolated client fixture."""

import codecs
import csv
import io
import json

import pytest

FIELDS = ["type", "name", "amount", "status", "details"]
EXPORT = "/api/business/export.csv"


def test_empty_export_download(client):
    response = client.get(EXPORT)
    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == "text/csv"
    assert (
        response.headers["content-disposition"]
        == 'attachment; filename="luna-business.csv"'
    )
    assert response.content == codecs.BOM_UTF8 + b"type,name,amount,status,details\r\n"


@pytest.fixture
def sales(client):
    expected = []
    for i, prefix in enumerate("=+-@"):
        name = prefix + 'Coffee, "large"\nrefill'
        currency = "USD" if i % 2 else "XCD"
        price = 1.5 + i
        response = client.post(
            "/api/business/sales",
            json={
                "item_name": name,
                "unit_price": price,
                "quantity": 2,
                "currency": currency,
            },
        )
        assert response.status_code == 200
        expected.append(
            {
                "type": "sale",
                "name": "'" + name,
                "amount": f"{2 * price:.2f}",
                "status": currency,
                "details": f"qty=2.0;price={price}",
            }
        )
    response = client.get(EXPORT)
    assert response.status_code == 200
    return expected, response.content


def test_sales_escape_formulas_and_preserve_currency(sales):
    expected, payload = sales
    assert payload.startswith(codecs.BOM_UTF8)
    reader = csv.DictReader(
        io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True
    )
    assert reader.fieldnames == FIELDS
    assert sorted(reader, key=lambda row: row["name"]) == sorted(
        expected, key=lambda row: row["name"]
    )


def test_sales_reconcile_by_currency_and_name(sales, tmp_path):
    """Optional independent file check. Install rowfox==0.7.7 to enable."""
    pytest.importorskip("rowfox", minversion="0.7.7")
    from rowfox import core

    expected, payload = sales
    source, target = tmp_path / "sales.json", tmp_path / "download.csv"
    source.write_text(json.dumps(expected[::-1]), encoding="utf-8")
    target.write_bytes(payload)
    # Names are unique within each currency in this fixture only.
    report = core.compare_files(source, target, ["status", "name"], [])
    assert report["status"] == "PASS", report["findings"]
