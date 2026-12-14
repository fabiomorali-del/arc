"""Teste de falsificacao do certificador de Delsarte.

Regra: certificar(n,d) devolve um limite superior para A(n,d).
Se em algum caso certificado < tamanho de um codigo CONSTRUIDO e verificado,
o certificador esta errado -- sem discussao.

Rodamos:
  (1) construcoes reais (codigo de Hamming, repeticao, simplex) verificadas
      por verify_code -> dao limites INFERIORES legitimos;
  (2) certificados duais exatos -> limites SUPERIORES;
  (3) checagem: inferior <= superior em todos os casos.
"""
import json
import sys

from delsarte import certify, verify_code

# ---------------------------------------------------------------- construcoes
def hamming(r):
    """Codigo de Hamming [2^r-1, 2^r-1-r, 3]. Devolve (n, palavras, d)."""
    n = (1 << r) - 1
    words = []
    for m in range(1 << n):
        # mensagem = bits nas posicoes nao-potencia-de-2
        data = [(m >> i) & 1 for i in range(n - r)]
        cw = [0] * n
        di = 0
        for pos in range(1, n + 1):
            if pos & (pos - 1):          # nao e' potencia de 2 -> dado
                cw[pos - 1] = data[di]
                di += 1
        for b in range(r):               # paridade
            p = 1 << b
            s = 0
            for pos in range(1, n + 1):
                if pos != p and (pos & p):
                    s ^= cw[pos - 1]
            cw[p - 1] = s
        words.append(sum(cw[i] << i for i in range(n)))
    return n, words, 3


def repetition(n, d):
    return n, [0, (1 << n) - 1], d


def simplex(r):
    """Simplex code [2^r-1, r, 2^(r-1)] -> 2^r codewords."""
    n = (1 << r) - 1
    words = []
    for m in range(1 << r):
        words.append(sum(((bin(m & col).count("1")) & 1) << (col - 1)
                         for col in range(1, n + 1)))
    return n, words, 1 << (r - 1)


CONSTRUCTIONS = [
    ("rep6_d6",) + repetition(6, 6),
    ("rep5_d4",) + repetition(5, 4),
    ("ham3_d3",) + hamming(3),        # [7,4,3] -> 16
    ("ham4_d3",) + hamming(4),        # [15,11,3] -> 2048
    ("simplex3",) + simplex(3),       # [7,3,4] -> 8
]

# A(n,d) conhecidos -- FONTE: tabela de A. E. Brouwer, "Table of general binary
# codes", aeb.win.tue.nl/codes/binary-1.html (consultada 2026-12-14).
# A primeira versao deste arquivo tinha A(8,4)=20 escrito de cabeca. E' 16.
# O teste acusou violacao e me fez conferir: o certificador estava certo,
# o numero de referencia estava errado. Ver docs/04 para a licao.
KNOWN_A = {
    (5, 3): 4, (6, 3): 8, (7, 3): 16, (8, 3): 20, (9, 3): 40,
    (10, 3): 72, (11, 3): 144, (12, 3): 256, (13, 3): 256,
    (5, 4): 2, (6, 4): 4, (7, 4): 8, (8, 4): 16, (9, 4): 20,
    (10, 4): 40, (11, 4): 72, (12, 4): 144, (13, 4): 256,
    (14, 4): 512, (15, 4): 1024, (16, 4): 2048,
    (6, 6): 2, (7, 6): 2, (8, 6): 2, (9, 6): 4, (10, 6): 6, (11, 6): 12,
    (12, 6): 24, (13, 6): 32, (14, 6): 64, (15, 6): 128, (16, 6): 256,
    (8, 8): 2, (9, 8): 2, (10, 8): 2, (11, 8): 2, (12, 8): 4, (13, 8): 4,
    (14, 8): 8, (15, 8): 16, (16, 8): 32,
}

# Intervalos ABERTOS na tabela de Brouwer: (n,d) -> (LB, UB). Aqui o LP de
# Delsarte NAO fecha o caso; sao os alvos onde trabalho de construcao ainda
# pode mover o limite inferior. Registrado para nao reivindicar novidade
# sobre algo ja resolvido.
OPEN_GAPS = {
    (17, 4): (3072, 3276), (18, 4): (6144, 6551), (19, 4): (12288, 13102),
    (20, 4): (24576, 26168), (21, 4): (40960, 43688),
    (17, 6): (260, 340), (18, 6): (512, 673), (19, 6): (1024, 1237),
    (20, 6): (2048, 2279), (21, 6): (3072, 4096),
    (21, 10): (42, 47), (22, 10): (64, 84), (23, 10): (96, 150),
    (24, 10): (136, 268), (25, 10): (196, 466),
    (25, 12): (52, 55), (26, 12): (65, 96), (27, 12): (128, 169),
    (28, 12): (192, 288), (27, 10): (576, 1585),
}

def main():
    out = {"constructions": [], "certificates": [], "violations": [], "cases": []}

    # (1) construcoes
    lowers = {}
    for name, n, words, d in CONSTRUCTIONS:
        v = verify_code(n, words, d)
        out["constructions"].append(dict(name=name, n=n, d=d,
                                         valid=v.get("valid"),
                                         size=v.get("size"),
                                         min_distance=v.get("min_distance"),
                                         reason=v.get("reason")))
        if v.get("valid"):
            lowers[(n, d)] = max(lowers.get((n, d), 0), v["size"])

    # (2) certificados exatos
    for (n, d) in sorted(KNOWN_A):
        c = certify(n, d)
        rec = dict(n=n, d=d, ok=c.get("ok"), method=c.get("method"),
                   bound=c.get("bound_int"), bound_float=c.get("bound_float"),
                   known_A=KNOWN_A[(n, d)])
        if c.get("ok"):
            rec["bound_exact"] = f"{c['bound'].numerator}/{c['bound'].denominator}"
        out["certificates"].append(rec)

        lb = lowers.get((n, d), KNOWN_A[(n, d)])
        ub = c.get("bound_int")
        if ub is None:
            out["violations"].append(dict(n=n, d=d, why="sem certificado",
                                          known_A=KNOWN_A[(n, d)]))
        elif ub < lb:
            out["violations"].append(dict(n=n, d=d, why="UB < LB construido",
                                          ub=ub, lb=lb))
        out["cases"].append(dict(n=n, d=d, lb=lb, known_A=KNOWN_A[(n, d)],
                                 ub=ub, gap=None if ub is None else ub - lb))

    out["summary"] = dict(
        n_constructions=len(CONSTRUCTIONS),
        n_certificates=len(out["certificates"]),
        n_certified=sum(1 for r in out["certificates"] if r["ok"]),
        n_violations=len(out["violations"]),
        n_tight=sum(1 for c in out["cases"] if c["ub"] is not None and c["ub"] == c["known_A"]),
    )
    return out


if __name__ == "__main__":
    res = main()
    dest = sys.argv[1] if len(sys.argv) > 1 else "delsarte_test.json"
    with open(dest, "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps(res["summary"], indent=1))
    print("\n-- violacoes --")
    for v in res["violations"]:
        print("  ", v)
    print("\n-- casos --")
    print(f"  {'n':>3} {'d':>3} {'LB':>6} {'A':>6} {'UBcert':>7} {'gap':>5}")
    for c in res["cases"]:
        print(f"  {c['n']:3d} {c['d']:3d} {c['lb']:6d} {c['known_A']:6d} "
              f"{str(c['ub']):>7} {str(c['gap']):>5}")
