"""Criterio de aceitacao do gerador (passo 1, docs/04 §7).

Pergunta unica: as construcoes algebricas reproduzem os limites INFERIORES
da tabela de Brouwer? Se nao reproduzem os classicos, nao vao achar nada novo.

Dois problemas praticos que este arquivo resolve:

1. Verificacao de distancia e' O(M^2) e M chega a 2^22 na tabela. Impossivel.
   Solucao: para codigo LINEAR, d = peso minimo de palavra nao-nula, que e'
   O(M*n). Exato, nao aproximado. Para o resto, cap explicito em MAX_VERIFY.

2. Construcoes precisam ser eficientes. Representamos codigo linear por
   (n, k, base de geradores) e enumeramos so quando precisa.

Fontes dos LBs: mesma pagina de Brouwer lida em docs/04.
"""
import json
import sys

from algebraic import (Code, MAX_WORDS, basis, extend, golay, hamming,
                       is_linear_exact, lexicode, product, puncture,
                       reed_muller, repetition, shorten, simplex, span)

MAX_VERIFY = 4000          # acima disso so verificamos codigos lineares


def min_distance(ws, n, linear=None):
    """Distancia minima EXATA. O(M*n) se linear, O(M^2) se nao.

    linear=True -> d = peso minimo de palavra nao-nula. Exato para codigo
    linear. Um codigo NAO-linear pode ter palavra de peso pequeno sem que a
    distancia seja pequena; confundir os dois SUBESTIMA d, e escrever d num
    dado que nao o tem e' o erro que invalida a tabela.
    """
    M = len(ws)
    if M <= 1:
        return n + 1
    if linear is None:
        linear = is_linear_exact(ws, n)
    if linear:
        return min(bin(w).count("1") for w in ws if w)
    if M > MAX_VERIFY:
        return None                      # nao verificavel honestamente
    best = n + 1
    L = list(ws)
    for i in range(M):
        a = L[i]
        for j in range(i + 1, M):
            dd = bin(a ^ L[j]).count("1")
            if dd < best:
                best = dd
                if best == 1:
                    return 1
    return best


# --------------------------------------------------- LBs da tabela de Brouwer
TABLE_LB = {
    # d=4
    (6, 4): 4, (7, 4): 8, (8, 4): 16, (9, 4): 20, (10, 4): 40, (11, 4): 72,
    (12, 4): 144, (13, 4): 256, (14, 4): 512, (15, 4): 1024, (16, 4): 2048,
    (17, 4): 3072, (18, 4): 6144, (19, 4): 12288, (20, 4): 24576,
    (21, 4): 40960, (22, 4): 81920, (23, 4): 163840, (24, 4): 327680,
    (25, 4): 524288, (26, 4): 1048576,
    # d=6
    (6, 6): 2, (7, 6): 2, (8, 6): 2, (9, 6): 4, (10, 6): 6, (11, 6): 12,
    (12, 6): 24, (13, 6): 32, (14, 6): 64, (15, 6): 128, (16, 6): 256,
    (17, 6): 260, (18, 6): 512, (19, 6): 1024, (20, 6): 2048,
    (21, 6): 3072, (22, 6): 4096, (23, 6): 8192, (24, 6): 16384,
    (25, 6): 20480,
    # d=8
    (8, 8): 2, (9, 8): 2, (10, 8): 2, (11, 8): 2, (12, 8): 4, (13, 8): 4,
    (14, 8): 8, (15, 8): 16, (16, 8): 32, (17, 8): 36, (18, 8): 64,
    (19, 8): 128, (20, 8): 256, (21, 8): 512, (22, 8): 1024,
    (23, 8): 2048, (24, 8): 4096, (25, 8): 4096, (26, 8): 4104,
    # d=10
    (10, 10): 2, (11, 10): 2, (12, 10): 2, (13, 10): 2, (14, 10): 2,
    (15, 10): 4, (16, 10): 4, (17, 10): 6, (18, 10): 10, (19, 10): 20,
    (20, 10): 40, (21, 10): 42, (22, 10): 64, (23, 10): 96, (24, 10): 136,
    # d=12
    (12, 12): 2, (13, 12): 2, (14, 12): 2, (15, 12): 2, (16, 12): 2,
    (17, 12): 2, (18, 12): 4, (19, 12): 4, (20, 12): 6, (21, 12): 8,
    (22, 12): 12, (23, 12): 24, (24, 12): 48,
}


# ------------------------------------------------------------------ catalogo
def build_catalog(nmax=25):
    """Todos os codigos alcancaveis por composicao de profundidade <= 2."""
    base = []
    for r in (2, 3, 4):
        try:
            base.append(hamming(r))
        except Exception:
            pass
    for r in (2, 3, 4, 5):
        try:
            base.append(simplex(r))
        except Exception:
            pass
    for r, m in ((1, 3), (1, 4), (1, 5), (2, 4), (2, 5)):
        try:
            base.append(reed_muller(r, m))
        except Exception:
            pass
    try:
        base.append(golay())
    except Exception:
        pass
    for n in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13):
        base.append(repetition(n))

    derived = list(base)
    # extend, qualquer perfuracao/encurtamento
    for c in base:
        for fn in (extend,):
            try:
                d = fn(c)
                if d.n <= nmax and len(d.words) <= MAX_WORDS:
                    derived.append(d)
            except Exception:
                pass
        for j in range(c.n):
            for fn in (shorten, puncture):
                try:
                    d = fn(c, j)
                    if d.n <= nmax and len(d.words) <= MAX_WORDS:
                        derived.append(d)
                except Exception:
                    pass
    # produtos dos pequenos
    smalls = [c for c in base if len(c.words) <= 128 and c.n <= 12]
    for a in smalls:
        for b in smalls:
            try:
                d = product(a, b)
                if d.n <= nmax and len(d.words) <= MAX_WORDS:
                    derived.append(d)
            except Exception:
                pass
    # lexicodes (lineares por construcao, e' o que cobre os valores nao-2^k)
    for n in range(6, 17):
        for dd in (4, 6, 8, 10, 12):
            if dd > n:
                continue
            try:
                c = lexicode(n, dd)
                if len(c.words) <= MAX_WORDS:
                    derived.append(c)
            except Exception:
                pass

    # BCH encurtado: a unica familia que cobre n = 17..26 (medido em docs/05)
    try:
        from bch import build_bch_codes
        for e in build_bch_codes(nmax=nmax, max_words=MAX_WORDS):
            if e["n"] <= nmax:
                derived.append(Code(e["n"], e["d"], e["words"], e["name"]))
    except ImportError:
        pass

    return derived


def main():
    catalog = build_catalog(int(sys.argv[2]) if len(sys.argv) > 2 else 25)
    # Indexa por (n, d_DECLARADO): o que o operador garante. Indexar por
    # d_real permite que um codigo de d=6 preencha uma celula de d=4 e
    # infle a tabela (bug de circularidade ja cometido).
    best = {}
    violations = []
    for c in catalog:
        r = min_distance(c.words, c.n)
        if r is None:
            continue
        if r < c.d:
            violations.append(dict(name=c.name, n=c.n, d_decl=c.d, d_real=r))
            continue                    # operador mentiu: nao entra no catalogo
        key = (c.n, c.d)
        if key not in best or len(c.words) > len(best[key].words):
            best[key] = c

    # Quantas celulas da tabela tem (n,d) exatamente como declarado?
    rows = []
    for (n, d), lb in sorted(TABLE_LB.items()):
        got = best.get((n, d))
        size = len(got.words) if got else 0
        rows.append(dict(
            n=n, d=d, lb_table=lb, size_reached=size,
            name=got.name if got else None,
            ratio=round(size / lb, 4) if lb else None,
            reached=size >= lb,
            over=size > lb,             # impossivel: LB publicado = maximo conhecido
        ))

    ok = [r for r in rows if r["reached"]]
    over = [r for r in rows if r["over"]]
    res = dict(
        rows=rows, violations=violations,
        summary=dict(
            n_cells=len(rows),
            n_reached=len(ok),
            n_over=len(over),
            frac_reached=round(len(ok) / len(rows), 4),
            catalog_size=len(catalog),
            n_violations=len(violations),
            mean_ratio=round(sum(r["ratio"] for r in rows) / len(rows), 4),
        ),
    )
    return res


if __name__ == "__main__":
    r = main()
    dest = sys.argv[1] if len(sys.argv) > 1 else "algebraic_reach.json"
    with open(dest, "w") as f:
        json.dump(r, f, indent=1)
    s = r["summary"]
    print(json.dumps(s, indent=1))
    print(f"\n  {'n':>3} {'d':>3} {'LB':>8} {'alcancado':>10} {'razao':>7}  construcao")
    for x in r["rows"]:
        mark = "OK" if x["reached"] else "  "
        print(f"  {x['n']:3d} {x['d']:3d} {x['lb_table']:8d} {x['size_reached']:10d} "
              f"{x['ratio']:7.3f} {mark} {x['name'] or '-'}")
