import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from check import check

EX = os.path.join(os.path.dirname(__file__), "..", "examples")
read = lambda n: open(os.path.join(EX, n)).read()
verdicts = lambda n, **k: [c["verdict"] for c in check(read("policy.txt"), read(n), **k)["claims"]]


def test_supported():
    assert verdicts("supported.txt") == ["supported"]

def test_unsupported():
    assert verdicts("unsupported.txt") == ["unsupported"]

def test_partial():
    assert verdicts("partial.txt") == ["partial"]

def test_contradicts():
    assert verdicts("contradicts.txt") == ["contradicted", "contradicted"]

def test_off_topic():
    assert verdicts("offtopic.txt") == ["off_topic"]

def test_missing_facts():
    miss = check(read("policy.txt"), read("supported.txt"), find_missing=True)["missing"]
    assert any("5 business days" in m for m in miss)
    assert not any("30 days" in m for m in miss)
