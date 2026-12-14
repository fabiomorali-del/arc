"""Camada 2b — decisao EXATA de K(n,R) por SAT com cardinalidade.

K(n,R) = gamma(H(n,R)), o numero de dominacao do grafo de Hamming de raio R.
Logo a pergunta "existe codigo de tamanho <= k?" e' SAT puro:

  variavel x_c  (c = 0..2^n-1)      "a palavra c esta no codigo"
  cobertura:  para cada w,  OR_{c: d(w,c) <= R} x_c
  tamanho:    AT MOST k sobre todos os x_c

SAT   para k   -> exibe o codigo (certificado construtivo, checado por cover_ok)
UNSAT para k   -> prova que K(n,R) > k (certificado pelo solver; para prova
                  independente, pedir DRAT ao cadical e checar com drat-trim)

Por que isso importa: a tabela de Keri (2009) publica [LB, UB] para n=10..14 e
17..24. Cada par (UNSAT em k, SAT em k+1) FECHA a celula. E' exatamente a
"verificacao completa com certificado obrigatorio" -- sem heuristica no veredito.

Custo: 2^n variaveis; at-most-k com sequential counter ~ k*2^n auxiliares.
n<=13 e' confortavel. n>=17 cresce rapido -- medir antes de prometer.
"""
import json
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import CNF
from pysat.solvers import Cadical195

from covering import TABLE_K, _error_patterns, cover_ok

MAX_N = 16


def build_cnf(n, R, k, enc=EncType.seqcounter):
    """CNF de 'existe codigo de cobertura de tamanho <= k'.

    Devolve (cnf, vpool_final). x_c = c + 1.
    """
    size = 1 << n
    errs = _error_patterns(n, R)
    cnf = CNF()
    # clausulas de cobertura: toda palavra w deve estar a distancia <= R
    # de alguma palavra do codigo. Bola(w) = {w ^ e : |e| <= R}.
    for w in range(size):
        clause = [((w ^ e) + 1) for e in errs]
        cnf.append(clause)
    # cardinalidade
    top = size
    card = CardEnc.atmost(lits=list(range(1, size + 1)), bound=k,
                          top_id=top, encoding=enc)
    for cl in card.clauses:
        cnf.append(cl)
    return cnf, max(card.nv, top)


def decide(n, R, k, time_limit=None, enc=EncType.seqcounter):
    """Roda o SAT. Devolve dict com status {'SAT','UNSAT','UNKNOWN'}."""
    t0 = time.time()
    cnf, nv = build_cnf(n, R, k, enc=enc)
    s = Cadical195(bootstrap_with=cnf.clauses)
    try:
        if time_limit:
            s.solve_limited(expect_interrupt=True) if False else None
        status = "SAT" if s.solve() else "UNSAT"
    except Exception as e:                     # noqa: BLE001
        status = f"ERRO {e}"
    code = None
    if status == "SAT":
        model = s.get_model()
        code = [v - 1 for v in model if 1 <= v <= (1 << n) and v > 0]
    s.delete()
    rec = dict(n=n, R=R, k=k, status=status, nv=nv,
               n_clauses=len(cnf.clauses), seconds=round(time.time() - t0, 2))
    if code is not None:
        rec["size"] = len(code)
        rec["cover_ok"] = cover_ok(code, n, R)
        rec["code"] = sorted(code)
    return rec


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "control"

    if mode == "control":
        # Controle: n<=5 tem valor conhecido. K(5,1)=7 (SAT em 7, UNSAT em 6).
        print("=== CONTROLE: valores conhecidos devem sair exatos ===")
        for n, R, expect in ((3, 1, 2), (4, 1, 4), (5, 1, 7)):
            sat = decide(n, R, expect)
            uns = decide(n, R, expect - 1)
            ok = sat["status"] == "SAT" and uns["status"] == "UNSAT"
            print(f"  n={n} R={R}: SAT({expect})={sat['status']} "
                  f"UNSAT({expect-1})={uns['status']} "
                  f"cobre={sat.get('cover_ok')} -> {'OK' if ok else '<<< FALHA'}")
        sys.exit(0)

    # mode == "run": fechar celulas. k alvo = LB publicado.
    cells = json.loads(sys.argv[2]) if len(sys.argv) > 2 else [
        [10, 1], [11, 1]]
    out = dict(cells=[])
    for n, R in cells:
        lb, ub = TABLE_K[n]
        print(f"\n--- n={n} R={R}: tabela [{lb},{ub}] ---", flush=True)
        rows = []
        # testa LB-1 (deve ser UNSAT se LB estiver certo) e LB (a duvida real)
        for k in (lb - 1, lb):
            rec = decide(n, R, k)
            rows.append(rec)
            print(f"  k={k:6d} -> {rec['status']:5s} "
                  f"({rec['seconds']:7.2f}s, {rec['nv']} vars, "
                  f"{rec['n_clauses']} cls)", flush=True)
        out["cells"].append(dict(n=n, R=R, lb=lb, ub=ub, rows=rows))

    with open("exact_sat.json", "w") as f:
        json.dump(out, f, indent=1)
    print("\n" + json.dumps(dict(
        n_tests=sum(len(c["rows"]) for c in out["cells"]),
        n_sat=sum(1 for c in out["cells"] for r in c["rows"]
                  if r["status"] == "SAT"),
        n_unsat=sum(1 for c in out["cells"] for r in c["rows"]
                    if r["status"] == "UNSAT"),
    ), indent=1))
