# Mathematical foundations

## Sharing and reconstruction

Work over a prime field $\mathbb F_p$ with threshold $k$, number of shares
$n$, and $1\leq k\leq n<p$. Encode the secret $S$ as $a_0$ and sample
$a_1,\ldots,a_{k-1}$ independently and uniformly from the whole field.

$$
f(X)=S+a_1X+\cdots+a_{k-1}X^{k-1}.
$$

Share $i$ is $(i,f(i))$. The polynomial has degree at most $k-1$.
Allowing zero coefficients preserves uniform sampling, including the
possibility that its degree is smaller.

A nonzero polynomial of degree at most $k-1$ has at most $k-1$ distinct
roots. Therefore any $k$ correct evaluations determine $f$ uniquely.
Lagrange interpolation recovers its constant term directly.

$$
S=f(0)=\sum_{i=1}^{k} y_i
\prod_{j\ne i}\frac{-x_j}{x_i-x_j}.
$$

All products and divisions are in the field. The coordinates are distinct
and nonzero, so every denominator and every weight at zero is nonzero.

## Privacy below the threshold

Fix $r<k$ observed shares and consider any candidate secret $s$. The
observations impose $r$ linear equations on $k-1$ unknown coefficients.
Their matrix has entries $x_i^j$ for $1\leq j\leq k-1$.
The determinant of its first $r$ columns is a nonzero Vandermonde
determinant multiplied by $\prod_i x_i$, so its row rank is $r$.

There are exactly $p^{k-1-r}$ coefficient choices compatible with those
observations for every $s$. Since the coefficients were sampled uniformly,
the distribution of the observations is independent of the secret. This
is a property of the underlying Shamir scheme. The signature variant also
uses computational assumptions for authenticity.

## Error and erasure correction

Let $s$ shares be missing and let $m=n-s$ shares be received. The error
model keeps coordinates fixed and changes $e$ values. Two different
degree-< $k$ polynomials disagree in at least $m-k+1$ of those coordinates.
A received vector cannot be within distance $e$ of both whenever

$$
2e < m-k+1, \qquad \text{equivalently}\qquad 2e+s\leq n-k.
$$

The decoder sets $t=\lfloor(m-k)/2\rfloor$ and solves for a monic polynomial
$E$ of degree $t$ and a polynomial $Q$ of degree less than $k+t$, subject to

$$
Q(x_i)=y_iE(x_i) \quad\text{for every received share.}
$$

A solution exists if there are at most $t$ errors. Form $E$ from a product
of factors vanishing at erroneous coordinates, padded to degree $t$ if
necessary, and set $Q=fE$. Its coefficients satisfy a linear system, which
the implementation solves by Gaussian elimination over the field.

For any solution, $Q-fE$ vanishes at all correct coordinates. It has
degree less than $k+t$ and there are at least $m-t\geq k+t$ correct
coordinates, so $Q=fE$. Exact polynomial division therefore recovers $f$.
The implementation also counts disagreements and rejects a candidate that
falls outside the radius. Beyond the bound it can find a different
polynomial, as the [exhaustive analysis](recovery-analysis.md) demonstrates.

## Identifying invalid shares with signatures

The dealer signs a versioned byte encoding of the split identifier,
prime, number of shares, threshold, coordinate, and share value.
The verifier uses the expected context and a previously trusted public key.
It discards invalid signatures and counts each valid coordinate once.

With an honest dealer and no successful signature forgery, altered values
become identifiable erasures. Recovery requires $n-s-e\geq k$, giving

$$
e+s\leq n-k.
$$

This guarantee assumes that key and context are authentic. A malicious
dealer can sign shares from inconsistent polynomials. Verifiable secret
sharing is a separate problem and the signature check here does not solve
it. The error-correction and signature variants thus use different trust
assumptions, which the experiment records explicitly.

## References

- Adi Shamir, *How to Share a Secret*, 1979. [MIT technical report](https://dspace.mit.edu/entities/publication/91c51bfc-5678-409c-80c5-44ce8fcdbadf)
- Luca Trevisan, *Notes for the Hong Kong Lectures on Algorithmic Coding Theory*, 2007, §2.1. [Lecture notes](https://theory.stanford.edu/~trevisan/hkcodes/notes-hk-codes.pdf)
- S. Josefsson and I. Liusvaara, *Edwards-Curve Digital Signature Algorithm (EdDSA)*, RFC 8032, 2017. [Specification and test vectors](https://www.rfc-editor.org/rfc/rfc8032.html)
- Mihir Bellare, Wei Dai, and Phillip Rogaway, *Reimagining Secret Sharing*, 2020. [Paper](https://eprint.iacr.org/2020/800)
