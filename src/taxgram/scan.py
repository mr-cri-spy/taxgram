"""Local, single-page OCR. No transcript leaves the recognition step."""
import base64
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore

# Each slot is (source box, destination, printed heading).
SLOTS = {
    "W-2": (("1", "1a", "Wages, tips, other compensation"),
            ("2", "25a", "Federal income tax withheld")),
    "1099-INT": (("1", "2b", "Interest income"),),
    "1099-DIV": (("1a", "3b", "Total ordinary dividends"),
                 ("1b", "3a", "Qualified dividends")),
}
AMOUNT = re.compile(r"\$?(?:[0-9]{1,9}|[0-9]{1,3}(?:,[0-9]{3}){1,2})\.[0-9]{2}")
WORKER = BoundedSemaphore(1)


class ScanUnavailable(Exception):
    pass


def run_tool(command, data):
    """Use a fixed executable, private scratch space, bounded CPU and a wall timeout."""
    executable = shutil.which(command[0])
    limit = shutil.which("prlimit")
    if not executable or not limit:
        raise ScanUnavailable()
    args = [limit, "--as=805306368", "--cpu=12", "--fsize=8388608", "--",
            executable, *command[1:]]
    try:
        with TemporaryDirectory() as folder:
            result = subprocess.run(args, input=data, cwd=folder, timeout=18, check=True,
                                    env={"OMP_THREAD_LIMIT": "1", "HOME": folder, "TMPDIR": folder,
                                         "PATH": os.defpath, "LANG": "C.UTF-8"},
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if not result.stdout or len(result.stdout) > 8 * 1024 * 1024:
            raise ScanUnavailable()
        return result.stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise ScanUnavailable() from exc


def _words(tsv):
    lines = {}
    for line in tsv.splitlines()[1:]:
        parts = line.split("\t", 11)
        if len(parts) != 12 or parts[0] != "5" or not parts[11].strip():
            continue
        x, y, width, height = map(int, parts[6:10])
        score = max(0, min(100, int(float(parts[10]))))
        lines.setdefault(tuple(parts[1:5]), []).append(
            (parts[11].strip(), score, [x, y, width, height]))
    return list(lines.values())


def _label(text):
    return re.sub("[^a-z0-9]+", " ", text.lower()).strip()


def classify(tsv):
    """Only map uniquely labeled amounts. Missing or ambiguous boxes stay unresolved."""
    lines = _words(tsv)
    plain = [" ".join(w[0] for w in row) for row in lines]
    text = "\n".join(plain).upper().replace("–", "-").replace("—", "-")
    text = re.sub(r"\bFORM(?=1099|W-?2)", "FORM ", text)
    kinds = set(re.findall(r"\b(?:W-?2C?|1099[- ]?[A-Z]{3,4})\b", text))
    forms = {re.sub(r"^1099[- ]?", "1099-", s).replace("W2", "W-2") for s in kinds}
    years = set(re.findall(r"(?<![\d.,$])20\d{2}(?![\d.,])", text))
    kind = next(iter(forms)) if len(forms) == 1 else None
    if kind not in SLOTS or years != {"2025"} or re.search(r"\b(?:VOIDED|REVISED|CORRECTED)\b", text):
        return {"form": None, "fields": [], "ready": False,
                "note": "Check the form, year and correction status manually."}
    fields = []
    for box, target, heading in SLOTS[kind]:
        label = _label(heading)
        matches = []
        for i, row in enumerate(lines):
            # Allow merged heading words and a small set of label glyph variants.
            # Never substitute letters or punctuation inside the amount itself.
            heading_text = re.sub(r"(?i)^((?:box\s*)?)[lI|\]](?=[ab]?[ .:])", r"\g<1>1", plain[i])
            normalized = _label(heading_text).replace(" ", "").removeprefix("box")
            if not normalized.startswith(box + label.replace(" ", "")):
                continue
            candidates = [w for w in row if AMOUNT.fullmatch(w[0])]
            # Never read a signed amount as positive, or borrow a neighboring box.
            if re.search(r"[-−(]", heading_text) or len(candidates) > 1:
                matches.append(None)
                continue
            if candidates:
                prefix = heading_text.rsplit(candidates[0][0], 1)[0]
                if (row[-1] != candidates[0] or
                        _label(prefix).replace(" ", "").removeprefix("box") != box + label.replace(" ", "")):
                    matches.append(None)
                    continue
            if not candidates and normalized == box + label.replace(" ", "") and i + 1 < len(lines):
                below = lines[i + 1]
                if len(below) == 1 and AMOUNT.fullmatch(below[0][0]):
                    x, y, _, h = row[0][2]
                    xx, yy, _, _ = below[0][2]
                    if 0 < yy - y <= 4 * h and abs(xx - x) <= 7 * h:
                        candidates = below
            matches.append(candidates[0] if len(candidates) == 1 else None)
        value = matches[0] if len(matches) == 1 else None
        fields.append(dict(box=box, line=target, label=heading,
                           cents=int(re.sub(r"[^0-9]", "", value[0])) if value else None,
                           confidence=value[1] if value else None, bounds=value[2] if value else None))
    complete = all(f["cents"] is not None for f in fields)
    return dict(form=kind, fields=fields, ready=complete, note="" if complete else
                "A box is missing or ambiguous. Keep this document under manual review.")


def recognize(pdf):
    if len(pdf) > 20 * 1024 * 1024 or not WORKER.acquire(blocking=False):
        raise ScanUnavailable()
    try:
        image = run_tool(["pdftoppm", "-f", "1", "-l", "1", "-singlefile", "-scale-to",
                          "2000", "-png", "-"], pdf)
        if not image.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ScanUnavailable()
        width, height = struct.unpack(">II", image[16:24])
        raw = run_tool(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6", "tsv"], image)
        result = classify(raw.decode("utf-8", "replace"))
        result.update(page=1, width=width, height=height, engine="Tesseract / English")
        result["fingerprint"] = hashlib.sha256(
            hashlib.sha256(pdf).digest() + json.dumps(result, sort_keys=True).encode()
        ).hexdigest()
        result["image"] = base64.b64encode(image).decode("ascii")
        return result
    finally:
        WORKER.release()


def verified_facts(scan, amounts):
    if not scan["ready"] or set(amounts) != {f["line"] for f in scan["fields"]}:
        raise ValueError("Verify all mapped boxes")
    if any(type(v) is not int or not 0 <= v <= 99_999_999_999 for v in amounts.values()):
        raise ValueError("Invalid amount")
    if scan["form"] == "1099-DIV" and amounts["3a"] > amounts["3b"]:
        raise ValueError("Check dividend amounts")
    return {f["line"]: dict(box=f["box"], cents=amounts[f["line"]], page=1,
                            origin="reviewed scan") for f in scan["fields"]}
