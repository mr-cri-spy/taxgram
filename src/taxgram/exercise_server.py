"""Isolated exercise deployment with no document or account routes."""
from fastapi import FastAPI
from fastapi.responses import FileResponse
from .field_lab import router, inspect_field

app = FastAPI(title="TaxGram | Synthetic Form 1040")
app.include_router(router)


@app.get("/", include_in_schema=False)
@app.get("/trace.html", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse("trace.html", headers={"Cache-Control": "no-store"})


@app.get("/health")
def health() -> dict:
    checks = [inspect_field(y, "run")["values"][k] == v for y, k, v in
              [(2025, "24", 4895), (2026, "24a", 4843)]]
    if not all(checks):
        raise RuntimeError("Exercise self-check failed")
    return {"status": "ok", "scope": "synthetic-only", "years": [2025, 2026]}
