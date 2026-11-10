import copy
import json

from qmem.schema import read_jsonl, validate_record, validate_records

GOOD = {
    "code": "steane", "basis": "Z", "rounds": 3, "p": 0.01, "correction": True,
    "shots": 10000, "logical_failures": 27, "seed": 12345,
    "simulator": "qiskit-aer", "simulator_version": "0.18.2", "config_id": "first-half-abcdef12",
    "num_data_qubits": 7, "num_check_qubits": 6, "gate_counts": {"cx": 72, "h": 36},
    "decoder": "lookup", "readout_weight": 3,
}


def bad(**changes):
    rec = copy.deepcopy(GOOD)
    for k, v in changes.items():
        if v is KeyError:
            rec.pop(k)
        else:
            rec[k] = v
    return validate_record(rec)[0]


def test_good_record():
    errors, warnings = validate_record(GOOD)
    assert errors == [] and warnings == []


def test_errors_are_caught():
    assert bad(shots=KeyError)
    assert bad(logical_failures=10001)
    assert bad(logical_failures=-1)
    assert bad(p=1.5)
    assert bad(basis="Y")
    assert bad(rounds=0)
    assert bad(correction="yes")
    assert bad(shots=True)  # a bool is not an integer here
    assert bad(simulator_version=" ")
    assert bad(gate_counts={"cx": -1})
    assert bad(seeds=[1, 2], seed=12345)  # seed must be seeds[0]


def test_physical_rules():
    assert bad(code="physical", correction=True, num_check_qubits=0)
    assert bad(code="physical", correction=False, num_check_qubits=2)
    assert not bad(code="physical", correction=False, num_check_qubits=0, num_data_qubits=1)


def test_warnings():
    rec = dict(GOOD, correction=False)
    rec.pop("readout_weight")
    assert any("readout_weight" in w for w in validate_record(rec)[1])
    assert any("synthetic" in w for w in validate_record(dict(GOOD, synthetic=True))[1])
    assert any("unknown fields" in w for w in validate_record(dict(GOOD, extra=1))[1])


def test_repeated_seed_is_an_error_but_new_seed_is_pooled():
    same = [(GOOD, "a:1"), (dict(GOOD), "b:1")]
    assert any("already used" in e for e in validate_records(same)["errors"])
    fresh = [(GOOD, "a:1"), (dict(GOOD, seed=999), "b:1")]
    assert validate_records(fresh)["errors"] == []


def test_missing_settings_reported():
    key = ("steane", "Z", 3, 0.01, True)
    other = ("steane", "X", 3, 0.01, True)
    v = validate_records([(GOOD, "a:1")], grid={"steane": [key, other]})
    assert v["missing"] == {"steane": [other]}


def test_read_jsonl_skips_blank_and_comment_lines(tmp_path):
    f = tmp_path / "r.jsonl"
    f.write_text("# comment\n\n" + json.dumps(GOOD) + "\n")
    items = read_jsonl(f)
    assert len(items) == 1 and items[0][1] == "r.jsonl:3"


def test_sample_file_is_valid():
    from pathlib import Path

    sample = Path(__file__).parent.parent / "results" / "sample" / "sample_results.jsonl"
    v = validate_records(read_jsonl(sample))
    assert v["errors"] == []
