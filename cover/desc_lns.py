"""DESCIDA EM M DECRESCENTE com LNS exato como reparador (protocolo de Marosi).

O QUE FALTAVA
  Testei: busca a k FIXO (satura), construcao pura (rasa), descida com SLS
  como reparador (era 124 e nao descia). Nunca testei:
    comecar com M > alvo, reparar com a transformada coordenada (que avalia
    TODAS as posicoes), e so entao remover 1.
  Marosi descreve exatamente isso: "sequence of searches at decreasing M".

PROTOCOLO
  M = alvo + folga. Roda LNS com |C|=M ate convergir (unc=0).
  Remove a palavra de menor contribuicao unica -> |C| = M-1, repara com LNS.
  Aceita so se unc==0 E cover_ok. Repete. O custo e' honesto e registrado.
"""
import json, sys, time
import numpy as np

from lns import LNS
from covering import cover_ok


def repair(n, R, code, budget, rng, k_target=None):
    """LNS com |C| fixo em len(code) ate cobrir ou estourar budget."""
    st = LNS(n, R, code)
    t0 = time.time()
    it = 0
    while time.time() - t0 < budget:
        it += 1
        if st.uncovered() == 0:
            return st.words(), it, time.time() - t0
        ws = st.words()
        rng.shuffle(ws)
        for o in ws:
            cur = st.uncovered()
            c, _ = st.best_position(o)
            if st.trial(o, c) < cur:
                st.cnt[o ^ st.E] -= 1
                st.code[o] = False
                st.cnt[c ^ st.E] += 1
                st.code[c] = True
                if st.uncovered() == 0:
                    return st.words(), it, time.time() - t0
    return (st.words() if st.uncovered() == 0 else None), it, time.time() - t0


def descend(n, R, start_M, floor_k, budget, seed=0, log=None):
    rng = np.random.default_rng(seed)
    code = rng.choice(1 << n, size=start_M, replace=False).tolist()
    cur, it, dt = repair(n, R, code, budget, rng)
    if cur is None:
        return None, f"M={start_M}: nem o ponto de partida fechou em {budget}s"
    while len(cur) > floor_k:
        st = LNS(n, R, cur)
        ws = st.words()
        loss = sorted(ws, key=lambda o: sum(1 for x in (o ^ st.E)
                                            if np.count_nonzero(st.cnt[x ^ st.E]) == 1))
        ok_new = None
        for v in loss[:3]:
            trial = [w for w in ws if w != v]
            got, it2, dt2 = repair(n, R, trial, budget, rng)
            if got is not None and len(got) == len(trial) and cover_ok(got, n, R):
                ok_new = got
                break
        if ok_new is None:
            break
        cur = ok_new
        print(f"    k={len(cur)} FECHOU ({dt2:.1f}s)")
        if log is not None:
            log.append({"k": len(cur), "code": cur})
    return len(cur), cur


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    R = 1
    start_M = int(sys.argv[2]) if len(sys.argv) > 2 else 140
    floor_k = int(sys.argv[3]) if len(sys.argv) > 3 else 108
    budget = float(sys.argv[4]) if len(sys.argv) > 4 else 30.0
    print(f"n={n} R={R}: M decrescente {start_M} -> {floor_k}, reparo LNS {budget}s")
    log = []
    t0 = time.time()
    k, code = descend(n, R, start_M, floor_k, budget, seed=7, log=log)
    print(f"\nRESULTADO: k={k}   tempo total {time.time()-t0:.1f}s")
    if isinstance(code, list):
        print(f"cover_ok = {cover_ok(code, n, R)}")
        json.dump({"n": n, "R": R, "k": k, "code": code, "log": log},
                  open(f"desc_lns_n{n}.json", "w"), indent=1)
        print(f"-> desc_lns_n{n}.json")
