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


@app.get("/clients.html", include_in_schema=False)
def sample_alias():
    from fastapi.responses import RedirectResponse
    return RedirectResponse("/sample")


@app.get("/sample", include_in_schema=False)
def sample_page() -> FileResponse:
    return FileResponse("clients.html", headers={"Cache-Control": "no-store"})


@app.get("/sample/review")
def sample_review(second: bool = False, original: bool = False, corrected: bool = False,
                  omit_original: bool = False, omit_corrected: bool = False):
    """Two fictitious clients. No files or client identifiers accepted."""
    from .private_case import preview
    records = {}
    decisions = {}
    rows = [
        ("W-2", "Original wages", {"1a": ("1", 52000), "25a": ("2", 5100)}),
        ("W-2", "Corrected wages", {"1a": ("1", 52500), "25a": ("2", 5100)}),
        ("1099-INT", "Bank interest", {"2b": ("1", 310)}),
        ("1099-DIV", "Dividend statement", {"3a": ("1b", 200), "3b": ("1a", 360)}),
        ("1040", "Preparer copy", {k: (k, v) for k, v in
                                 zip(("1a","25a","2b","3a","3b"), (52500,5100,310,200,360))}),
    ]
    for i, (form, filename, values) in enumerate([] if second else rows, 1):
        key = f"demo{i}"
        records[key] = dict(revision=i, digest=key, role="reference" if i == 5 else "input",
                            form=form, filename=filename, recorded_at="Synthetic",
                            facts={k: dict(box=b, cents=v*100) for k,(b,v) in values.items()})
        if i <= 2:
            if (omit_original, omit_corrected)[i-1]:
                decisions[key] = "exclude"
            elif (original, corrected)[i-1]:
                decisions[key] = "include"
    return preview("Sample B" if second else "Sample A", records, decisions)
