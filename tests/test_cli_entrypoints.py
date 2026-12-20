from pathlib import Path
import tomllib


def test_irs_ingestion_and_tax_table_cli_entrypoints_are_registered() -> None:
    project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    scripts = project["project"]["scripts"]
    assert scripts["taxgram-ingest-irs"] == "taxgram.cli:main"
    assert scripts["taxgram-tax-table"] == "taxgram.tax_table_cli:main"
