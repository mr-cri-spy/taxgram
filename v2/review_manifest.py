"""Bind local reviewer decisions to the exact source documents for a case."""
import argparse
import json
import os
import re
from pathlib import Path


def source_manifest(docs):
    if not docs or any(d.get("role") != "input" for d in docs):
        raise ValueError("A nonempty source-only document set is required")
    hashes = [d.get("digest") for d in docs]
    if any(not isinstance(h, str) or not re.fullmatch(r"[0-9a-f]{64}", h)
           for h in hashes) or len(set(hashes)) != len(hashes):
        raise ValueError("Invalid or duplicate source digest")
    return sorted(hashes)


def validate_binding(review, docs):
    expected = source_manifest(docs)
    if not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip():
        raise ValueError("Document reviewer identity")
    manifest = review.get("source_manifest")
    if not isinstance(manifest, list) or manifest != expected:
        raise ValueError("Review source manifest missing or stale")


def main():
    from mfj_adapter import extract
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive")
    p.add_argument("output", help="New private review template path")
    p.add_argument("--basic", action="store_true")
    a = p.parse_args()
    try:
        docs = extract(a.archive)
        template = Path(__file__).with_name(
            "review-template.json" if a.basic else "extended-review-template.json")
        review = json.loads(template.read_text())
        review["source_manifest"] = source_manifest(docs)
        fd = os.open(a.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(review, f, indent=2)
            f.write("\n")
        print("Private review template created. Decisions remain unconfirmed.")
    except (ValueError, KeyError, OSError) as e:
        p.exit(1, "Template held: " + str(e) + "\n")


if __name__ == "__main__":
    main()
