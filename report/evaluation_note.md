# Evaluation note (Teng)

To have a reference, we also simulated one qubit without any code under the same noise. Each
round it gets X, Y or Z with probability $p/3$ each, and at the end we measure it in the basis it
was prepared in. The readout is wrong when an odd number of flips happened, so the expected rate is
$\frac{1}{2}\left[1-(1-\frac{4p}{3})^r\right]$ in both bases. The baseline uses the same grid,
10,000 shots and seeding rule as the Steane and surface sweeps, and all 24 settings agree with the
formula. Stim and Qiskit Aer gave the same rates.

The logical error rate is the number of wrong logical values over the number of shots, and we keep
every shot. Each setting has a 95% Wilson interval, the same method as in the two code sweeps. With
no failures in $n$ shots the upper bound is about $3.84/n$, so 0 out of 10,000 means the rate is
below $3.8\times10^{-4}$, not that it is zero. To compare different numbers of rounds we also use the
per round rate $\epsilon$, from $P_L = \frac{1}{2}\left[1-(1-2\epsilon)^r\right]$.

Because the checks are ideal, some results are known exactly, so `python -m qmem compare` tests them:
the baseline formula above, the correction off formula $\frac{1}{2}\left[1-(1-\frac{4p}{3})^{rw}\right]$
with $w=7$ for Steane and $w=3$ for the surface code, the exact Steane value of about $21\,(2p/3)^2$
per round, the same rate in both bases, and the same per round rate for 1, 3 and 5 rounds. All of
these pass.

With correction on, both codes fail less often than the physical qubit in all 24 settings, 6 to 11
times less at $p = 0.01$ and 2 to 3 times less at $p = 0.03$. Steane and the surface code are
different in only 3 of the 24 settings, all at $p = 0.03$, and each time the surface code is lower.
This fits the exact values, where the surface code is about 14% lower per round. With correction off,
both codes are worse than one physical qubit, 4 to 10 times for Steane and 2 to 4 times for the
surface code, because the readout uses 7 and 3 data qubits. So we don't compare the correction off
rates between the codes.

There are some limits. Only the stored data get errors, so this is data error correction and not
circuit level fault tolerance. At $p = 0.001$ and $0.003$ the encoded memories almost never fail in
10,000 shots, so those points are only upper bounds. To really separate the two codes we would need up
to about $10^5$ shots per setting at $p = 0.03$ and almost $10^6$ at $p = 0.01$. Also, each interval
is for one setting, so about one setting in 20 can look different just by chance.
