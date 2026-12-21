from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from taxgram.exercise_server import app, sample_schedules
from taxgram.investigation import Scenario, investigate


def test_two_branches_and_independent_evidence():
    original = sample_schedules(support=True)
    saved = deepcopy(original)
    request = Scenario(snapshot=original["lab"]["snapshot"], source="1/path/basis",
                       first=600000, second=500000)
    result = investigate(original,request)
    assert original==saved
    assert result["income"]==[9660000,9610000,9710000]
    assert result["rows"][-1]["line"]=="1040 7a"
    assert result["rows"][-1]["values"]==[375000,325000,425000]
    assert "1040 9" in result["holds"]
    assert "1040 8" in result["holds"]
    assert investigate(original,request)==result


def test_reference_snapshot_rejection_and_limits():
    with TestClient(app) as c:
        report = c.get("/sample/schedules?support=true").json()
        path="/sample/investigate"
        body=dict(snapshot=report["lab"]["snapshot"],source="1/path/basis",first=0,second=2000000)
        result=c.post(path,json=body).json()
        assert result["income"][2] is None
        assert result["income"][1]==10210000
        assert c.post(path+"?revised=true",json=body).status_code==409
        for edit in [{"source":"10/fact/1a"},{"first":-1},{"second":True},{"first":1.1},
                     {"first":100000000000},{"client":"other"}]:
            assert c.post(path,json={**body,**edit}).status_code==422
        assert c.get("/sample/schedules?support=true").json()==report


@pytest.mark.parametrize("source,first,second,delta", [
    ("11/fact/1a",5400000,5400001,1),
    ("12/fact/2b",10000,20000,10000),
    ("11/fact/25a",1,2,0),
    ("3/fact/3a",10000,20000,0),
    ("13/support/0",50000,60000,0),
    ("4/path/1",0,10000,10000),
])
def test_scoped_effect(source, first, second, delta):
    report=sample_schedules(support=True)
    result=investigate(report,Scenario(snapshot=report["lab"]["snapshot"],
                       source=source,first=first,second=second))
    assert result["income"][2]-result["income"][1]==delta
