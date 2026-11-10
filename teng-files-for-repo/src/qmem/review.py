"""Tools for reviewing a teammate's code definition and syndrome table.

check_code() takes stabilizers and logical operators as Pauli strings (any
qubit order, e.g. the ones in Anandteertha's Steane module) and checks:

* all stabilizers have the same length and commute, and are independent
* X_L and Z_L commute with every stabilizer and anticommute with each other
* every single-qubit X, Y, Z is detected, and two of them share a syndrome only
  if they differ by a stabilizer (never true for Steane, normal for the surface code)
* the code distance (smallest nontrivial logical), by brute force up to weight 4

It also prints the syndrome table in that qubit order, so it can be compared
line by line with the table in the module under review.
"""

from __future__ import annotations

import itertools

import numpy as np

from .reference import STEANE_CHECK_SUPPORTS, STEANE_LOGICAL_SUPPORT


def steane_hamming_strings():
    """Steane code in Hamming order (qubit j has syndrome = binary of j), qubit 1 first."""
    def string(support, p):
        return "".join(p if q in support else "I" for q in range(1, 8))
    stabs = [string(s, "X") for s in STEANE_CHECK_SUPPORTS] + [string(s, "Z") for s in STEANE_CHECK_SUPPORTS]
    return stabs, string(STEANE_LOGICAL_SUPPORT, "X"), string(STEANE_LOGICAL_SUPPORT, "Z")


def _symplectic(ps, n):
    import stim

    m = np.zeros((len(ps), 2 * n), dtype=np.uint8)
    for i, p in enumerate(ps):
        xs, zs = stim.PauliString(p).to_numpy()
        m[i, :n], m[i, n:] = xs, zs
    return m


def _rank_gf2(m):
    m = m.copy() % 2
    rank = 0
    for col in range(m.shape[1]):
        pivot = next((r for r in range(rank, m.shape[0]) if m[r, col]), None)
        if pivot is None:
            continue
        m[[rank, pivot]] = m[[pivot, rank]]
        for r in range(m.shape[0]):
            if r != rank and m[r, col]:
                m[r] ^= m[rank]
        rank += 1
    return rank


def syndrome(stabs, error) -> str:
    import stim

    e = stim.PauliString(error)
    return "".join("0" if stim.PauliString(s).commutes(e) else "1" for s in stabs)


def check_code(stabilizers, logical_x, logical_z, max_weight: int = 4) -> dict:
    import stim

    problems = []
    n = len(stabilizers[0])
    if any(len(s) != n for s in stabilizers + [logical_x, logical_z]):
        return {"ok": False, "problems": ["operators have different lengths"], "table": [], "distance": None}
    S = [stim.PauliString(s) for s in stabilizers]
    LX, LZ = stim.PauliString(logical_x), stim.PauliString(logical_z)
    for (i, a), (j, b) in itertools.combinations(enumerate(S), 2):
        if not a.commutes(b):
            problems.append(f"stabilizers {i} and {j} do not commute")
    rank = _rank_gf2(_symplectic(stabilizers, n))
    if rank != len(S):
        problems.append(f"stabilizers are not independent (rank {rank} of {len(S)})")
    for name, L in (("X_L", LX), ("Z_L", LZ)):
        bad = [i for i, s in enumerate(S) if not s.commutes(L)]
        if bad:
            problems.append(f"{name} anticommutes with stabilizers {bad}")
    if LX.commutes(LZ):
        problems.append("X_L and Z_L commute, they must anticommute")

    table, seen, degenerate = [], {}, []
    for q in range(n):
        for p in "XYZ":
            err = "I" * q + p + "I" * (n - q - 1)
            syn = syndrome(stabilizers, err)
            table.append((f"{p}{q}", syn))
            if set(syn) == {"0"}:
                problems.append(f"{p} on qubit {q} is not detected")
            elif syn in seen:
                name, other = seen[syn]
                product = stim.PauliString(err) * stim.PauliString(other)
                if LX.commutes(product) and LZ.commutes(product):
                    degenerate.append(f"{p}{q} and {name} share a syndrome but differ by a stabilizer (fine)")
                else:
                    problems.append(f"{p}{q} has the same syndrome as {name} and they differ by a logical")
            seen.setdefault(syn, (f"{p}{q}", err))

    distance = None
    for w in range(1, max_weight + 1):
        for qubits in itertools.combinations(range(n), w):
            for paulis in itertools.product("XYZ", repeat=w):
                chars = ["I"] * n
                for q, p in zip(qubits, paulis):
                    chars[q] = p
                P = stim.PauliString("".join(chars))
                if all(s.commutes(P) for s in S) and not (LX.commutes(P) and LZ.commutes(P)):
                    distance = w
                    break
            if distance:
                break
        if distance:
            break
    return {"ok": not problems, "problems": problems, "notes": degenerate, "table": table,
            "distance": distance, "n": n, "rank": rank, "max_weight_searched": max_weight}


def format_report(result: dict, stabilizers) -> str:
    lines = [f"{result['n']} qubits, {len(stabilizers)} stabilizers (rank {result['rank']}), "
             f"distance {result['distance'] if result['distance'] else '> ' + str(result['max_weight_searched'])}"]
    lines += ["checks in order: " + ", ".join(stabilizers), ""]
    lines += ["error  syndrome (one bit per check, in the order above; qubits counted from 0, left to right)"]
    lines += [f"{e:<6} {s}" for e, s in result["table"]]
    lines.append("")
    if result.get("notes"):
        lines += ["notes:"] + [f"  {m}" for m in result["notes"]] + [""]
    lines += ["OK: all checks passed"] if result["ok"] else ["PROBLEMS:"] + [f"  {p}" for p in result["problems"]]
    return "\n".join(lines)
