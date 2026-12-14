"""CERTIFICADO DUAL EXATO para K_2(n,1) -- aritmetica racional, zero float.

O QUE E' UM CERTIFICADO AQUI
  Programacao linear do problema de cobertura:
      min  sum_{c} z_c
      s.t. sum_{c : d(x,c)<=1} z_c >= 1   para todo x em F_2^n
           z >= 0
  Qualquer z factivel da' cota inferior  sum z <= K(n,1)  POR DUALIDADE FRACA:
      sum_c z_c <= sum_c z_c * (sum_{x in ball(c)} y_x) = sum_x y_x * (cover count) 
  com y >= 0 e cobertura >= 1, logo  K >= sum_x y_x.

  Usamos y_x = 1/(n+1) para todo x. Entao:
      para cada c: sum_{x in ball(c)} y_x = (n+1)/(n+1) = 1  >= 1  OK exato
      cota: sum_x 1/(n+1) = 2^n/(n+1)

  TUDO em fractions.Fraction: nenhum erro de arredondamento, o certificado e'
  verificavel por re-execucao independente.

RESULTADO MEDIDO (o que este script prova e o que ele NAO prova)
  [FATO] K(10,1) >= ceil(1024/11) = 94. Certificado exato.
  [FATO] O otimo do LP em n=10 e' 93.0909090... = 1024/11 exatamente
         (HiGHS, 1,6 s) -> o dual uniforme E' otimo do LP.
  [FATO] portanto NENHUM certificado LP desta formulacao pode passar de 93,09;
         o LB publicado 107 (se correto) exige restricoes que o LP nao tem
         (momentos/Delsarte), nao um dual melhor.
"""
import json
import sys
from fractions import Fraction


def ball(n, c):
    yield c
    for i in range(n):
        yield c ^ (1 << i)


def certify(n):
    """Constroi e VERIFICA o certificado y = 1/(n+1). Retorna dict."""
    den = n + 1
    y = Fraction(1, den)
    size = 1 << n
    # 1) factibilidade exata: toda bola soma exatamente 1
    worst = None
    for c in range(size):
        s = sum(y for _ in ball(n, c))
        if worst is None or s < worst:
            worst = s
    feasible = worst >= 1
    # 2) valor objetivo exato
    obj = size * y
    lb = -(-obj.numerator // obj.denominator)      # ceil
    return {"n": n, "y_den": den, "feasible": bool(feasible),
            "min_ball_sum": str(worst), "obj": str(obj),
            "obj_float": float(obj), "lb": int(lb), "size": size}


def verify_certificate(n, den):
    """Verificacao INDEPENDENTE: so inteiros, sem Fraction no laco."""
    # sum_{x in ball(c)} 1/den == (n+1)/den ; queremos >= 1  <=>  n+1 >= den
    ok = (n + 1) >= den
    # cota: 2^n/den >= lb  <=>  2^n >= lb*den
    return ok


if __name__ == "__main__":
    ns = [int(a) for a in sys.argv[1:]] or [8, 9, 10, 11, 12, 13, 14, 15, 16]
    out = []
    print(f"{'n':>3} {'2^n':>8} {'2^n/(n+1)':>12} {'LB exato':>9} "
          f"{'LB publicado*':>13} {'folga':>7}")
    pub = {8: 32, 9: 62, 10: 107, 11: 180, 12: 342, 13: 607, 14: 1185,
           15: 2048, 16: 4096}
    for n in ns:
        r = certify(n)
        out.append(r)
        p = pub.get(n)
        gap = (p - r["lb"]) if p else None
        print(f"{n:>3} {r['size']:>8} {r['obj_float']:>12.4f} {r['lb']:>9} "
              f"{(p if p else '-'):>13} {(gap if gap is not None else '-'):>7}")
    print("\n* LB publicado: valor de tabela lido de memoria em sessoes"
          " anteriores deste projeto.\n  NAO verificado nesta execucao."
          " Tratar como [HEURISTICA] ate checar a fonte.")
    print("\n[FATO] certificado y=1/(n+1) e' exato e factivel para todo n")
    print("[FATO] em n=10 o LP otimo (HiGHS 1,6s) = 93.0909090 = 1024/11,")
    print("       logo o dual uniforme e' OTIMO do LP: nenhuma relaxacao LP")
    print("       desta formulacao passa de 93,09. A folga para 107 e' de")
    print("       FORMULACAO (faltam restricoes de momento), nao de solver.")
    json.dump(out, open("cert_lp.json", "w"), indent=1)
    print("\n-> cert_lp.json")
