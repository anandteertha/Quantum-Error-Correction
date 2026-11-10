# Result format (my proposal for Day 1)

Each module writes a JSON Lines file, which is one JSON object per line and one line per
setting. A setting is one combination of code, basis, rounds, p and correction on/off.
There is an example in `results/sample/sample_results.jsonl`. You can check your own file with

    python -m qmem validate results/steane.jsonl --config configs/first_half.yaml

## Fields

| field | type | meaning |
|---|---|---|
| `code` | string | `physical`, `steane` or `surface_d3` |
| `basis` | string | `Z`: prepare \|0>_L, read Z_L. `X`: prepare \|+>_L, read X_L |
| `rounds` | int | 1, 3 or 5 |
| `p` | float | storage error probability per data qubit per round |
| `correction` | bool | `true`: decoder used. `false`: no decoding at all |
| `shots` | int | number of runs |
| `logical_failures` | int | runs whose final logical value was wrong |
| `seed` | int | simulator seed (the runner gives it to you) |
| `simulator` | string | `stim` or `qiskit-aer` |
| `simulator_version` | string | `stim.__version__` or `qiskit_aer.__version__` |
| `config_id` | string | from `python -m qmem config-id configs/first_half.yaml` |
| `num_data_qubits` | int | 7 Steane, 9 surface, 1 physical |
| `num_check_qubits` | int | ancillas used for checks, 0 for physical |
| `gate_counts` | object | noiseless operations by name, for example `{"cx": 72, "h": 24}` |

Optional but useful:

| field | type | meaning |
|---|---|---|
| `decoder` | string | `lookup`, `pymatching` or `none` |
| `readout_weight` | int | weight of the logical operator read at the end (please add it) |
| `seeds` | list of int | all seeds, when shots were added in batches |
| `synthetic` | bool | `true` only for fake test data |
| `wall_time_s`, `created_at`, `notes` | | free |

Logical error rate in the report = `logical_failures / shots`.

## Things we need to agree on

* Noise: each data qubit, once per round, gets X, Y or Z with p/3 each (nothing with 1 minus p).
  In Stim this is `DEPOLARIZE1(p)`. In Qiskit Aer it is not `depolarizing_error(p, 1)`, because
  that one puts p/4 on each Pauli. Please use `qmem.noise.qiskit_storage_error(p)` or
  `pauli_error([("X", p/3), ("Y", p/3), ("Z", p/3), ("I", 1 - p)])`.
* Rounds: r rounds means r noise steps, and each step is followed by ideal checks and correction.
  After the last round we measure the data qubits. This is the same as Stim's generated circuits
  with `before_round_data_depolarization=p` and all other noise set to 0.
* Correction off: no decoding at all. The logical value is the parity of the data qubits in one
  logical operator, so the answer depends on which operator we read. I suggest a weight 3
  operator for both codes (Stim's surface observable is already weight 3, and for the textbook
  Steane layout XXXIIII and ZZZIIII work). Please write it in `readout_weight`.
* Decoding only uses the check results, never the injected error, and we keep every shot, also
  the ones with a nonzero syndrome.
* Seeds: please use the seed the runner gives you. Two records of the same setting need different
  seeds, and then the analysis adds their shots and failures together.

## Connecting a module to the runner

Put your file in `src/` and keep this function:

```python
def run_setting(setting: dict) -> dict:
    # setting has: code, basis, rounds, p, correction, shots, seed, config_id, options
    ...
    return {
        "logical_failures": failures,
        "simulator": "qiskit-aer",
        "simulator_version": qiskit_aer.__version__,
        "num_data_qubits": 7,
        "num_check_qubits": 6,
        "gate_counts": {"cx": 24, "h": 12},
        "decoder": "lookup",
        "readout_weight": 3,
    }
```

The config already points to `steane_memory:run_setting` and `surface_memory:run_setting`.
The runner adds the setting fields, the seed and the config id, checks the line, and writes it to
`results/<code>.jsonl`. There is a full template in `examples/module_template.py`.
