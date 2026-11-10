"""Physical memory baseline, statistics and the combined comparison for the
Steane vs surface code memory (CSC/ECE 569, Group 4, first half). Teng's part.

    python -m qmem.run_physical --config configs/physical_sweep.json --output data/physical
    python -m qmem compare

See docs/physical_and_comparison.md.
"""

__version__ = "0.1.0"

#: Code names used inside qmem. "physical" is the unencoded reference.
KNOWN_CODES = ("physical", "steane", "surface_d3")

#: "Z" means prepare |0>_L and read Z_L. "X" means prepare |+>_L and read X_L.
BASES = ("Z", "X")
