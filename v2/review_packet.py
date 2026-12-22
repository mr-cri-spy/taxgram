"""Create a private source-only review packet. No reference return is read.

A packet contains financial amounts and source hashes. Keep it off public
services. Candidate totals are observations, never approved deductions.
"""
import argparse
import json
import os
from collections import Counter
from pathlib import Path
from mfj_adapter import extract
from review_manifest import source_manifest

TOPICS = (
    ("rental", "What portion of the rental loss is allowable?",
     ("SCHEDULE K-1",), "https://www.irs.gov/instructions/i8582",
     "Obtain outside basis, at-risk and passive activity records, prior losses and participation."),
    ("hsa", "What HSA contribution is deductible for each spouse?",
     ("FORM 5498-SA", "W-2"), "https://www.irs.gov/instructions/i8889",
     "Confirm monthly coverage, employer contributions, contribution year, distributions and any excess."),
    ("charity", "Do the gift receipt and annual statement overlap?",
     ("Contribution",), "https://www.irs.gov/publications/p526",
     "Match individual gifts to the annual statement and verify substantiation and applicable limits."),
    ("medical", "Which medical expenses were paid and unreimbursed?",
     ("Medical",), "https://www.irs.gov/publications/p502",
     "Match receipts to EOBs and reimbursements; exclude HSA-funded expenses and duplicates."),
    ("itemization", "Which deduction method is supported?",
     ("FORM 1098", "Property tax", "Contribution", "Medical"), "https://www.irs.gov/instructions/i1040sca",
     "Verify mortgage eligibility, taxes paid, age and blindness, and applicable limits."),
    ("qbi", "Which business amounts qualify for QBI?",
     ("SCHEDULE K-1",), "https://www.irs.gov/instructions/i8995",
     "Obtain QBI statements, classification, allocable deductions and carryovers."),
    ("credits", "Which credits and additional deductions apply?",
     ("W-2", "SCHEDULE K-1"), "https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",
     "Confirm dependents, eligibility, income limits and additional deduction documentation."),
    ("payments", "Are all payments and withholding accounted for?",
     ("W-2", "1099-INT", "1099-DIV", "FORM 1099-B"), "https://www.irs.gov/instructions/i8959",
     "Confirm other withholding, estimated payments and Additional Medicare withholding."),
    ("source", "Are all records current, distinct and correctly assigned?",
     ("W-2", "SCHEDULE K-1", "FORM 1099-B"), "https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf",
     "Resolve corrected documents, ownership, trade-date discrepancies and other income."),
)

PAID_LABELS = {"Clinic payment", "Prescription charge", "Optical charge"}


def packet(docs):
    manifest = source_manifest(docs)
    observations = []
    for doc in docs:
        for index, obs in enumerate(doc.get("observations", [])):
            if type(obs.get("cents")) is not int or obs["cents"] < 0:
                raise ValueError("Invalid source observation")
            observations.append({
                "document": doc["revision"], "digest": doc["digest"],
                "form": doc["form"], "index": index, **obs,
            })
    paid = [o for o in observations if o["label"] in PAID_LABELS]
    eob = [o for o in observations if o["label"] == "EOB responsibility only"]
    gifts = [o for o in observations if o["label"] == "Gift"]
    decisions = []
    for key, question, forms, source, request in TOPICS:
        decisions.append({
            "id": key, "question": question, "source": source,
            "documents": [{"revision": d["revision"], "form": d["form"],
                           "sha256": d["digest"]} for d in docs if d["form"] in forms],
            "request": request, "status": "review required",
            "reviewer": None, "resolution": None, "evidence": [],
        })
    return {
        "year": 2025, "status": "review required", "filing_ready": False,
        "source_manifest": manifest, "document_types": dict(Counter(d["form"] for d in docs)),
        "observations": observations, "decisions": decisions,
        "candidate_reconciliation": {
            "medical_receipt_total_cents": sum(o["cents"] for o in paid),
            "eob_excluded_total_cents": sum(o["cents"] for o in eob),
            "medical_status": "Unverified receipts only. Reconcile overlap and reimbursements.",
            "gift_observations_cents": [o["cents"] for o in gifts],
            "gift_status": "Overlap and eligibility unresolved. Do not sum automatically.",
        },
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive")
    p.add_argument("private_output")
    args = p.parse_args()
    try:
        result = packet(extract(args.archive))
        fd = os.open(args.private_output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
        print("Private review packet created. All decisions remain unapproved.")
    except (ValueError, KeyError, OSError) as exc:
        p.exit(1, "Packet held: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
