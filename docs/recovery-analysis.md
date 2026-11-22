# Exact recovery probabilities under uniform corruption

## Lagrange interpolation

Suppose that an honest dealer issues shares at distinct nonzero coordinates
in a prime field of size $p$. There are $m$ received shares, exactly $e$ errors
at uniformly chosen positions, and a reconstruction threshold $k$. Each error
adds an independent uniform nonzero field element to the original value. If
$m<k$, recovery rejects. Otherwise let $J$ count how many of the $k$ shares
used by Lagrange interpolation are corrupted. Sampling without replacement
gives the [hypergeometric distribution](https://online.stat.psu.edu/stat414/Lesson07).

$$
\Pr[J=j] = \frac{\binom{e}{j}\binom{m-e}{k-j}}{\binom{m}{k}}.
$$

A share's Lagrange weight at zero is nonzero because all coordinates are
distinct and nonzero. Multiplying an error by its weight therefore preserves
its uniform distribution over the nonzero elements. The reconstructed
constant is correct exactly when the weighted errors sum to zero.

Write $q_j$ for the probability that $j$ independent uniform nonzero field
elements sum to zero. Then $q_0=1$. If the first $j-1$ terms sum to a nonzero
value, exactly one of the $p-1$ choices for the final term cancels it. If their
sum is zero, none of those choices cancels it. This yields

$$
q_j = \frac{1-q_{j-1}}{p-1}, \qquad
\Pr[\text{correct secret}] = \sum_j \Pr[J=j]q_j.
$$

In particular, $q_1=0$ and $q_2=1/(p-1)$. With $p=5$, $m=4$, $k=2$, and
$e=2$, the probability of using only genuine shares is $1/6$. There is also
a $1/6$ chance of using two corrupted shares and a $1/4$ chance that their
weighted errors cancel. The exact success probability is therefore $5/24$.

For the large-field benchmark with $m=11$, $k=5$, and $e=3$, cancellation
contributes negligibly. The formula predicts about 9.70 correct recoveries
in 80 trials, and the seeded run observed 10. This compares an expectation
against one finite sample.

## Exhaustive check of bounded-distance decoding

Run `python3 exact_analysis.py` from the repository root to regenerate
[the exact outcome counts](../results/exact_small_field.csv). No external
dependency is required for this script.

For four issued shares and threshold two over the field of size five, each
coordinate can be missing or can carry any of the five field elements.
The script checks all $6^4=1296$ resulting inputs. It uses the zero
polynomial as the original sharing. Subtracting the evaluations of any other
original polynomial from each received value preserves error positions and
distances, and shifts recovered constants by the original secret. This
reduces the exhaustive check to one original polynomial.

At each set of received coordinates, a brute-force oracle compares the
received vector against the evaluations of all 25 linear or constant
polynomials. It accepts a candidate only if it is within
$\lfloor(m-k)/2\rfloor$ of the received vector. The Berlekamp–Welch decoder
agreed with this oracle on every input with enough points to decode.
The enumerated Lagrange success rates also matched the exact formula for
every combination of missing and corrupted share counts.

With no missing shares and two corruptions, there are
$\binom{4}{2}(5-1)^2=96$ possible vectors in this model. The decoder rejected
48 and returned the wrong secret for the other 48. For example, the vector
`(0, 0, 1, 2)` at coordinates `(1, 2, 3, 4)` is two errors away from
the zero polynomial. It is only one error away from $g(x)=x+3$, whose
evaluations are `(4, 0, 1, 2)`. The decoder correctly finds the unique
polynomial within its radius of one, but its constant is 3 and the original
secret is 0. The two errors are outside the guarantee.

The 48/96 rate is exact for this field and fault model. It does not estimate
the miscorrection rate in the large-field benchmark. See
[Trevisan, §2.1](https://theory.stanford.edu/~trevisan/hkcodes/notes-hk-codes.pdf)
for the unique-decoding argument.
