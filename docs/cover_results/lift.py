"""Lifting: a extensao correta, no lugar da duplicacao.

DUPLICACAO (chain.py): C x {0,1} -> 2|C| palavras. Medido n=10 -> 124 (UB 120).

PREMISSA ERRADA COMETIDA AQUI (e pega pelo cover_ok, nao por mim):
  escrevi "L = {c||0} deixa descobertas as (w,1) com d(w,C) = R".
  FALSO. Como d((c,0),(w,1)) = d(c,w) + 1 (o ultimo bit difere),
  (c,0) so' cobre (w,1) quando d(c,w) <= R-1.
  Verificado em probe.py: n=3, c=0, w=011 -> d((c,0),(w,1)) = 3 > R=1.
  Logo o anel residual e' { (w,1) : d(w,C) = R }, e ele e' coberto por
  palavras (x,1) -- mas o codigo tem de ser conferido, nao argumentado.

LIFTING CORRETO:
  L = { c||0 : c in C }                              (metade v=0 totalmente coberta)
  S = { (w,1) : d(w,C) = R }                          (o que falta)
  acrescenta D de palavras (x,1) que cubram S no raio R.
  Resultado: |C| + |D| palavras.

Tudo verificado por covering.cover_ok antes de contar.
"""
import json
import random
import sys
import time

from covering import TABLE_K, _error_patterns, cover_ok


def distances_to(C, n):
    """d(w,C) para todo w em {0,1}^n. O(2^n |C|) com popcount do Python."""
    size = 1 << n
    dc = [n + 1] * size
    for c in C:
        for w in range(size):
            d = (w ^ c).bit_count()
            if d < dc[w]:
                dc[w] = d
    return dc


def ring_set(C, n, R):
    """S = {w : d(w,C) == R} -- exatamente as palavras que L deixa descobertas."""
    dc = distances_to(C, n)
    return [w for w in range(1 << n) if dc[w] == R]


def cover_subset(targets, n, R, rng, max_steps=100000):
    """Guloso para cobrir SO um subconjunto `targets`, com raio R.

    Candidatos: uniao das bolas dos alvos (qualquer ponto fora disso nao cobre
    nada e e' desperdicio). Ganho contado exato sobre o conjunto restante.
    Sem teto artificial de passos -- o teto anterior (200) truncava o anel e
    deixava o codigo incompleto (sintoma: cover_ok=False em n=12).
    """
    errs = _error_patterns(n, R)
    ball = {w: [w ^ e for e in errs] for w in range(1 << n)}
    need = set(targets)
    chosen = []
    for _ in range(max_steps):
        if not need:
            break
        cands = set()
        for w in need:
            cands.update(ball[w])
        best, best_gain = None, 0
        for cand in cands:
            g = 0
            for x in ball[cand]:
                if x in need:
                    g += 1
            if g > best_gain:
                best_gain, best = g, cand
        if best is None:
            break                      # alvo inalcancavel com este raio
        chosen.append(best)
        for x in ball[best]:
            need.discard(x)
    return chosen, len(need)


def lift(C, n, R, rng, max_steps=100000):
    """Devolve (codigo em n+1 bits, diagnostico). Verificado pelo chamador."""
    S = ring_set(C, n, R)
    D, left = cover_subset(S, n, R, rng, max_steps=max_steps)
    new = [c for c in C]                                  # (c, 0)
    new += [x | (1 << n) for x in D]                      # (x, 1)
    return new, dict(ring=len(S), added=len(D), uncovered_ring=left)


if __name__ == "__main__":
    seed_json = sys.argv[1]
    n_end = int(sys.argv[2])
    d = json.load(open(seed_json))
    run = d["runs"][0] if "runs" in d else d["chain"][0]
    code, n = list(run["code"]), run["n"]
    print(f"semente n={n} |C|={len(code)} ok={cover_ok(code, n, 1)}", flush=True)
    out = dict(chain=[])
    rng = random.Random(4242)
    while n < n_end:
        t0 = time.time()
        code, diag = lift(code, n, 1, rng)
        n += 1
        lb, ub = TABLE_K.get(n, (None, None))
        ok = cover_ok(code, n, 1)
        rec = dict(n=n, size=len(code), lb=lb, ub=ub, cover_ok=ok,
                   **diag, seconds=round(time.time() - t0, 1),
                   beats_ub=bool(ub and len(code) < ub),
                   equals_ub=bool(ub and len(code) == ub),
                   below_lb=bool(lb and len(code) < lb), code=code)
        out["chain"].append(rec)
        json.dump(out, open("lift.json", "w"), indent=1)
        print(f"n={n:2d} ring={diag['ring']:6d} added={diag['added']:5d} "
              f"total={len(code):6d} tabela=[{lb},{ub}] cobre={ok} "
              f"{rec['seconds']:5.1f}s", flush=True)
    print(json.dumps(dict(all_verified=all(r["cover_ok"] for r in
                                           out["chain"]),
                          n_beats=sum(1 for r in out["chain"]
                                      if r["beats_ub"])), indent=1))
