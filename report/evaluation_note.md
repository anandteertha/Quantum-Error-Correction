# Evaluation note (Teng)

As a reference we also simulated one unencoded qubit with the same noise. In each round it gets
an X, Y or Z error with probability $p/3$ each, and at the end we measure it in the same basis we
prepared it in. The result is wrong when an odd number of flips happened, so the expected error
rate is $P_{\rm phys} = \frac{1}{2}\left[1-(1-\frac{4p}{3})^r\right]$ in both bases. The baseline
uses the same grid, 10,000 shots per setting and the same seeding rule as the Steane and surface
sweeps. All 24 settings agree with the formula, and Stim and Qiskit Aer give the same rates, so
the two simulators use the same noise.

The logical error rate is the number of wrong logical values divided by the number of shots. We keep
every shot, also the ones with a nonzero syndrome. For each setting we give a pointwise 95% Wilson
interval, the same method as in the Steane and surface records. With no failures in $n$ shots the
lower bound is 0 and the upper bound is about $3.84/n$, so zero failures in 10,000 shots means the
rate is below $3.8\times10^{-4}$, not that it is zero. To compare 1, 3 and 5 rounds we also turn
each result into a per round rate $\epsilon$, using $P_L = \frac{1}{2}\left[1-(1-2\epsilon)^r\right]$.

Since the checks are ideal, we know what some results should be, and `python -m qmem compare` tests
them automatically. The baseline follows the formula above. With correction off the rate follows
$\frac{1}{2}\left[1-(1-\frac{4p}{3})^{rw}\right]$, where $w$ is the weight of the logical operator
that is read: 7 for Steane and 3 for the surface code. With correction on, Steane matches the exact
lookup decoder value, about $21\,(2p/3)^2$ per round. The Z and X bases agree, and 1, 3 and 5 rounds
give the same per round rate. All nine checks pass. A check would fail at a p-value below $0.001/m$,
with $m$ the number of settings in that check.

With correction on, both codes fail less often than the physical qubit in all 24 settings. At
$p = 0.01$ they fail 6 to 11 times less often, and at $p = 0.03$ only 2 to 3 times less. Steane and
the surface code are significantly different in only 3 of the 24 settings, all at $p = 0.03$, and
the surface code is lower each time. This matches the exact values, which put the surface code about
14% lower per round. With correction off both codes are worse than one physical qubit: 4 to 10 times
for Steane, which reads all seven data qubits, and 2 to 4 times for the surface code, which reads
three. Because of the different weights we do not compare the correction off rates between codes.

Only the stored data get errors in this milestone, so it shows data error correction and not
circuit level fault tolerance. At $p = 0.001$ and $0.003$ the encoded memories almost never fail in
10,000 shots, so those points are upper bounds. To really separate the two codes we would need
up to about $10^5$ shots per setting at $p = 0.03$ and up to almost $10^6$ at $p = 0.01$. The intervals and tests
are pointwise, so about one of 24 settings can look different by chance at the 5% level.
