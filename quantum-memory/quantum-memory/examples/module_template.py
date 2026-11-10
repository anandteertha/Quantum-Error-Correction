"""Template for connecting a memory module to the runner.

Copy this to src/steane_memory.py (Anandteertha) or src/surface_memory.py
(Dimitri), keep the function name run_setting, and replace the body. The runner
calls it once per setting; your module can also be run on its own.

The config already points at these names:
    steane:     module: steane_memory:run_setting
    surface_d3: module: surface_memory:run_setting
"""


def run_setting(setting: dict) -> dict:
    basis = setting["basis"]            # "Z": prepare |0>_L, read Z_L.  "X": prepare |+>_L, read X_L
    rounds = setting["rounds"]          # storage noise once per round, then ideal checks (+ correction)
    p = setting["p"]                    # every data qubit: X, Y, Z each with p/3
    correction = setting["correction"]  # False: no decoding at all, read a weight-3 logical operator
    shots = setting["shots"]
    seed = setting["seed"]              # give this to the simulator so runs can be repeated
    options = setting.get("options", {})  # anything you put under options: in the config

    # Noise in Qiskit Aer:  from qmem.noise import qiskit_storage_error
    #                       qc.append(qiskit_storage_error(p), [q])   # NOT depolarizing_error(p, 1)
    # Noise in Stim:        DEPOLARIZE1(p) on the data qubits
    #                       (stim.Circuit.generated(..., before_round_data_depolarization=p), other noise 0)

    failures = ...  # number of shots whose final logical value is wrong

    raise NotImplementedError("replace this template with your module")

    return {
        "logical_failures": failures,
        "simulator": "qiskit-aer",              # or "stim"
        "simulator_version": "0.18.2",          # e.g. qiskit_aer.__version__ or stim.__version__
        "num_data_qubits": 7,
        "num_check_qubits": 6,
        "gate_counts": {"cx": 24, "h": 12},     # noiseless operations only, by name
        "decoder": "lookup" if correction else "none",
        "readout_weight": 3,                    # weight of the logical operator you read at the end
    }
