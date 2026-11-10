"""Runner, physical baseline and analysis for the Steane vs surface code memory
project (CSC/ECE 569, Group 4, first half).

Teng's track: physical memory reference, experiment runner, statistics, plots.
"""

__version__ = "0.1.0"

#: Code names used in result files. "physical" is the unencoded reference.
KNOWN_CODES = ("physical", "steane", "surface_d3")

#: "Z" means prepare |0>_L and read Z_L. "X" means prepare |+>_L and read X_L.
BASES = ("Z", "X")
