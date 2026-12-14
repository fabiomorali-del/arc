"""SAT atacando o UPPER BOUND de K(n,1) -- a assimetria nao explorada.

Insight: SAT e' rapido para ACHAR (SAT) e lento para REFUTAR (UNSAT).
Eu usei SAT para tentar fechar o LB (UNSAT) e estourou o tempo. Nunca testei
SAT procurando MELHORAR o UB. A instancia e' minuscula:

  n=10: 2^10 = 1024 variaveis, 1024 clausulas de cobertura de tamanho 11.

SIMETRIA: o problema e' invariante por translacao (C cobre iff C^x cobre).
Logo WLOG a palavra 0 esta' no codigo. Isso fixa x_0=1 e corta o espaco por
2^n. Sem isso o solver redescobre a mesma solucao 1024 vezes.

Se SAT -> achamos codigo de tamanho <= k (candidato a RECORDE).
Se UNSAT -> K(n,1) > k, prova forte (mas provavelmente caro).
Se timeout -> nenhuma conclusao. Reportar como sem conclusao, nunca como UNSAT.
"""
import json
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import CNF
from pysat.solvers import Cadical195


def build(n, R, k, fix_zero=True):
    size = 1 << n
    errs = [0]
    for i in range(n):
        errs.append(1 << i)
    cnf = CNF()
    for w in range(size):
        cnf.append([((w ^ e) + 1) for e in errs])
    if fix_zero:
        cnf.append([1])                    # x_0 = 1 (simetria de translacao)
    card = CardEnc.atmost(lits=list(range(1, size + 1)), bound=k,
                          top_id=size, encoding=EncType.seqcounter)
    for cl in card.clauses:
        cnf.append(cl)
    return cnf


def solve(n, k, timeout=None):
    from covering import cover_ok
    t0 = time.time()
    cnf = build(n, 1, k)
    s = Cadical195(bootstrap_with=cnf.clauses)
    st = "UNKNOWN"
    try:
        st = "SAT" if s.solve() else "UNSAT"
    except Exception as e:
        st = f"ERRO {e}"
    rec = dict(n=n, k=k, status=st, nv=cnf.nv, ncls=len(cnf.clauses),
               seconds=round(time.time() - t0, 2))
    if st == "SAT":
        model = s.get_model()
        code = [v - 1 for v in model if 1 <= v <= (1 << n)]
        rec["size"] = len(code)
        rec["cover_ok"] = cover_ok(code, n, 1)
        rec["code"] = sorted(code)
    s.delete()
    return rec


if __name__ == "__main__":
    n = int(sys.argv[1]); k = int(sys.argv[2])
    r = solve(n, k)
    print(json.dumps({kk: v for kk, v in r.items() if kk != "code"}, indent=1))
    if "code" in r:
        json.dump(r, open(f"sat_ub_{n}_{k}.json", "w"), indent=1)
