import os
import secrets

from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile

from app.core import storage
from app.core.transactions import parse_csv, totals

app = FastAPI(title="Transaction Ingestion Platform")
MAX_BYTES = 5 * 1024 * 1024


def require_key(x_api_key: str = Header("")) -> None:
    """Enforced only when API_KEY is set (always, in the cluster)."""
    expected = os.environ.get("API_KEY")
    if expected and not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "invalid API key")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/upload", status_code=201, dependencies=[Depends(require_key)])
def upload(file: UploadFile) -> dict[str, str | int]:
    try:
        data = file.file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "file too large")
        text = data.decode("utf-8-sig")
        rows = parse_csv(text)
    except ValueError as error:  # includes UnicodeDecodeError
        raise HTTPException(400, str(error)) from None
    return {"key": storage.save_upload(text), "rows": len(rows)}


@app.get("/totals", dependencies=[Depends(require_key)])
def get_totals() -> dict[str, str]:
    result = totals(storage.load_transactions())
    return {customer: f"{total:.2f}" for customer, total in result.items()}
