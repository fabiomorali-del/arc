"""Camada 2a — verificador EXATO de certificados duais de Delsarte para codigos binarios.

PROBLEMA (verificacao barata, deterministica, completa; espaco de construcao enorme):
    A(n,d) = tamanho maximo de um codigo binario de comprimento n com
             distancia minima d.

DUAS metades assimetricas:

  (i) LIMITE INFERIOR -- construtivo, sem certificado:
      exibir o codigo. Verificacao: todas as distancias par a par >= d.
      Exata em aritmetica inteira, O(M^2 n). Completa.

  (ii) LIMITE SUPERIOR -- exige CONSTRUIR O CERTIFICADO.
      Pela dualidade de Delsarte: se existir y >= 0 (racional) com
          sum_k y_k K_k(i) <= -1     para todo i em {d,...,n},
      entao
          A(n,d) <= 1 + sum_k C(n,k) y_k .
      K_k sao os polinomios de Krawtchouk (binario):
          K_k(i) = sum_j (-1)^j C(i,j) C(n-i,k-j) .
      Verificacao do certificado: EXATA com fractions.Fraction -- nenhum
      ponto flutuante. Se o float disser 40.0000001 e o racional disser 41,
      manda o racional.

O certificado e' dual-feasivel no sentido que o usuario descreveu: nao basta
achar um numero, tem que exibir o ponto dual que o prova, e o ponto e' checado
em aritmetica exata.
"""
from fractions import Fraction
from math import comb
from typing import Sequence

__all__ = ["krawtchouk", "check_dual_certificate", "verify_code", "delsarte_bound_float"]


def krawtchouk(n: int, k: int, i: int) -> int:
    """K_k(i) para alfabeto binario. Inteiro exato."""
    s = 0
    for j in range(max(0, k - (n - i)), min(i, k) + 1):
        s += (-1) ** j * comb(i, j) * comb(n - i, k - j)
    return s


def check_dual_certificate(n: int, d: int, y: Sequence) -> dict:
    """Verifica um certificado dual de Delsarte EXATAMENTE.

    Normalizacao (a unica correta): y_0 := 1 FIXO. A variavel de decisao e'
    z_k = y_k para k = 1..n, com z_k >= 0.

        sum_{k=1}^{n} z_k K_k(i) <= -1     para todo i em [d, n]
        A(n,d) <= 1 + sum_{k=1}^{n} C(n,k) z_k

    NOTA HISTORICA: a primeira versao deste modulo somava k de 0 a n E
    usava limite 1 + sum_k C(n,k) y_k. Isso mistura duas normalizacoes
    distintas e produz limite superior MENOR que codigos que existem.
    O teste de falsificacao (test_delsarte.py) pegou: dava 16 para A(8,4),
    que e' 20. O termo k=0 tem que ficar de fora da soma da restricao.

    y: sequencia de n+1 valores (int, Fraction ou string 'p/q').
       y[0] e' ignorado (fixado em 1 pela normalizacao).
    """
    if len(y) != n + 1:
        return dict(valid=False, reason=f"y tem {len(y)} entradas, esperado {n+1}")
    Y = [v if isinstance(v, Fraction) else Fraction(v) for v in y]

    neg = [k for k in range(1, n + 1) if Y[k] < 0]
    if neg:
        return dict(valid=False, reason=f"y_{neg} negativo")

    worst_i, worst_val = None, None
    for i in range(d, n + 1):
        s = sum(Y[k] * krawtchouk(n, k, i) for k in range(1, n + 1))
        if s > -1:
            return dict(valid=False,
                        reason=f"violacao em i={i}: sum={s} > -1",
                        violation_i=i, violation_value=s)
        if worst_val is None or s > worst_val:
            worst_i, worst_val = i, s

    bound = Fraction(1) + sum(comb(n, k) * Y[k] for k in range(1, n + 1))
    return dict(valid=True, bound=bound, bound_int=_ceil_frac(bound),
                tightest_at_i=worst_i, slack=-1 - worst_val)


def _ceil_frac(q: Fraction) -> int:
    return -((-q.numerator) // q.denominator)


def verify_code(n: int, codewords: Sequence[int], d: int) -> dict:
    """Verifica um codigo binario (cada palavra = inteiro de n bits).

    Checa: palavras distintas, comprimento valido, distancia minima >= d.
    Exato, inteiro, completo.
    """
    ws = list(codewords)
    if len(set(ws)) != len(ws):
        return dict(valid=False, reason="palavras repetidas")
    bad = [w for w in ws if w < 0 or w >> n]
    if bad:
        return dict(valid=False, reason=f"palavra fora de n={n} bits: {bad[:3]}")
    mind = n + 1
    for a in range(len(ws)):
        for b in range(a + 1, len(ws)):
            dd = bin(ws[a] ^ ws[b]).count("1")
            if dd < mind:
                mind = dd
    return dict(valid=mind >= d, size=len(ws), min_distance=mind,
                reason=None if mind >= d else f"distancia minima {mind} < {d}")


def delsarte_bound_float(n: int, d: int):
    """Resolve o LP de Delsarte em FLOAT so para gerar um candidato a y.
    O numero que sai daqui NAO vale como resultado: precisa passar por
    check_dual_certificate. Existe para produzir o palpite inicial.
    """
    import numpy as np
    from scipy.optimize import linprog
    m = n + 1
    # variaveis z_1..z_n  (indice k-1). z_0 nao existe: y_0 := 1.
    K = np.array([[krawtchouk(n, k, i) for k in range(1, m)] for i in range(d, m)],
                 dtype=float)
    c = np.array([comb(n, k) for k in range(1, m)], dtype=float)
    res = linprog(c, A_ub=K, b_ub=-np.ones(K.shape[0]),
                  bounds=[(0, None)] * (m - 1), method="highs")
    if not res.success:
        return None
    y = np.concatenate(([1.0], res.x))
    return y, 1.0 + res.fun


def exact_vertex(n: int, d: int, y_float, tol: float = 1e-7):
    """Reconstrói o vertice otimo EXATAMENTE a partir do rastro do LP em float.

    Ideia: num vertice, n+1 restricoes estao ativas. Identificamos quais
    (folga < tol), montamos o sistema linear n+1 x n+1 e resolvemos em
    Fraction -- sem float em nenhum passo da solucao. O resultado ainda
    passa por check_dual_certificate, entao se der errado, da errado
    visivelmente e nao vira resultado falso.
    """
    from itertools import combinations

    m = n + 1
    # linhas candidatas: (coefs, rhs, folga). Colunas = k=1..n  ->  indice k-1
    cand = []
    for i in range(d, n + 1):
        row = [Fraction(krawtchouk(n, k, i)) for k in range(1, m)]
        slack = -1 - sum(Fraction(y_float[k]).limit_denominator(10**9) * row[k - 1]
                         for k in range(1, m))
        cand.append((row, Fraction(-1), slack))
    for k in range(1, m):
        if abs(y_float[k]) < tol:
            row = [Fraction(1) if j == k - 1 else Fraction(0) for j in range(m - 1)]
            cand.append((row, Fraction(0), Fraction(0)))

    # prefere as mais apertadas
    cand.sort(key=lambda t: abs(float(t[2])))

    nvars = m - 1                      # z_1..z_n
    pool = cand[: min(len(cand), nvars + 6)]
    for combo in combinations(range(len(pool)), nvars):
        rows = [pool[c][0] for c in combo]
        rhs = [pool[c][1] for c in combo]
        sol = _solve_exact(rows, rhs)
        if sol is None:
            continue
        chk = check_dual_certificate(n, d, [Fraction(1)] + list(sol))
        if chk["valid"]:
            chk["method"] = "exact_vertex"
            return chk
    return None


def _solve_exact(rows, rhs):
    """Eliminacao de Gauss em Fraction. None se singular."""
    m = len(rhs)
    A = [list(rows[i]) + [rhs[i]] for i in range(m)]
    for col in range(m):
        piv = None
        for r in range(col, m):
            if A[r][col] != 0:
                piv = r
                break
        if piv is None:
            return None
        A[col], A[piv] = A[piv], A[col]
        pv = A[col][col]
        A[col] = [v / pv for v in A[col]]
        for r in range(m):
            if r != col and A[r][col] != 0:
                f = A[r][col]
                A[r] = [A[r][c] - f * A[col][c] for c in range(m + 1)]
    return [A[i][m] for i in range(m)]


def certify(n: int, d: int) -> dict:
    """Pipeline completo: LP float -> racional -> certificado EXATO verificado."""
    lp = delsarte_bound_float(n, d)
    if lp is None:
        return dict(ok=False, reason="LP inviavel")
    y, bf = lp

    for cap in (2, 6, 12, 24, 60, 120, 1000, 10**5):
        Y = [Fraction(float(v)).limit_denominator(cap) for v in y]
        chk = check_dual_certificate(n, d, Y)
        if chk["valid"]:
            chk["method"] = f"rationalized(den<={cap})"
            chk["bound_float"] = bf
            chk["ok"] = True
            return chk

    ev = exact_vertex(n, d, y)
    if ev:
        ev["bound_float"] = bf
        ev["ok"] = True
        return ev

    return dict(ok=False, reason="nao consegui certificado exato", bound_float=bf)


if __name__ == "__main__":
    # Sanidade do Krawtchouk. A identidade de ortogonalidade e' sobre i,
    # com peso binomial:  sum_i C(n,i) K_k(i) K_l(i) = 2^n C(n,k) delta_kl
    for n in (5, 8):
        for k in range(n + 1):
            for l in range(n + 1):
                s = sum(comb(n, i) * krawtchouk(n, k, i) * krawtchouk(n, l, i)
                        for i in range(n + 1))
                want = (2 ** n) * comb(n, k) if k == l else 0
                assert s == want, (n, k, l, s, want)
    print("Krawtchouk: ortogonalidade OK  sum_i C(n,i)K_k(i)K_l(i) = 2^n C(n,k) d_kl")

    # segunda sanidade: a simetria correta e' PESADA --
    #     C(n,i) K_k(i) = C(n,k) K_i(k)
    # (a versao sem peso e' falsa, e' o erro classico)
    for n in (6, 9):
        for k in range(n + 1):
            for i in range(n + 1):
                lhs = comb(n, i) * krawtchouk(n, k, i)
                rhs = comb(n, k) * krawtchouk(n, i, k)
                assert lhs == rhs, (n, k, i, lhs, rhs)
    print("Krawtchouk: simetria pesada C(n,i)K_k(i)=C(n,k)K_i(k) OK")

    # caso trivial: d=n -> A(n,n)=2, e o certificado deve dar <= 2
    y, b = delsarte_bound_float(6, 6)
    print("LP float (n=6,d=6) bound =", b)
