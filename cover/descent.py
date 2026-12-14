"""Descida com warm start: acha um k viavel e desce de 1 em 1.

Por que isso e' diferente de tabu.solve: partindo de k=UB (que e' apertado ou
otimo), o tabu comeca de um codigo ALEATORIO e nao chega. Medido: n=9 k=62
deixa 10 palavras descobertas; em k=67 ja cobre. Falta herdar estrutura.

Algoritmo (o padrao em recordes de codigos de cobertura):
  1. sobe k ate achar viavel (busca exponencial) -> k0
  2. k = k0 - 1; remove a palavra de MENOR perda; repara com tabu de k fixo
  3. se viavel, aceita e volta a 2. Se falhar N vezes, para.

Toda aceitacao passa por cover_ok. Nada mais conta.
"""
import json
import random
import sys
import time

from covering import TABLE_K, _error_patterns, cover_ok


def _mk(n, R):
    errs = _error_patterns(n, R)
    size = 1 << n
    ball = {w: [w ^ e for e in errs] for w in range(size)}
    return size, errs, ball


def _counts(code, ball, size):
    cnt = [0] * size
    for w in code:
        for x in ball[w]:
            cnt[x] += 1
    return cnt


def repair(n, R, code, iters, rng, n_in=8, n_out=80):
    """Tabu com |codigo| fixo; devolve (unc, code) minimizando descobertas."""
    size, errs, ball = _mk(n, R)
    code = set(code)
    k = len(code)
    cnt = _counts(code, ball, size)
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

    tenure = max(3, k // 40 + 4)
    tabu = {}
    best_unc, best_code = len(unc), sorted(code)
    for it in range(1, iters + 1):
        if not unc:
            return 0, sorted(code)
        w = min(unc, key=lambda x: -sum(1 for y in ball[x] if cnt[y] > 0))
        cands = [c for c in ball[w] if c not in code]
        if not cands:
            unc.discard(w)
            continue
        rng.shuffle(cands)
        outs = sorted(code, key=lambda c: sum(1 for x in ball[c] if cnt[x] == 1))
        best_move, best_d = None, 1 << 30
        for ci in cands[:n_in]:
            for co in outs[:n_out]:
                if tabu.get(co, 0) > it:
                    continue
                swap(co, ci)
                d = len(unc)
                swap(ci, co)
                if d < best_d:
                    best_d, best_move = d, (co, ci)
            if best_d < len(unc) - 4:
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
                return 0, best_code
    return best_unc, best_code


def climb(n, R, start, iters, rng, cap):
    """Sobe k ate achar viavel. Devolve (k_viavel, code) ou (None, None)."""
    t0 = time.time()
    k = max(1, start)
    size = 1 << n
    while time.time() - t0 < cap:
        code = rng.sample(range(size), k)
        unc, c = repair(n, R, code, iters, rng)
        if unc == 0 and cover_ok(c, n, R):
            return k, c, round(time.time() - t0, 1)
        k = max(k + 1, int(k * 1.06))
    return None, None, round(time.time() - t0, 1)


def descend(n, R, ub, iters, rng, cap, max_fail=4):
    """Warm-start descent a partir de um viavel."""
    t0 = time.time()
    log = []
    k0, code, secs = climb(n, R, ub, iters, rng, cap * 0.35)
    log.append(dict(phase="climb", k=k0, t=secs))
    if code is None:
        return None, log, round(time.time() - t0, 1)
    best = list(code)
    fails = 0
    while time.time() - t0 < cap and len(best) > 1:
        size, errs, ball = _mk(n, R)
        cnt = _counts(best, ball, size)
        # remove a palavra de menor perda
        victim = min(best, key=lambda c: sum(1 for x in ball[c] if cnt[x] == 1))
        trial = [c for c in best if c != victim]
        unc, cand = repair(n, R, trial, iters, rng)
        log.append(dict(phase="descend", k=len(trial), unc=unc,
                        t=round(time.time() - t0, 1)))
        if unc == 0 and cover_ok(cand, n, R):
            best, fails = list(cand), 0
        else:
            fails += 1
            if fails >= max_fail:
                break
    return best, log, round(time.time() - t0, 1)


if __name__ == "__main__":
    cells = json.loads(sys.argv[1]) if len(sys.argv) > 1 else [[9, 1]]
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 800
    cap = float(sys.argv[3]) if len(sys.argv) > 3 else 120.0
    out = {"runs": []}
    for n, R in cells:
        lb, ub = TABLE_K.get(n, (None, None))
        t0 = time.time()
        code, log, secs = descend(n, R, ub, iters, random.Random(31 * n + R), cap)
        if code is None:
            print(f"n={n:2d} R={R}: nenhum viavel em {secs}s", flush=True)
            out["runs"].append(dict(n=n, R=R, size=None, lb=lb, ub=ub,
                                    seconds=secs, log=log))
            continue
        s = len(code)
        ok = cover_ok(code, n, R)
        rec = dict(n=n, R=R, size=s, cover_ok=ok, lb=lb, ub=ub,
                   beats_ub=bool(ub and s < ub), equals_ub=bool(ub and s == ub),
                   hits_lb=bool(lb and s == lb), below_lb=bool(lb and s < lb),
                   seconds=round(time.time() - t0, 1), log=log, code=code)
        out["runs"].append(rec)
        mark = ("ABAIXO DO LB (BUG!)" if rec["below_lb"] else
                "MELHOROU UB" if rec["beats_ub"] else
                "empatou UB" if rec["equals_ub"] else "pior que UB")
        print(f"n={n:2d} R={R} achado={s:6d} tabela=[{lb},{ub}] "
              f"cobre={ok} {rec['seconds']:6.1f}s  {mark}", flush=True)
    with open("descent.json", "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(dict(n_runs=len(out["runs"]),
                          n_verified=sum(1 for r in out["runs"]
                                         if r.get("cover_ok"))), indent=1))
