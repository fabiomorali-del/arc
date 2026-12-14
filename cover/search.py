"""Gerador para codigos de cobertura: guloso vetorizado + remocao monotona.

Reescrito duas vezes, cada uma por um bug medido:

  (1) Python puro nao terminava n=14 (O(2^n * V * passos)). Vetorizado.
  (2) `covered[allw ^ c] = True` marca TODAS as 2^n palavras, porque XOR por
      c e' bijecao. Sintoma: achado=1 em todo n, "abaixo do limite inferior
      de Keri" -- impossivel, logo pego. Correto e' marcar {c ^ e : |e| <= R}.
  (3) `while improved` com movimentos de TAMANHO IGUAL ciclava para sempre
      (A -> B -> A). Sintoma: exit 124 em n=8, que o guloso puro resolve em
      0,26 s. Correcao: so remocao monotona (tamanho estritamente decrescente)
      neste modulo; reposicionamento fica para uma rotina separada e limitada.

O verificador (covering.cover_ok) NAO compartilha codigo com este modulo.
"""
import json
import sys
import time

import numpy as np

from covering import TABLE_K, _error_patterns, cover_ok

MAX_N = 18


def _cover_of(c, errs):
    return int(c) ^ errs


def greedy_np(n, R, rng):
    """Cobertura gulosa: a cada passo a palavra com maior ganho marginal.

    gain[c] = |{c ^ e : |e| <= R e ainda nao coberto}|, calculado de uma vez
    para todos os c por soma sobre os vetores de erro.
    """
    size = 1 << n
    covered = np.zeros(size, dtype=bool)
    errs = np.array(_error_patterns(n, R), dtype=np.int64)
    allw = np.arange(size, dtype=np.int64)
    nleft = size
    code = []
    while nleft > 0:
        gain = np.zeros(size, dtype=np.int64)
        for e in errs:
            gain += ~covered[allw ^ e]
        m = int(gain.max())
        if m <= 0:
            break
        cands = np.flatnonzero(gain == m)
        c = int(cands[rng.integers(len(cands))])
        code.append(c)
        ball = c ^ errs
        fresh = ball[~covered[ball]]
        covered[ball] = True
        nleft -= int(fresh.size)
    return code


def remove_redundant(code, n, R):
    """Remove palavras cuja bola e' inteiramente coberta pelas outras.

    Monotona: cada iteracao reduz estritamente len(code), logo termina.
    Usa contagem incremental (int16) em vez de recomputar a uniao.
    """
    errs = np.array(_error_patterns(n, R), dtype=np.int64)
    size = 1 << n
    code = [int(c) for c in code]
    cnt = np.zeros(size, dtype=np.int16)
    for c in code:
        np.add.at(cnt, _cover_of(c, errs), 1)
    changed = True
    while changed:
        changed = False
        for c in list(code):
            ball = _cover_of(c, errs)
            if int(cnt[ball].min()) >= 2:      # cada palavra da bola tem outra
                np.add.at(cnt, ball, -1)
                code.remove(c)
                changed = True
    return code


def search(n, R, iters, seed):
    """Multiplas reinicializacoes gulosas + remocao. Devolve o menor."""
    rng = np.random.default_rng(seed)
    best, hist = None, []
    for it in range(iters):
        c = remove_redundant(greedy_np(n, R, rng), n, R)
        if best is None or len(c) < len(best):
            best = c
            hist.append(dict(iter=it, size=len(c)))
    return best, hist


def report(n, R, code):
    ok = cover_ok(code, n, R)
    lb, ub = TABLE_K.get(n, (None, None))
    s = len(code)
    return dict(n=n, R=R, size=s, cover_ok=ok,
                lb_published=lb, ub_published=ub,
                beats_ub=bool(ub is not None and s < ub),
                hits_lb=bool(lb is not None and s == lb),
                below_lb=bool(lb is not None and s < lb),
                ratio_to_ub=(round(s / ub, 4) if ub else None),
                code=sorted(int(x) for x in code))


if __name__ == "__main__":
    targets = [int(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1
                                else ["8", "9", "10"])]
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    out = dict(runs=[])
    for n in targets:
        lb, ub = TABLE_K[n]
        t0 = time.time()
        best, hist = search(n, 1, iters, seed=1000 + n)
        rec = report(n, 1, best)
        rec["seconds"] = round(time.time() - t0, 2)
        rec["history"] = hist
        out["runs"].append(rec)
        mark = ("BATEU LB" if rec["hits_lb"] else
                ("ABAIXO DO LB (BUG!)" if rec["below_lb"] else ""))
        print(f"n={n:2d} R=1 achado={rec['size']:6d} tabela=[{lb},{ub}] "
              f"razao={rec['ratio_to_ub']} cobre={rec['cover_ok']} "
              f"{rec['seconds']:6.2f}s {mark}", flush=True)
    with open("cover_search.json", "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(dict(
        n_runs=len(out["runs"]),
        all_verified=all(r["cover_ok"] for r in out["runs"]),
        n_hits_lb=sum(1 for r in out["runs"] if r["hits_lb"]),
        n_beats_ub=sum(1 for r in out["runs"] if r["beats_ub"]),
        n_below_lb=sum(1 for r in out["runs"] if r["below_lb"]),
        mean_ratio=round(float(np.mean([r["ratio_to_ub"] for r in out["runs"]
                                        if r["ratio_to_ub"]])), 4),
    ), indent=1))
