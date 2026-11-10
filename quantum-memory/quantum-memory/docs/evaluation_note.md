# Evaluation method (Teng)

Draft. Numbers in [brackets] will be filled in after the Day 4 sweep.

As a reference we also simulate one unencoded qubit with the same noise. In each round it gets
an X, Y or Z error with probability $p/3$ each, and at the end we measure it in the same basis we
prepared it in. The result is wrong when an odd number of flips happened, so the expected error
rate is $P_{\rm phys} = \frac{1}{2}\left[1-(1-\frac{4p}{3})^r\right]$ in both bases. We ran this
baseline in Stim and in Qiskit Aer, and both agree with the formula, so the two simulators use the
same noise. We did not use Qiskit's `depolarizing_error(p)` because it puts $p/4$ on each Pauli,
so we built the noise with `pauli_error` instead.

The logical error rate is the number of wrong logical values divided by the number of runs. We keep
every run, also the runs with a nonzero syndrome. For each setting we give a 95% Clopper-Pearson
interval. When there are no failures in $n$ runs the upper bound is $1-0.025^{1/n} \approx 3.7/n$,
so zero failures in 10,000 runs means the rate is below $3.7\times10^{-4}$, not that it is zero. To
compare 1, 3 and 5 rounds we also turn each result into a per round rate $\epsilon$, using
$P_L = \frac{1}{2}\left[1-(1-2\epsilon)^r\right]$.

Since the checks are ideal, we know what some of the results should be, and the analysis tests
them automatically. The baseline should follow the formula above. With correction off the rate
should be $\frac{1}{2}\left[1-(1-\frac{4p}{3})^{rw}\right]$, where $w=3$ is the weight of the
logical operator we read. With correction on, the Steane code should match the exact value for the
lookup decoder, which is about $21\,(2p/3)^2$ per round. The Z and X bases should give the same
rate, and 1, 3 and 5 rounds should give the same per round rate. A check fails when its p-value is
below 0.001. [All checks passed / these did not: ...]

[With correction on, both codes are below the physical qubit at every p we tested / from p = ... on.
Steane and surface are significantly different in ... of 24 settings.] With correction off the
error rate is two to three times higher than for one physical qubit, because the result depends on
three data qubits.

In this milestone only the stored data get errors, so it shows data error correction and not
circuit level fault tolerance. At $p = 0.001$ and $0.003$ the encoded memories almost never fail
in 10,000 runs, so those points are only upper bounds. Under this noise model the two codes differ
by only about 15% per round. To tell them apart we would need up to about $10^5$ runs per setting
at $p = 0.03$ and up to almost $10^6$ at $p = 0.01$.
