from qmem.review import check_code, steane_hamming_strings, syndrome


def test_steane_hamming_order_passes():
    stabs, lx, lz = steane_hamming_strings()
    r = check_code(stabs, lx, lz)
    assert r["ok"], r["problems"]
    assert r["distance"] == 3
    assert len(r["table"]) == 21
    assert r["notes"] == []  # Steane: every single-qubit error has its own syndrome


def test_textbook_steane_order_passes():
    # common layout: IIIXXXX, IXXIIXX, XIXIXIX (+ Z versions), logicals on all 7 qubits
    x = ["IIIXXXX", "IXXIIXX", "XIXIXIX"]
    z = [s.replace("X", "Z") for s in x]
    r = check_code(x + z, "XXXXXXX", "ZZZZZZZ")
    assert r["ok"], r["problems"]
    assert r["distance"] == 3


def test_problems_are_reported():
    x = ["IIIXXXX", "IXXIIXX", "XIXIXIX"]
    z = [s.replace("X", "Z") for s in x]
    r = check_code(x + z[:2] + ["ZIIIIII"], "XXXXXXX", "ZZZZZZZ")
    assert not r["ok"]
    r = check_code(x + z, "XXXXXXX", "XXXXXXX")
    assert any("commute" in p for p in r["problems"])


def test_rotated_surface_d3_distance():
    # rotated d=3 on a 3x3 grid, qubits numbered row by row
    stabs = ["XXIXXIIII", "IIIIXXIXX", "IXXIIIIII", "IIIIIIXXI",
             "IZZIZZIII", "IIIZZIZZI", "ZIIZIIIII", "IIIIIZIIZ"]
    r = check_code(stabs, "XIIXIIXII", "ZZZIIIIII")
    assert r["ok"], r["problems"]
    assert r["distance"] == 3
    assert any("X1" in m and "X2" in m for m in r["notes"])  # degenerate pair, differs by stabilizer X1X2


def test_same_syndrome_that_differs_by_a_logical_is_a_problem():
    # 3-qubit bit-flip code with a broken check list: Z0Z1 only
    r = check_code(["ZZI"], "XXX", "ZII")
    assert any("not detected" in p or "differ by a logical" in p for p in r["problems"])


def test_syndrome_bits():
    assert syndrome(["ZZI", "IZZ"], "IXI") == "11"
    assert syndrome(["ZZI", "IZZ"], "IIZ") == "00"
