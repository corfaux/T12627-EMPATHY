import json
from speech_feedback import contracts as c


def test_stubs_are_json_serialisable():
    for obj in (c.stub_m2("a"), c.stub_m3("a"), c.stub_rules()):
        json.dumps(obj)


def test_stub_indicator_is_valid():
    assert c.stub_rules()["indicator"] in c.INDICATORS
