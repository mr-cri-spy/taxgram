"""Regenerate with python scripts/import_single.py DIR containing the official IRS-prior PDFs."""
from pathlib import Path
import subprocess
import sys
import re
import hashlib

def extract(pdf, start):
    text = subprocess.check_output(["pdftotext", "-f", str(start), "-l", str(start+11),
                                    "-raw", str(pdf), "-"]).decode()
    rows = {}
    for page, body in enumerate(text.split("\f"), start):
        if page == start:
            body = body[body.index("0 5 0 0 0 0"):]
        for line in body.splitlines():
            if not re.fullmatch(r"[\d, ]+",line) or len(line.split())!=6:
                continue
            low,high,single,_,separate,_=map(int,line.replace(",","").split())
            assert low not in rows and low<high and single==separate, line
            rows[low]=(high,single,page)
    prev=0
    for low,(high,tax,page) in sorted(rows.items()):
        assert low==prev,(prev,low)
        prev=high
    assert prev==100000
    return rows

if __name__=="__main__":
    root=Path(sys.argv[1])
    output=['"""Generated Single column for 2025 and 2026. Values in whole USD."""','TABLES = {']
    for year,name,start in [(2025,'i1040gi--2025',68),(2026,'p1040--2026',2)]:
        pdf=root/(name+'.pdf')
        rows=extract(pdf,start)
        print(year,len(rows))
        output.extend([f"    # https://www.irs.gov/pub/irs-prior/{pdf.name}",
                       "    # SHA256 "+hashlib.sha256(pdf.read_bytes()).hexdigest(),f"    {year}: ["])
        for low,(high,tax,page) in sorted(rows.items()):
            output.append(f"        ({low},{high},{tax},{page}),")
        output.append("    ],")
    Path("src/taxgram/single_tables.py").write_text("\n".join(output+["}",""]))
