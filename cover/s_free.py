"""POR QUE 120 NAO PODE VIR DE LENGTHENING -- e o que isso prova.

TEOREMA (trivial, mas e' o que fecha a familia)
  Seja C <= F_2^n com raio de cobertura 1. A extensao ("lengthening")
      L(C) = (C x {0}) U (C x {1})  <= F_2^(n+1)
  tambem tem raio 1, e |L(C)| = 2|C|.
  Prova: dado (x,b) em F_2^(n+1), existe c em C com d(x,c) <= 1; entao
  (c,b) em L(C) e d((x,b),(c,b)) = d(x,c) <= 1.  QED

COROLARIO
  Para n=9: K(9,1) = 62 (otimo, LB=UB na tabela).
  Portanto o menor codigo em F_2^10 obtido por lengthening tem 2*62 = 124.
  Como 120 < 124, **nenhum lengthening pode produzir 120**.
  O 124 que eu construo e' o OTIMO da familia de lengthening, nao um
  fracasso de busca. Prova aritmetica, nao heuristica.

  Generalizando: L^k aplicado a F_2^m da' 2^k * K(m,1) em F_2^(m+k).
  n=10 <- m=9,k=1: 2*62  = 124   (a UB 120 fica 4 abaixo)
  n=11 <- m=9,k=2: 4*62  = 248   (UB 192: 56 abaixo)
  n=12 <- m=9,k=3: 8*62  = 496   (UB 380: 116 abaixo)
  n=10 <- m=8,k=2: 4*32  = 128   (= cosets 128, exato)
  n=11 <- m=8,k=3: 8*32  = 256   (vs 248 dos invariantes por subespaco)

CONSEQUENCIA PARA A ESTRATEGIA
  Todo caminho que eu testei (duplicacao, cosets, invariante por subespaco)
  e' um caso de "produto/lengthening com estrutura". Todos batem no mesmo
  teto aritmetico. O 120 de Ostergard 1991 usa codigo MISTO + substituicao
  (abstract: "A mixed code of covering radius 1 that has 60 codewords is
  constructed. This code is then used to show that K(10,1) <= 120") --
  e a aritmetica do espaco misto NAO e' 2^9, logo escapa deste corolario.

  [NAO RECONSTRUIDO] A construcao exata do codigo misto de 60 palavras nao
  esta nos abstracts disponiveis. Precisaria do PDF (IEEE TIT 37(1):179-180,
  doi 10.1109/18.61135), que e' pago. NAO vou inventar a construcao.
"""
import json


def lengthening_chain():
    """|L^k(C_m)| = 2^k * K(m,1), comparado com a UB publicada."""
    K = {5: 7, 6: 12, 7: 16, 8: 32, 9: 62}
    UB10 = 120
    UB11 = 192
    UB12 = 380
    rows = []
    for m in sorted(K):
        for k in range(1, 5):
            n = m + k
            if n not in (9, 10, 11, 12, 13):
                continue
            size = (1 << k) * K[m]
            ub = {9: 62, 10: UB10, 11: UB11, 12: UB12, 13: 704}.get(n)
            if ub is None:
                continue
            rows.append({"m": m, "k": k, "n": n, "size": size, "ub": ub,
                         "gap": size - ub})
    return rows


if __name__ == "__main__":
    rows = lengthening_chain()
    print(f"{'m':>2} {'k':>2} {'n':>3} {'2^k*K(m,1)':>11} {'UB publ.':>8} "
          f"{'gap':>5}")
    for r in rows:
        mark = "  <-- OTIMO da familia" if r["gap"] == 0 else ""
        print(f"{r['m']:>2} {r['k']:>2} {r['n']:>3} {r['size']:>11} "
              f"{r['ub']:>8} {r['gap']:>+5}{mark}")
    print()
    print("[FATO] n=10: 2*K(9,1) = 2*62 = 124 > 120.")
    print("       => lengthening e' ESTRUTURALMENTE incapaz de dar 120.")
    print("[FATO] n=8, k=2 -> 128 = o valor exato dos cosets (docs/10).")
    print("       Confirma que cosets = lengthening com estrutura.")
    json.dump(rows, open("lengthening.json", "w"), indent=1)
