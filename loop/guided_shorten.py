"""Encurtamento GUIADO: escolher quais coordenadas remover, nao as ultimas.

Medido em docs/05 §4: encurtar fixando as ultimas s coordenadas em 0 da
razao 0,016 -- destroi o codigo. A tabela de Brouwer em n=17..26 vem de
encurtamento escolhido e de BCH em bases nao primitivas.

Aqui testamos se escolha local resolve. Para um codigo ciclico (BCH),
a funcao peso define quais coordenadas carregam a estrutura. Estrategia:

  para cada s, escolher as s coordenadas cuja REMOCAO preserva mais palavras
  (i.e., maximiza quantas palavras tem 0 naquelas posicoes).

Como o codigo e' ciclico, a distribuicao de zeros em cada coordenada e'
uniforme -- entao encurtar qualquer conjunto da o mesmo tamanho. O ganho
vem de escolher coordenadas que, alem de zerar, deixem a distancia alta.

Verificacao: o d real e' SEMPRE remedido. Se cair, a construcao morre.
"""
import itertools
import json
from collections import Counter

from bch import bch, bch_dimension
from reach_table import TABLE_LB, min_distance

MAX_WORDS = 2 ** 18        # trava: encurtamento enumerando palavras


def zeros_at(words, n, pos):
    """Quantas palavras tem 0 na coordenada pos."""
    return sum(1 for w in words if not (w >> pos) & 1)


def shorten_guided(words, n, n_tgt):
    """Remove s = n - n_tgt coordenadas, escolhendo as que preservam mais palavras.

    Guloso: a cada passo remove a coordenada com MAIOR contagem de zeros
    (mais palavras sobrevivem) e reescreve. Recalcula o d no fim.
    """
    s = n - n_tgt
    if s <= 0:
        return None
    cur = list(words)
    cur_n = n
    removed = []
    for _ in range(s):
        best_pos, best_cnt = None, -1
        for pos in range(cur_n):
            c = zeros_at(cur, cur_n, pos)
            if c > best_cnt:
                best_cnt, best_pos = c, pos
        if best_cnt == 0:
            return None                 # ninguem tem 0 ali: remover destroi tudo
        nxt = []
        for w in cur:
            if (w >> best_pos) & 1:
                continue
            lo = w & ((1 << best_pos) - 1)
            hi = (w >> (best_pos + 1)) << best_pos
            nxt.append(lo | hi)
        cur = nxt
        cur_n -= 1
        removed.append(best_pos)
        if not cur:
            return None
        # poda cedo: se a distancia ja caiu abaixo do alvo, nao adianta
    return cur, cur_n, removed


def try_bch_guided():
    """Para cada BCH enumeravel, encurta guiado ate todos n <= n_bch."""
    out = []
    for m in (5, 6):
        for d0 in (4, 6, 8, 10, 12, 14):
            n2, k2 = bch_dimension(m, d0)
            if (1 << k2) > MAX_WORDS:
                continue
            try:
                b = bch(m, d0, max_words=MAX_WORDS)
            except Exception:
                continue
            words, n_bch = b["words"], b["n"]
            for n_tgt in range(max(6, n_bch - 20), n_bch):
                if (n_tgt, d0) not in TABLE_LB:
                    continue
                try:
                    res = shorten_guided(words, n_bch, n_tgt)
                except Exception:
                    continue
                if res is None:
                    continue
                ws, nn, removed = res
                d_real = min_distance(ws, nn)
                if d_real is None:
                    continue
                out.append(dict(
                    n=nn, d_decl=d0, d_real=d_real, size=len(ws),
                    lb=TABLE_LB[(n_tgt, d0)],
                    name=f"guided(bch(m={m},d>={d0}),n->{nn})",
                ))
    return out


def main():
    rows = try_bch_guided()
    # agrega por (n,d): melhor tamanho
    best = {}
    for r in rows:
        key = (r["n"], r["d_real"])       # d REAL: e' o que vale
        if key not in best or r["size"] > best[key]["size"]:
            best[key] = r

    cells, reached = [], 0
    for (n, d), r in sorted(best.items()):
        lb = TABLE_LB.get((n, d))
        if lb is None:
            continue
        cells.append(dict(n=n, d=d, lb=lb, size=r["size"],
                          ratio=round(r["size"] / lb, 4),
                          name=r["name"], reached=r["size"] >= lb))
        if r["size"] >= lb:
            reached += 1

    res = dict(
        rows=cells,
        summary=dict(
            n_cells=len(cells), n_reached=reached,
            frac=round(reached / len(cells), 4) if cells else 0,
            mean_ratio=round(sum(c["ratio"] for c in cells) / len(cells), 4)
            if cells else 0,
        ),
    )
    return res


if __name__ == "__main__":
    r = main()
    with open("guided_shorten.json", "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r["summary"], indent=1))
    print(f"\n  {'n':>3} {'d':>3} {'LB':>7} {'alc':>7} {'razao':>6}  nome")
    for c in r["rows"]:
        m = "OK" if c["reached"] else "  "
        print(f"  {c['n']:3d} {c['d']:3d} {c['lb']:7d} {c['size']:7d} "
              f"{c['ratio']:6.3f} {m} {c['name']}")
