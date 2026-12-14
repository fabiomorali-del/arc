"""Gerador 3 — busca tabu com medicao exata do movimento (swap/rollback).

Historico medido neste repo:
  v1 guloso puro        -> nao terminava n=14
  v2 guloso vetorizado  -> razao 1,29 do UB publicado
  v3 SAT exato          -> controle n<=5 OK, UNSAT em n=10 estoura o tempo
  v4 tabu (delta por swap/rollback) -> n=8 k=32 COBERTO em 1,9 s
  v5 tabu (delta analitico + poda)  -> FALHOU ate em n=8 k=32
       causa: a poda "d >= best_d -> break" usa gi-loss, que NAO e' cota
       confiavel do delta exato (a correcao das interseccoes pode ser
       negativa). Poda invalida descarta o movimento bom e o loop cicla.
  v6 este: politica do v4 (delta medido, correto por construcao), com
       candidatos restritos e orcamento por k. Nada de cota inferior.

VERIFICACAO: covering.cover_ok (Python puro, independente deste modulo).
"""
import json
import random
import sys
import time

from covering import TABLE_K, _error_patterns, cover_ok


def tabu_run(n, R, k, iters, rng, n_in=6, n_out=60):
    """|codigo| = k fixo; minimiza descobertas. Devolve (unc, code, done)."""
    size = 1 << n
    errs = _error_patterns(n, R)
    ball = {w: [w ^ e for e in errs] for w in range(size)}
    cnt = [0] * size
    code = set(rng.sample(range(size), k))
    for w in code:
        for x in ball[w]:
            cnt[x] += 1
    unc = {x for x in range(size) if cnt[x] == 0}

    def swap(out, inn):
        for x in ball[out]:
            cnt[x] -= 1
            if cnt[x] == 0:
                unc.add(x)
        for x in ball[inn]:
            if cnt[x] == 0:
                unc.discard(x)
            cnt[x] += 1
        code.discard(out)
        code.add(inn)

    tenure = max(3, k // 50 + 3)
    tabu = {}
    best_unc, best_code = len(unc), sorted(code)
    for it in range(1, iters + 1):
        if not unc:
            return 0, sorted(code), True
        w = next(iter(unc))
        cands = [c for c in ball[w] if c not in code]
        if not cands:
            unc.discard(w)
            continue
        rng.shuffle(cands)
        outs = list(code)
        rng.shuffle(outs)
        best_move, best_d = None, 1 << 30
        for ci in cands[:n_in]:
            for co in outs[:n_out]:
                if tabu.get(co, 0) > it:
                    continue
                swap(co, ci)
                d = len(unc)
                swap(ci, co)                 # rollback exato
                if d < best_d:
                    best_d, best_move = d, (co, ci)
            if best_d <= len(unc) - 3:
                break
        if best_move is None:
            tabu.clear()
            continue
        co, ci = best_move
        swap(co, ci)
        tabu[co] = it + tenure + rng.randrange(tenure + 1)
        if len(unc) < best_unc:
            best_unc, best_code = len(unc), sorted(code)
            if best_unc == 0:
                return 0, best_code, True
    return best_unc, best_code, False


def solve(n, R, k_start, iters, rng, time_cap, max_fail=3):
    """Desce k enquanto cobrir; reinicia no mesmo k ate max_fail vezes."""
    t0 = time.time()
    hist, k, best, fails = [], k_start, None, 0
    while k >= 1 and time.time() - t0 < time_cap:
        unc, c, done = tabu_run(n, R, k, iters, rng)
        hist.append(dict(k=k, unc=unc, done=done, t=round(time.time() - t0, 1)))
        if done:
            best, k, fails = c, k - 1, 0
        else:
            fails += 1
            if fails >= max_fail:
                break
    return best, hist, round(time.time() - t0, 1)


def _report(n, R, code, lb, ub, secs, hist):
    ok = cover_ok(code, n, R)
    s = len(code)
    return dict(n=n, R=R, size=s, cover_ok=ok, lb=lb, ub=ub,
                beats_ub=bool(ub and s < ub), equals_ub=bool(ub and s == ub),
                hits_lb=bool(lb and s == lb), below_lb=bool(lb and s < lb),
                seconds=secs, hist=hist, code=code)


if __name__ == "__main__":
    cells = json.loads(sys.argv[1]) if len(sys.argv) > 1 else [[10, 1]]
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
    cap = float(sys.argv[3]) if len(sys.argv) > 3 else 90.0
    out = {"runs": []}
    for n, R in cells:
        lb, ub = TABLE_K.get(n, (None, None))
        t0 = time.time()
        code, hist, secs = solve(n, R, ub, iters, random.Random(13 * n + R), cap)
        if code is None:
            print(f"n={n:2d} R={R}: falhou no UB={ub} ({secs}s)", flush=True)
            out["runs"].append(dict(n=n, R=R, size=None, lb=lb, ub=ub,
                                    seconds=secs, hist=hist))
            continue
        rec = _report(n, R, code, lb, ub, round(time.time() - t0, 1), hist)
        out["runs"].append(rec)
        mark = ("ABAIXO DO LB (BUG!)" if rec["below_lb"] else
                "MELHOROU UB" if rec["beats_ub"] else
                "empatou UB" if rec["equals_ub"] else "pior que UB")
        print(f"n={n:2d} R={R} achado={rec['size']:6d} tabela=[{lb},{ub}] "
              f"cobre={rec['cover_ok']} {rec['seconds']:6.1f}s  {mark}",
              flush=True)
    with open("tabu_search.json", "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(dict(
        n_runs=len(out["runs"]),
        n_verified=sum(1 for r in out["runs"] if r.get("cover_ok")),
        n_beats=sum(1 for r in out["runs"] if r.get("beats_ub")),
        n_equals=sum(1 for r in out["runs"] if r.get("equals_ub")),
        n_below_lb=sum(1 for r in out["runs"] if r.get("below_lb")),
    ), indent=1))
