from taxgram.exercise_server import sample_schedules
from taxgram.private_case import supplement, support_review


def test_schedule_comparisons_are_isolated():
    for revised in (True, False):
        d = sample_schedules(revised=revised, support=True)
        assert [r["difference"] for r in d["support"]] == [-20000, 0, 0]
        assert d["graph"]["nodes"]["1040 9"]["value"] is None
        assert d["graph"]["income"]["scenario"] == 9660000
        assert not d["graph"]["nodes"]["A 11"]["impact"]
        assert d["actions"][-1]["request"] is None
        docs = d["documents"]
        gift = next(doc for doc in docs if doc["form"]=="Contribution")
        other = dict(gift, revision=100, decision="pending")
        assert support_review(docs+[other])[0]["candidate"] is None
        other["decision"]="include"
        assert support_review(docs+[other])[0]["candidate"] == 90000
        other["decision"]="exclude"
        assert support_review(docs+[other])[0]["candidate"] == 45000


def test_receipts_fail_closed():
    page = "PRESCRIPTION RECEIPT\nDate Filled:\n04/04/2025\nYOU PAY:\n$19.01\n"
    def read(pages):
        return supplement("Medical","input",{},pages)
    rows = read([page, page.replace("$19.01", "$20.00")])
    assert [(r["page"],r["cents"]) for r in rows]==[(1,1901),(2,2000)]
    assert not read([page,page.replace("2025","2024")])
    assert not read([page+"YOU PAY: $20.00"])
    assert not read([page.replace("$19.01","$19.012")])
    assert not read([page.replace("04/04","02/30")])
    assert not supplement("Medical","reference",{},[page])


def test_roles_and_years():
    fields={"f1_23[0]":"700"}
    for role,year in [("input","2025"),("reference","2024")]:
        assert not supplement("SCHEDULE A",role,fields,["Itemized Deductions "+year])
    assert not supplement("FORM 1098","input",{"f2_11[0]":"25"},["Mortgage Interest Statement 2025"])
    assert not supplement("FORM 5498-SA","input",{"f1_21[0]":"100"},["Total contributions 2025"])
    assert not supplement("Contribution","input",{},["OFFICIAL DONATION RECEIPT Donation Amount $50.00"])
