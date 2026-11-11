# Physical baseline and comparison note (Teng)

The reference stores one uncoded qubit under the same independent Pauli
channel as the encoded memories. Each round applies X, Y, or Z with
probability $p/3$ each, followed by a final measurement in the prepared
basis. An odd number of basis-flipping errors gives a wrong readout, with
probability
$P_{\rm phys}(r)=\{1-(1-4p/3)^r\}/2$ in either basis. The saved physical
sweep contains 24 settings with 10,000 shots each. The combined checks find
no setting inconsistent with the formula at their stated test threshold.

Logical failure rate is failures divided by all shots; no shots are discarded.
Each setting has a pointwise 95% Wilson interval. For zero failures in 10,000
shots, its upper bound is approximately $3.84\times10^{-4}$, not zero.
For comparisons across round counts, the per-round rate $\epsilon$ is defined
by $P_L(r)=\{1-(1-2\epsilon)^r\}/2$.

The combined analysis also checks the correction-off formula
$\{1-(1-4p/3)^{rw}\}/2$, where readout weight $w$ is seven for Steane and
three for surface. It checks the exact Steane lookup prediction, basis
symmetry, and a common per-round rate across one, three, and five rounds.
All nine saved consistency checks pass.

With correction on, both codes have fewer observed failures than the physical
qubit in all 24 matched settings. Among 24 Steane-surface comparisons, three
pointwise two-sided Fisher tests have unadjusted $p<0.05$, all at $p=0.03$;
none meets $0.05/24$. These tests do not establish a difference across the
grid. Correction-off runs use readout operators of different weights, so each
is interpreted against its own code's corrected run.

Only stored data qubits are noisy. These results address data-error correction
with ideal operations, not circuit-level fault tolerance. Rare failures at
$p=0.001$ and $0.003$ leave wide relative uncertainty. The
[shot-planning table](comparison/shots_advice.csv) gives approximate counts
for more precise measurements, conditional on its stated model assumptions.
