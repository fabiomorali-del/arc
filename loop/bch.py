"""Codigos BCH binarios primitivos e ciclicos: o que a tabela usa em n >= 17.

Sem isto o gerador morre em n=17 (medido: 36/88 celulas, todas com n<=16).
BCH de comprimento n = 2^m - 1 garante d >= d0 com n dado, e encurtando
chega-se a qualquer n <= 2^m - 1 preservando d.

Aritmetica em GF(2^m) construida do zero -- sem dependencia externa.

Referencia: MacWilliams & Sloane, cap. 7 e 9.
"""
from typing import Optional

__all__ = ["GF2m", "bch", "shorten_cyclic", "puncture_cyclic"]

MAX_WORDS = 2 ** 18


class GF2m:
    """GF(2^m) com polinomio primitivo explicito.

    Tabelas de polinomios primitivos escolhidos (OCD por ser explicito em vez
    de busca em tempo de execucao):
        m=3: x^3+x+1      m=4: x^4+x+1      m=5: x^5+x^2+1
        m=6: x^6+x+1      m=7: x^7+x^3+1    m=8: x^8+x^4+x^3+x^2+1
    """
    PRIM = {3: 0b1011, 4: 0b10011, 5: 0b100101, 6: 0b1000011,
            7: 0b10001001, 8: 0b100011101, 9: 0b1000010001}

    def __init__(self, m: int):
        if m not in self.PRIM:
            raise ValueError(f"GF2m: m={m} fora da tabela {sorted(self.PRIM)}")
        self.m = m
        self.order = (1 << m) - 1
        self.poly = self.PRIM[m]
        self.log = [-1] * (1 << m)
        self.exp = [0] * (2 * self.order)
        x = 1
        for i in range(self.order):
            self.exp[i] = x
            self.log[x] = i
            x <<= 1
            if x & (1 << m):
                x ^= self.poly
        for i in range(self.order, 2 * self.order):
            self.exp[i] = self.exp[i - self.order]

    def mul(self, a: int, b: int) -> int:
        if a == 0 or b == 0:
            return 0
        return self.exp[self.log[a] + self.log[b]]

    def add(self, a: int, b: int) -> int:
        return a ^ b

    def pow(self, base: int, e: int) -> int:
        if e == 0:
            return 1
        if base == 0:
            return 0
        return self.exp[(self.log[base] * e) % self.order]


def _minpoly_roots(f: GF2m, a: int) -> list:
    """Ciclotomico: {a^{2^i}} -- raizes do polinomio minimo de a sobre GF(2)."""
    orbit = []
    x = a
    while x not in orbit:
        orbit.append(x)
        x = f.mul(x, x)
    return orbit


def _poly_mul(a: list, b: list, f=None) -> list:
    """Multiplicacao de polinomios.

    Se f (GF2m) e' dado, os coeficientes sao elementos de GF(2^m) e o produto
    e' f.mul(x, y). Se f is None, os coeficientes sao bits e o produto e'
    AND logico (usado para polinomios ja reduzidos a GF(2)).

    BUG JA COMETIDO AQUI: usar `r[i+j] ^= 1` com coeficientes em GF(2^m)
    soma 1 em vez de f.mul(x,y), o que zera todo coeficiente e faz TODO
    polinomio minimo sair igual a x^4+1. O sintoma foi bch(4,4) com peso
    minimo 2 em vez de 3.
    """
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                if y:
                    r[i + j] ^= (f.mul(x, y) if f is not None else 1)
    return r


def _minpoly(f: GF2m, a: int) -> list:
    """Polinomio minimo sobre GF(2) de a em GF(2^m), coefs [c0..cd].

    Produto de (x + r) sobre a orbita ciclotomica de a, em GF(2^m), e depois
    reduzido a GF(2). Os coeficientes intermediarios VIVEM em GF(2^m); so o
    produto total cai em GF(2) (1 e 0). Nao mascarar no meio.
    """
    roots = _minpoly_roots(f, a)
    poly = [1]
    for r in roots:
        poly = _poly_mul(poly, [r, 1], f)
    # o produto total deve estar em GF(2)
    for c in poly:
        if c not in (0, 1):
            raise RuntimeError(f"minpoly({a}): coeficiente {c} fora de GF(2)")
    return [c & 1 for c in poly]


def bch(m: int, d0: int, max_words: int = MAX_WORDS) -> dict:
    """BCH primitivo binario: n = 2^m - 1, d >= d0.

    Gerador g(x) = MMC{ M^{(i)}(x) : i = 1,3,5,...,d0-1 }  (so i impares
    precisam ser considerados: os pares sao conjugados).

    Retorna dict com n, k, d_garantido e a lista de palavras (enumerada).
    Se 2^k > max_words, levanta ValueError -- e quem chama deve ENCURTAR
    o codigo, nao tentar enumerar. BCH(6,6) tem k=45 legitimamente.
    """
    f = GF2m(m)
    n = f.order
    g = [1]
    used = set()
    for i in range(1, d0):
        roots = _minpoly_roots(f, f.pow(f.exp[1], i))
        if used.intersection(roots):
            continue                # mesmo ciclotomico: fator ja incluido
        used.update(roots)
        mp = _minpoly(f, f.pow(f.exp[1], i))
        g = _poly_mul(g, mp)
        g = [c & 1 for c in g]

    deg = len(g) - 1
    k = n - deg
    if k < 0:
        raise ValueError(f"bch(m={m},d0={d0}): k={k} < 0")
    if (1 << k) > max_words:
        raise ValueError(f"bch(m={m},d0={d0}): 2^{k} > {max_words} -- encurte")

    gint = sum((c & 1) << i for i, c in enumerate(g))
    words = set()
    for msg in range(1 << k):
        prod = 0
        for i in range(k):
            if (msg >> i) & 1:
                prod ^= gint << i
        w = prod
        while w >> n:
            w = (w & ((1 << n) - 1)) ^ (w >> n)
        words.add(w)
    return dict(n=n, k=k, d0=d0, g=gint, words=tuple(sorted(words)),
                name=f"bch(m={m},d>={d0},n={n},k={k})")


def build_bch_codes(nmax=25, max_words=MAX_WORDS):
    """Familia BCH encurtada: a unica fonte que cobre n=17..26.

    BCH(m,d0) tem n=2^m-1. Para chegar a n alvo <= 2^m-1, encurta s = n_bch - n
    coordenadas (fixa em 0). Encurtar preserva d APENAS se as s coordenadas
    removidas forem escolhidas bem; fixar as ultimas s em 0 e remover pode
    destruir o codigo (medido: razao 0,016 em n=17,d=6).

    Aqui NAO encurtamos: devolvemos o BCH completo. Quem quiser encurtar tem
    que declarar d conservadoramente (d0 - s), e a medicao mostrara se vale.
    Declarar d0 apos encurtar e' o bug: gerou 6 violacoes.
    """
    out = []
    for m in (5, 6):
        for d0 in (4, 6, 8, 10, 12, 14, 16):
            try:
                n2, k2 = bch_dimension(m, d0)
                if (1 << k2) > max_words:
                    continue
                b = bch(m, d0, max_words=max_words)
            except Exception:
                continue
            out.append(dict(n=b["n"], d=b["d0"], words=b["words"], name=b["name"]))
    return out


def bch_dimension(m: int, d0: int) -> tuple:
    """(n, k) de BCH(m,d0) SEM enumerar -- para saber quanto encurtar."""
    f = GF2m(m)
    used = set()
    deg = 0
    for i in range(1, d0):
        roots = _minpoly_roots(f, f.pow(f.exp[1], i))
        if used.intersection(roots):
            continue
        used.update(roots)
        deg += len(_minpoly(f, f.pow(f.exp[1], i))) - 1
    return f.order, f.order - deg


def shorten_cyclic(b, s: int, which="last") -> dict:
    """Encurta um codigo ciclico fixando s coordenadas em 0. d preservado."""
    n, words = b["n"], b["words"]
    if which == "last":
        pos = list(range(n - s, n))
    else:
        pos = list(range(s))
    mask = 0
    for p in pos:
        mask |= 1 << p
    out = set()
    for w in words:
        if w & mask == 0:
            x = w
            # remover as posicoes, preservando ordem
            y = 0
            shift = 0
            for p in range(n):
                if p in pos:
                    continue
                if (x >> p) & 1:
                    y |= 1 << shift
                shift += 1
            out.add(y)
    return dict(n=n - s, k=b["k"], d0=b["d0"], words=tuple(sorted(out)),
                g=b["g"], name=f"short{b['name']},{s}")


def puncture_cyclic(b, s: int) -> dict:
    """Perfura: remove s coordenadas. d >= d0 - s."""
    n, words = b["n"], b["words"]
    pos = set(range(n - s, n))
    out = set()
    for w in words:
        y = 0
        shift = 0
        for p in range(n):
            if p in pos:
                continue
            if (w >> p) & 1:
                y |= 1 << shift
            shift += 1
        out.add(y)
    return dict(n=n - s, k=b["k"], d0=max(1, b["d0"] - s),
                words=tuple(sorted(out)), g=b["g"],
                name=f"punct{b['name']},{s}")


if __name__ == "__main__":
    # Dimensoes sem enumerar (para n grande) + sanidade de uma enumeravel.
    print("--- dimensoes BCH (n, k) ---")
    for m in (4, 5, 6, 7, 8):
        for d0 in (3, 4, 6, 8, 10, 12):
            try:
                n, k = bch_dimension(m, d0)
                print(f"  m={m} d0={d0:2d}: n={n:3d} k={k:3d}  "
                      f"(enumeravel: {'sim' if (1<<k) <= 2**18 else 'NAO'})")
            except Exception as e:
                print(f"  m={m} d0={d0:2d}: erro {e}")

    print("\n--- sanidade enumeravel: peso minimo >= d0 ---")
    for m, d0 in [(4, 4), (4, 6), (5, 6), (5, 8), (5, 11), (6, 6)]:
        n, k = bch_dimension(m, d0)
        if (1 << k) > 2 ** 18:
            print(f"  m={m} d0={d0}: k={k} nao enumeravel, pulo (nao finjo)")
            continue
        b = bch(m, d0)
        wmin = min(bin(w).count("1") for w in b["words"] if w)
        ok = wmin >= d0
        print(f"  m={m} d0={d0:2d}: n={b['n']:2d} k={b['k']:2d} "
              f"peso min={wmin:2d} {'OK' if ok else '<<< FALHA'}  ({b['name']})")
