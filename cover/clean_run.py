"""Corrida limpa no alvo n=10, apos corrigir o bug de np.add.at.

O bug: `cnt[ws[:,None] ^ E[None,:]] += 1` sobrescreve indices repetidos em
vez de somar (fancy-index += nao acumula). A bola de w contem w^0 = w, e
havia colisoes; cnt ficava MENOR que a verdade, entao `uncovered()` mentia
para baixo (dizia 0 com 10 descobertos reais). TODAS as medicoes anteriores
deste arquivo estavam contaminadas.

Agora: contador conferido por recontagem Python pura (check()==0) e codigo
final conferido por cover_ok.
"""
import json
import sys
import time
import multiprocessing as mp

import numpy as np

from ruin import ruin_rebuild
from covering import cover_ok

ALVOS = {
    "n9_62": (9, 62),
    "n10_120": (10, 120),
    "n10_124": (10, 124),
    "n11_192": (11, 192),
    "n11_185": (11, 185),
    "n12_380": (12, 380),
}


def job(args):
    name, n, k, secs, seed = args
    rng = np.random.default_rng(seed)
    t0 = time.time()
    unc, code, it, hist = ruin_rebuild(n, 1, k, rng, seconds=secs)
    ok = cover_ok(code, n, 1) if unc == 0 else False
    if unc == 0 and not ok:
        return {"name": name, "bad": True, "code": code}
    return {"name": name, "n": n, "k": k, "seed": seed, "unc": unc,
            "it": it, "dt": time.time() - t0, "verified": bool(ok),
            "code": code if unc == 0 else None,
            "hist": hist[-3:]}


if __name__ == "__main__":
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
    seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    which = sys.argv[3].split(",") if len(sys.argv) > 3 else list(ALVOS)
    jobs = []
    for name in which:
        n, k = ALVOS[name]
        for s in range(seeds):
            jobs.append((name, n, k, secs, 1000 + s))
    print(f"{len(jobs)} corridas x {secs}s ({mp.cpu_count()} nucleos)")
    t0 = time.time()
    with mp.Pool(min(len(jobs), mp.cpu_count())) as pool:
        res = pool.map(job, jobs, chunksize=1)
    print(f"parede: {time.time()-t0:.1f}s\n")
    out = {}
    for name in which:
        rs = [r for r in res if r["name"] == name]
        if not rs:
            continue
        bad = [r for r in rs if r.get("bad")]
        uncs = sorted(r["unc"] for r in rs)
        best = min(rs, key=lambda r: r["unc"])
        out[name] = {"min_unc": uncs[0], "med": uncs[len(uncs)//2],
                     "max": uncs[-1], "resolved": sum(1 for r in rs if r["verified"]),
                     "n": len(rs), "best_code": best["code"]}
        print(f"{name:9s} min_unc={uncs[0]:3d} med={uncs[len(uncs)//2]:3d} "
              f"max={uncs[-1]:3d} resolvidos={out[name]['resolved']}/{len(rs)}"
              + ("  <<< CONTADOR INCONSISTENTE" if bad else ""))
        if best["code"]:
            print(f"           codigo verificado com {len(best['code'])} palavras")
    json.dump(out, open("clean_run.json", "w"), indent=1)
    print("\n-> clean_run.json")
