"""Generate a fictional image-only PDF for the exercise and integration tests."""
from functools import lru_cache
import zlib

from .scan import run_tool, recognize


def _pdf(page, resources, contents, extra):
    def stream(attrs, data):
        return b"<<" + attrs + b" /Length %d>>\nstream\n" % len(data) + data + b"\nendstream"
    objects = [b"<</Type /Catalog /Pages 2 0 R>>",
               b"<</Type /Pages /Count 1 /Kids [3 0 R]>>",
               b"<</Type /Page /Parent 2 0 R /MediaBox [0 0 " + page + b"] /Resources <<" +
               resources + b">> /Contents 4 0 R>>", stream(b"", contents),
               stream(*extra) if isinstance(extra, tuple) else extra]
    data = b"%PDF-1.4\n"
    offsets = []
    for idx, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += b"%d 0 obj\n" % idx + obj + b"\nendobj\n"
    pos = len(data)
    data += b"xref\n0 6\n0000000000 65535 f \n"
    data += b"".join(b"%010d 00000 n \n" % n for n in offsets)
    return data + b"trailer\n<</Root 1 0 R /Size 6>>\nstartxref\n%d\n%%%%EOF\n" % pos


def sample_pdf(lines=None):
    rows = lines or ["Form W-2     2025", "Wage and Tax Statement", "FICTIONAL TRAINING COPY",
                     "1  Wages, tips, other compensation     52,500.00",
                     "2  Federal income tax withheld             5,100.00"]
    commands = ["0.24 G 1 w 20 20 520 285 re S", "20 162 m 540 162 l S", "20 96 m 540 96 l S"]
    for text, y, size in zip(rows, [265, 230, 191, 123, 57], [24, 16, 12, 18, 18]):
        commands.append(f"BT /F {size} Tf 40 {y} Td ({text}) Tj ET")
    original = _pdf(b"560 325", b"/Font <</F 5 0 R>>", "\n".join(commands).encode(),
                    b"<</Type /Font /Subtype /Type1 /BaseFont /Helvetica>>")
    pgm = run_tool(["pdftoppm", "-singlefile", "-r", "160", "-gray", "-"], original)
    _, size, _, pixels = pgm.split(b"\n", 3)
    w, h = size.split()
    image = (b"/Type /XObject /Subtype /Image /ColorSpace /DeviceGray /BitsPerComponent 8 "
             b"/Filter /FlateDecode /Width " + w + b" /Height " + h, zlib.compress(pixels))
    return _pdf(b"560 325", b"/XObject <</Scan 5 0 R>>", b"q 560 0 0 325 0 0 cm /Scan Do Q", image)


@lru_cache(maxsize=1)
def example():
    return recognize(sample_pdf())
