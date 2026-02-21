from core.accuracy import extract_json_object, should_verify


def test_extract_json_object():
    txt = 'blah {"supported": true, "issues": []} trailing'
    obj = extract_json_object(txt)
    assert obj is not None
    assert obj["supported"] is True


def test_extract_json_object_none():
    assert extract_json_object("no json here") is None


def test_should_verify():
    assert should_verify(used_rag=True, used_web=False, enable_thinking=False) is True
    assert should_verify(used_rag=False, used_web=True, enable_thinking=False) is True
    assert should_verify(used_rag=False, used_web=False, enable_thinking=True) is True
    assert should_verify(used_rag=False, used_web=False, enable_thinking=False) is False
