from types import SimpleNamespace

from taxgram.exercise_server import sample_schedules
from taxgram.private_case import checklist, closing_review, voucher_amount


def test_voucher_amount_region():
    text = "Form 1040-V Payment Voucher 2025 Dollars check or money order"
    def read(tokens, source=text):
        def render(visitor_text):
            for token,x,y in tokens:
                visitor_text(token,[1,0,0,1,0,0],[1,0,0,1,x,y])
        return voucher_amount(SimpleNamespace(rotation=0,mediabox=SimpleNamespace(width=612,height=792),
                                              extract_text=render),source)
    data = [("Dollars",500,177),("1,200",470,165),("777",250,165)]
    assert read(data)==120000
    assert read(data,text.replace("2025","2024")) is None
    assert read(data+[("300",490,165)]) is None
    assert read(data[1:]) is None
    assert read([data[0],("123456789",460,165)]) is None


def test_checklist_validation():
    pages=["Rev. November 2024 Due Diligence Checklist CTC/ACTC/ODC","Do you certify"]
    def widget(key,value):
        entry={"/T":key,"/V":value,"/AS":value,"/FT":"/Btn"}
        return SimpleNamespace(get_object=lambda:entry)
    first=[widget(f"c1_{i}[0]","/1" if i==2 else "/Off") for i in range(1,5)]
    second=[widget("c2_9[0]","/1"),widget("c2_9[1]","/Off")]
    pdf=SimpleNamespace(pages=[{"/Annots":first},{"/Annots":second}])
    assert checklist(pdf,pages)==dict(year_verified=False,claims=["CTC/ACTC/ODC"],certification="Yes")
    first.append(widget("f1_1[0]","25"))
    assert checklist(pdf,pages)["year_verified"]
    second[1]=widget("c2_9[1]","/1")
    assert checklist(pdf,pages)["certification"]=="Conflicting"
    second[0].get_object()["/AS"]="/Off"
    assert checklist(pdf,pages) is None


def test_reference_and_exclusion():
    report=sample_schedules(support=True)
    assert report["closing"][0]["difference"]==15000
    assert report["graph"]["income"]["scenario"]==9660000
    docs=report["documents"]
    v=next(d for d in docs if d["form"]=="1040-V")
    assert closing_review(docs+[dict(v,revision=100)])[0]["difference"] is None
    assert all(a["request"] is None for a in report["actions"] if a["key"].startswith(("voucher","checklist")))
    v["decision"]="exclude"
    assert [r["kind"] for r in closing_review(docs)]==["checklist"]
