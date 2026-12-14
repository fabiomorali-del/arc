"""DESCIDA EM K partindo de uma semente ESTRUTURADA, com reparo LNS exato.

DESCOBERTAS QUE DEFINIRAM ESTE PROTOCOLO (todas medidas em docs/07)
  1. SLS com k fixo satura (n=10: 22-28 descobertos em 120 s).
  2. Construcao pura e' rasa (constructors: so ham7>D>D>D=128).
  3. Descida com SLS como reparador nao descia de 124 (otimo local estrito).
  4. LNS por transformada coordenada e' EXATO por passo (9/9 vs forca bruta)
     e a descida em M decrescente FUNCIONA (n=9: 100 -> 76 em 100 s).
  5. M grande e' PIOR: n=9 M=100 -> 76, M=120 -> 79, M=150 -> 82.

  5 e' contraintuitivo e util: redundancia criada com muita folga nao sai
  depois. Logo o ponto de partida deve ter FOLGA MINIMA.

ESTE ARQUIVO
  Semente dada (duplicacao n=10 = 124, ou qualquer codigo verificado).
  Loop: remove a palavra de menor perda unica; repara com LNS mas permitindo
  estado inviavel (repara em duas fases: primeiro reduz descobertos, aceita
  piora temporaria com tabu); aceita k-1 SO se cover_ok.
"""
import json, sys, time
import numpy as np

from lns import LNS
from covering import cover_ok


def repair_hard(n, R, code, budget, rng, patience=8):
    """LNS que aceita piora temporaria com lista tabu, para sair de plato."""
    st = LNS(n, R, code)
    t0 = time.time()
    it = 0
    best = st.uncovered()
    best_code = st.words()
    stale = 0
    tabu = np.zeros(st.size, dtype=np.int64)
    while time.time() - t0 < budget:
        it += 1
        if st.uncovered() == 0:
            return st.words(), it
        ws = st.words()
        rng.shuffle(ws)
        improved = False
        for o in ws:
            cur = st.uncovered()
            c, _ = st.best_position(o)
            t = st.trial(o, c)
            if t < cur:
                st.cnt[o ^ st.E] -= 1
                st.code[o] = False
                st.cnt[c ^ st.E] += 1
                st.code[c] = True
                improved = True
                if st.uncovered() == 0:
                    return st.words(), it
            elif t <= cur and tabu[c] <= it:
                st.cnt[o ^ st.E] -= 1
                st.code[o] = False
                st.cnt[c ^ st.E] += 1
                st.code[c] = True
                tabu[o] = it + 5
                improved = True
        u = st.uncovered()
        if u < best:
            best, best_code, stale = u, st.words(), 0
        else:
            stale += 1
        if stale >= patience:
            st = LNS(n, R, best_code)
            for _ in range(4):
                ws = st.words()
                o = int(ws[rng.integers(len(ws))])
                c = int(rng.integers(st.size))
                if not st.code[c]:
                    st.cnt[o ^ st.E] -= 1
                    st.code[o] = False
                    st.cnt[c ^ st.E] += 1
                    st.code[c] = True
            stale = 0
    return (st.words() if st.uncovered() == 0 else None), it


def descend_from(n, R, code, floor_k, budget, rng, log=None):
    cur = list(code)
    assert cover_ok(cur, n, R), "semente precisa ser verificada"
    print(f"  semente: k={len(cur)} verificada")
    while len(cur) > floor_k:
        st = LNS(n, R, cur)
        ws = st.words()
        # perda unica de cada palavra (pontos que so ela cobre)
        loss = []
        for o in ws:
            uniq = sum(1 for x in (o ^ st.E)
                       if np.count_nonzero(st.cnt[x ^ st.E]) == 1)
            loss.append((uniq, o))
        loss.sort()
        got = None
        for uniq, v in loss[:3]:
            trial = [w for w in ws if w != v]
            res, it = repair_hard(n, R, trial, budget, rng)
            if res is not None and len(res) == len(trial) and cover_ok(res, n, R):
                got = res
                break
        if got is None:
            print(f"  parede: k={len(cur)-1} nao fecha (tentou 3 vitimas)")
            break
        cur = got
        print(f"    k={len(cur)} FECHOU e verificado")
        if log is not None:
            log.append({"k": len(cur), "code": cur})
    return len(cur), cur


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    R = 1
    floor_k = int(sys.argv[2]) if len(sys.argv) > 2 else 118
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 40.0
    which = sys.argv[4] if len(sys.argv) > 4 else "dup"
    print(f"n={n} R={R} descida a partir de semente '{which}' ate {floor_k}")
    if which == "dup":
        from hybrid import load_seed
        from constructors import dupl
        n9 = load_seed()
        code, nn = dupl(n9, 9)
        assert nn == n
    else:
        d = json.load(open(which))
        code = d["code"]
    log = []
    t0 = time.time()
    k, code = descend_from(n, R, code, floor_k, budget,
                           np.random.default_rng(11), log)
    print(f"\nRESULTADO: k={k}  {time.time()-t0:.1f}s  cover_ok={cover_ok(code,n,R)}")
    json.dump({"n": n, "R": R, "k": k, "code": code, "log": log},
              open(f"desc_from_n{n}.json", "w"), indent=1)
    print(f"-> desc_from_n{n}.json   (UB publicada n=10: 120)")
