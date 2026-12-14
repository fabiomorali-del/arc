"""Onde o LP de Delsarte exato morde e onde nao morde.  [v2: cache]

Mesma pergunta de probe_open.py, mas com o resultado do certify() guardado
em disco -- o LP exact_vertex pode ser combinatorial e nao vale refazer.
"""
import json
import os
import sys

from test_delsarte import OPEN_GAPS
from delsarte import certify

CACHE = "certify_cache.json"


def certify_cached(n, d):
    cache = {}
    if os.path.exists(CACHE):
        with open(CACHE) as f:
            cache = json.load(f)
    key = f"{n},{d}"
    if key in cache:
        return cache[key]
    c = certify(n, d)
    rec = dict(ok=c.get("ok"), bound_int=c.get("bound_int"),
               bound_float=c.get("bound_float"), method=c.get("method"),
               reason=c.get("reason"))
    cache[key] = rec
    with open(CACHE, "w") as f:
        json.dump(cache, f, indent=1)
    return rec


def main():
    rows = []
    for (n, d), (lb, ub) in sorted(OPEN_GAPS.items()):
        c = certify_cached(n, d)
        ub_cert = c.get("bound_int")
        rows.append(dict(
            n=n, d=d, lb_lit=lb, ub_lit=ub,
            ub_delsarte=ub_cert,
            ub_delsarte_float=c.get("bound_float"),
            method=c.get("method"),
            gains_vs_lit=None if ub_cert is None else ub - ub_cert,
            residual=None if ub_cert is None else ub_cert - lb,
            closes=None if ub_cert is None else (ub_cert == lb),
        ))
    ok = [r for r in rows if r["ub_delsarte"] is not None]
    return dict(
        rows=rows,
        summary=dict(
            n_cases=len(rows), n_certified=len(ok),
            n_closes=sum(1 for r in rows if r["closes"]),
            n_improves_lit=sum(1 for r in ok if (r["gains_vs_lit"] or 0) > 0),
            tight_vs_lit=sum(1 for r in ok if r["gains_vs_lit"] == 0),
            best_gain=max((r["gains_vs_lit"] or 0) for r in ok) if ok else None,
        ),
    )


if __name__ == "__main__":
    r = main()
    dest = sys.argv[1] if len(sys.argv) > 1 else "open_gaps.json"
    with open(dest, "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r["summary"], indent=1))
