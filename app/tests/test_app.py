from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core import storage
from app.core.transactions import dedupe, parse_csv, report_csv, totals
from app.jobs import report

CSV = """transaction_id,customer_id,amount,date
t1,alice,0.10,2026-12-01
t2,alice,0.20,2026-12-01
t2,alice,0.20,2026-12-01
t3,bob,5.00,2026-12-02
"""


@pytest.fixture
def files(monkeypatch):
    store = {}
    monkeypatch.setattr(storage, "put", store.__setitem__)
    monkeypatch.setattr(storage, "read_uploads",
                        lambda: [v for k, v in sorted(store.items()) if k.startswith("uploads/")])
    return store


def test_dedupe_and_decimal_totals():
    assert totals(dedupe(parse_csv(CSV))) == {"alice": Decimal("0.30"), "bob": Decimal("5.00")}


def test_report_orders_by_total():
    assert report_csv(dedupe(parse_csv(CSV))) == "customer_id,total\nbob,5.00\nalice,0.30\n"


@pytest.mark.parametrize("row", ["t1,a,abc,2026-12-01", "t1,a,1.234,2026-12-01",
                                 "t1,a,NaN,2026-12-01", "t1,a,1,01/12/2026", "t1,,1,2026-12-01"])
def test_bad_rows_rejected(row):
    with pytest.raises(ValueError):
        parse_csv(f"transaction_id,customer_id,amount,date\n{row}\n")


def test_upload_totals_and_report(files):
    client = TestClient(app)
    for _ in range(2):  # uploading twice must not double the totals
        assert client.post("/upload", files={"file": ("t.csv", CSV)}).status_code == 201
    assert client.get("/totals").json() == {"alice": "0.30", "bob": "5.00"}
    report.main()
    assert any(k.startswith("reports/customers-") for k in files)


def test_bad_upload_not_stored(files):
    response = TestClient(app).post("/upload", files={"file": ("t.csv", "nope\n1\n")})
    assert response.status_code == 400
    assert not files


def test_api_key_enforced(files, monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    client = TestClient(app)
    assert client.get("/totals").status_code == 401
    assert client.get("/totals", headers={"X-API-Key": "secret"}).status_code == 200
