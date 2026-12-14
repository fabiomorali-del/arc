"""Gerador sensivel a estrutura: operadores algebricos fechados sobre codigos.

Motivo (medido em docs/04): mutacao cega sobre bits alcanca 20-54% do otimo
conhecido. A construcao de Hamming (1950) vence busca evolutiva de 2026 por
ordem de grandeza. Logo o gerador tem que operar sobre CONSTRUCOES, nao sobre
palavras.

Todo operador devolve um Code (n, d_declarado, palavras, nome). O d declarado
e' o que o operador GARANTE; o d real e' sempre remedido por realizados().
Nada aqui e' confiavel por construcao -- so depois de verificado.

Referencia de bootstrapping: F. J. MacWilliams & N. J. A. Sloane, The Theory
of Error-Correcting Codes (1977), cap. 1, 13, 18.
"""
from dataclasses import dataclass
from itertools import combinations

__all__ = [
    "Code", "repetition", "hamming", "simplex", "reed_muller", "golay",
    "from_parity_check", "extend", "shorten", "puncture", "product",
    "concatenate", "dual_of_linear", "lexicode", "realized",
    "basis", "span", "is_linear_exact",
]

MAX_WORDS = 2 ** 17          # trava dura: acima disso nao enumeramos


@dataclass(frozen=True)
class Code:
    n: int
    d: int                   # garantido pelo operador
    words: tuple
    name: str
    linear: bool = True      # span linear? -> permite d = peso minimo, O(M n)

    def __post_init__(self):
        if len(self.words) > MAX_WORDS:
            raise ValueError(f"{self.name}: {len(self.words)} > MAX_WORDS")
        if len(set(self.words)) != len(self.words):
            # Deduplicar e' parte da definicao. Palavra repetida nao aumenta
            # codigo e infla toda contagem de tamanho (bug ja cometido).
            raise ValueError(f"{self.name}: palavras duplicadas")


# ----------------------------------------------------------------- construcoes
def repetition(n: int) -> Code:
    return Code(n, n, (0, (1 << n) - 1), f"rep({n})")


def hamming(r: int) -> Code:
    """[2^r-1, 2^r-1-r, 3]. H tem colunas = binario de 1..n.

    CUIDADO (bug ja cometido aqui): o bit de paridade na posicao `p` e'
        XOR dos bits de DADO nas posicoes `pos` com (pos & p) != 0.
    Escrever `cw & p` trata p como mascara de bits, nao como posicao, e
    destroi a distancia minima (d_real sai 1 em vez de 3).
    """
    if r > 4:
        raise ValueError("hamming(r>4): enumeracao explode (use from_parity_check)")
    n = (1 << r) - 1
    data_pos = [p for p in range(1, n + 1) if p & (p - 1)]
    par_pos = [1 << b for b in range(r)]
    words = set()
    for m in range(1 << len(data_pos)):
        bits = [0] * (n + 1)                # 1-indexado
        for i, p in enumerate(data_pos):
            bits[p] = (m >> i) & 1
        for p in par_pos:
            s = 0
            for pos in range(1, n + 1):
                if pos != p and (pos & p):
                    s ^= bits[pos]
            bits[p] = s
        cw = 0
        for pos in range(1, n + 1):
            if bits[pos]:
                cw |= 1 << (pos - 1)
        words.add(cw)
    return Code(n, 3, tuple(sorted(words)), f"ham({r})")


def simplex(r: int) -> Code:
    """[2^r-1, r, 2^(r-1)]: dual do Hamming, 2^r palavras."""
    n = (1 << r) - 1
    words = []
    for m in range(1 << r):
        cw = 0
        for pos in range(1, n + 1):
            if bin(m & pos).count("1") & 1:
                cw |= 1 << (pos - 1)
        words.append(cw)
    return Code(n, 1 << (r - 1), tuple(words), f"simplex({r})")


def reed_muller(r: int, m: int) -> Code:
    """RM(r,m): n=2^m, d=2^(m-r), palavras = avaliacoes de monomios grau<=r."""
    monos = []
    for deg in range(r + 1):
        for combo in combinations(range(m), deg):
            monos.append(combo)
    if (1 << len(monos)) > MAX_WORDS:
        raise ValueError(f"rm({r},{m}): {1<<len(monos)} palavras > MAX_WORDS")
    n = 1 << m
    words = []
    for mask in range(1 << len(monos)):
        cw = 0
        for x in range(n):
            v = 0
            for i, mono in enumerate(monos):
                if (mask >> i) & 1 and all((x >> b) & 1 for b in mono):
                    v ^= 1
            if v:
                cw |= 1 << x
        words.append(cw)
    return Code(n, 1 << (m - r), tuple(words), f"rm({r},{m})")


def golay() -> Code:
    """[23,12,7] ciclico, gerador x^11+x^10+x^6+x^5+x^4+x^2+1 = 0xC75."""
    g = 0xC75
    words = set()
    for m in range(1 << 12):
        prod = 0
        for i in range(12):
            if (m >> i) & 1:
                prod ^= g << i
        words.add(prod)          # grau max 22 < 23: nao precisa reduzir
    return Code(23, 7, tuple(sorted(words)), "golay(23,12,7)")


def from_parity_check(d: int, n: int, r: int = None) -> Code:
    """Codigo linear por matriz de paridade H construida GULOSA.

    d>=4 exige: nenhuma coluna 0, colunas distintas, e nenhuma coluna igual a
    soma de duas outras (conjunto soma-livre em F_2^r). Para d>4 generaliza:
    nenhuma soma de ate d-1 colunas pode dar zero.

    Escolhe H com r linhas por busca gulosa sobre F_2^r \\ {0}, em ordem
    canonica. Se conseguir n colunas, o codigo tem 2^(n-r) palavras e d>=d.
    """
    if r is None:
        r = max(1, (n).bit_length())        # 2^r > n
    dim = n - r
    if dim < 0 or dim > 17:
        raise ValueError(f"from_parity_check(d={d},n={n},r={r}): dim={dim} inviavel")
    limit = 1 << r
    cands = [c for c in range(1, limit)]
    # ordena por peso crescente: colunas leves primeiro restringem menos
    cands.sort(key=lambda c: (bin(c).count("1"), c))

    H = []
    # mantem o conjunto de todas as somas de subconjuntos de H de tamanho <= d-1
    sums = {0}
    for c in cands:
        if len(H) == n:
            break
        # adicionar c ok se nenhuma soma existente de tamanho <= d-2 colide
        new = set()
        ok = True
        for s in sums:
            for k in range(d - 2, -1, -1):
                pass
        # forma direta: testa todas as combinacoes de H + [c] de tamanho <= d-1
        trial = H + [c]
        bad = False
        for t in range(2, d):
            if bad:
                break
            for combo in combinations(trial, t):
                x = 0
                for y in combo:
                    x ^= y
                if x == 0:
                    bad = True
                    break
        if not bad:
            H.append(c)
    if len(H) < n:
        raise ValueError(f"from_parity_check: so {len(H)} colunas de {n} "
                         f"com r={r}, d={d}")

    # palavras = nucleo de H, por enumeracao das 2^dim mensagens (sistematico)
    words = []
    for m in range(1 << dim):
        cw = 0
        for i in range(dim):
            if (m >> i) & 1:
                cw |= 1 << i
        # preenche paridades: para cada linha de H, xor das posicoes de dado
        for row in range(r):
            # linha row de H e' bit row de cada coluna H[j]
            par = 0
            for j in range(n - r):
                if (H[j] >> row) & 1 and (cw >> j) & 1:
                    par ^= 1
            # posicao de paridade = n-r + row
            if par:
                cw |= 1 << (n - r + row)
        words.append(cw)
    return Code(n, d, tuple(words), f"pcheck(d={d},n={n},r={r})")


# -------------------------------------------------------------------- operadores
def extend(c: Code) -> Code:
    """Bit de paridade total: d -> d+1 se d impar, senao d."""
    ws = []
    for w in c.words:
        p = bin(w).count("1") & 1
        ws.append(w | (p << c.n))
    return Code(c.n + 1, c.d + (1 if c.d & 1 else 0), tuple(ws), f"ext({c.name})")


def _drop_bit(w: int, j: int) -> int:
    lo = w & ((1 << j) - 1)
    return lo | ((w >> (j + 1)) << j)


def shorten(c: Code, j: int) -> Code:
    """Fixa coordenada j = 0 e apaga. d preservado."""
    ws = set()
    for w in c.words:
        if not (w >> j) & 1:
            ws.add(_drop_bit(w, j))
    return Code(c.n - 1, c.d, tuple(sorted(ws)), f"short({c.name},{j})")


def puncture(c: Code, j: int) -> Code:
    """Apaga coordenada j. Garante d-1 (pode ser mais)."""
    ws = set(_drop_bit(w, j) for w in c.words)
    return Code(c.n - 1, max(1, c.d - 1), tuple(sorted(ws)), f"punct({c.name},{j})")


def basis(ws, n):
    """Base do span por eliminacao gaussiana com pivo no bit mais alto.

    CUIDADO (bug ja cometido aqui): `x = min(x, x ^ y)` NAO elimina pivo --
    so troca por um valor menor, e a "base" resultante nao gera o span. O
    sintoma foi product(ham(2), rep(3)) dando 2 palavras em vez de 8.
    A eliminacao correta zera o bit de pivo de x usando y, nao compara.
    """
    piv = {}                       # bit_pivo -> vetor com esse pivo
    for w in ws:
        x = w
        while x:
            p = x.bit_length() - 1
            if p in piv:
                x ^= piv[p]
            else:
                piv[p] = x
                break
    return [piv[p] for p in sorted(piv, reverse=True)]


def span(b, n):
    """Enumeracao do span de uma base. Retorna tupla ordenada."""
    ws = [0]
    for e in b:
        ws += [w ^ e for w in ws]
    return tuple(sorted(set(ws)))


def is_linear_exact(ws, n):
    """EXATO: 0 in ws e |span(ws)| == |ws|  =>  span(ws) == ws.

    Mais forte que amostrar pares XOR. Usado por min_distance para decidir
    se `d = peso minimo` vale -- se nao vale, usar o atalho subestima d.
    """
    s = set(ws)
    if 0 not in s:
        return False
    b = basis(s, n)
    return (1 << len(b)) == len(s)


def product(a: Code, b: Code) -> Code:
    """Codigo produto padrao: [n1*n2, k1*k2, d1*d2].

    DIMENSAO k1*k2, NAO k1+k2 (bug ja cometido aqui). O conjunto
    {u (x) v : u in a, v in b} tem so 2^{k1+k2} elementos e e' apenas o
    conjunto de tensores de POSTO 1 -- nao e' o codigo produto. O codigo
    produto e' o SPAN dos tensores, dimensao k1*k2, tamanho 2^{k1 k2}, e
    so ele satisfaz d = d1*d2.

    Custo: 2^{k1 k2} palavras, enumeradas por XOR. Trava em MAX_WORDS.
    """
    ba, bb = basis(a.words, a.n), basis(b.words, b.n)
    dim = len(ba) * len(bb)
    if (1 << dim) > MAX_WORDS:
        raise ValueError(f"product: dim={dim} -> {1<<dim} > MAX_WORDS")
    gens = []
    for x in ba:
        for y in bb:
            w = 0
            for i in range(a.n):
                if (x >> i) & 1:
                    base = i * b.n
                    for j in range(b.n):
                        if (y >> j) & 1:
                            w |= 1 << (base + j)
            gens.append(w)
    ws = span(basis(gens, a.n * b.n), a.n * b.n)
    return Code(a.n * b.n, a.d * b.d, ws, f"prod({a.name},{b.name})")


def concatenate(outer: Code, inner: Code, q: int) -> Code:
    """Concatenacao: outer (N,D) sobre alfabeto q, inner (n,d) com q palavras.

    Resultado (N*n, D*d). Precisa de |inner| >= q e um mapa simbolo->palavra.
    """
    if len(inner.words) < q:
        raise ValueError(f"concatenate: inner tem {len(inner.words)} < q={q}")
    table = sorted(inner.words)[:q]
    ws = []
    for ow in outer.words:
        w = 0
        for i in range(outer.n):
            sym = (ow >> (i * 0)) & 0
            sym = 0
            # outer sobre alfabeto q: extrai q-ario de base q
            sym = (ow // (q ** i)) % q
            w |= table[sym] << (i * inner.n)
        ws.append(w)
    return Code(outer.n * inner.n, outer.d * inner.d, tuple(ws),
                f"cat({outer.name},{inner.name})")


def dual_of_linear(c: Code) -> Code:
    """Dual de um codigo LINEAR (so valido se as palavras fecham sob XOR)."""
    ws = set(c.words)
    if (0 not in ws) or any((a ^ b) not in ws for a in list(ws)[:40] for b in list(ws)[:40]):
        raise ValueError(f"{c.name}: nao e' linear, dual indefinido")
    # base por eliminacao gaussiana
    basis = []
    for w in sorted(ws, reverse=True):
        x = w
        for b in basis:
            x = min(x, x ^ b)
        if x:
            basis.append(x)
            basis.sort(reverse=True)
    # dual = {v : v . b = 0 para toda b da base}
    dual = []
    n = c.n
    for v in range(1 << n):
        if all(bin(v & b).count("1") & 1 == 0 for b in basis):
            dual.append(v)
    if len(dual) > MAX_WORDS:
        raise ValueError("dual: grande demais")
    return Code(n, 1, tuple(dual), f"dual({c.name})")


def lexicode(n: int, d: int) -> Code:
    """Lexicode guloso: ordem colex, adiciona se distancia >= d dos escolhidos.

    E' o lexicode de Conway & Sloane (1990) -- linear por construcao.
    Custo O(2^n * |escolhidos|). Limitado por MAX_WORDS e por n<=19.
    """
    if n > 19:
        raise ValueError(f"lexicode(n={n}): enumeracao de 2^n acima do razoavel")
    chosen = []
    for w in range(1 << n):
        ok = True
        for v in chosen:
            if bin(w ^ v).count("1") < d:
                ok = False
                break
        if ok:
            chosen.append(w)
    return Code(n, d, tuple(chosen), f"lexi({n},{d})")


# ------------------------------------------------------------------ verificacao
def realized(c: Code) -> dict:
    """Mede (n, d_real, tamanho) independentemente do operador."""
    ws = list(c.words)
    if len(set(ws)) != len(ws):
        return dict(ok=False, n=c.n, size=len(ws), d_real=None,
                    reason="palavras repetidas")
    if any(w < 0 or (w >> c.n) for w in ws):
        return dict(ok=False, n=c.n, size=len(ws), d_real=None,
                    reason="palavra fora de n bits")
    mind = c.n + 1
    for i in range(len(ws)):
        a = ws[i]
        for j in range(i + 1, len(ws)):
            dd = bin(a ^ ws[j]).count("1")
            if dd < mind:
                mind = dd
    return dict(ok=True, n=c.n, size=len(ws), d_real=mind)


if __name__ == "__main__":
    checks = [
        (repetition(6), 6, 6, 2),
        (hamming(3), 7, 3, 16),
        (hamming(4), 15, 3, 2048),
        (simplex(3), 7, 4, 8),
        (simplex(4), 15, 8, 16),
        (reed_muller(1, 4), 16, 8, 32),
        (golay(), 23, 7, 4096),
    ]
    print(f"{'nome':16s} {'n':>3} {'d_decl':>6} {'d_real':>6} {'tam':>7} {'esperado':>9}  ok")
    for c, n, d, size in checks:
        r = realized(c)
        good = (r["n"] == n and r["d_real"] == d and r["size"] == size)
        print(f"{c.name:16s} {r['n']:3d} {c.d:6d} {str(r['d_real']):>6} "
              f"{r['size']:7d} {size:9d}  {'SIM' if good else '<<< NAO'}")
