"""Previsao 6, medicao correta: sobreposicao das bolas de (c,0) e (c,1).

BUG DO PROBE ANTERIOR: usei mask = (1<<n)-1 com n=10 (10 bits), mas o bit
novo da duplicacao e' (1 << n_old) = bit 9. Mascarar com 10 bits faz cada
palavra cair numa base distinta e o resultado sai "0 pares completos" --
artefato do probe, nao do codigo. Correcao: mask de n-1 bits.
"""
import json

from covering import cover_ok

d = json.load(open("chain.json"))
rec = next(r for r in d["chain"] if r["n"] == 10 and r.get("code"))
code = rec["code"]
n = 10
mask = (1 << (n - 1)) - 1          # 9 bits baixos

pairs = {}
for c in code:
    pairs.setdefault(c & mask, set()).add(c >> (n - 1))
full = sum(1 for v in pairs.values() if v == {0, 1})
print(f"palavras={len(code)} bases={len(pairs)} pares_completos={full}")
print(f"cover_ok={cover_ok(code, n, 1)}")


def ball(w, nb):
    out = {w}
    for i in range(nb):
        out.add(w ^ (1 << i))
    return out


inter = set()
for base, halves in pairs.items():
    if halves != {0, 1}:
        continue
    b0 = ball(base, n)
    b1 = ball(base | (1 << (n - 1)), n)
    inter = b0 & b1
    break
print(f"bola de (c,0): {len(ball(0, n))} pontos; (c,1): {len(ball(0, n))}")
print(f"interseccao = {sorted(inter) if inter else 'vazia'} "
      f"-> {len(inter)} de {n+1}")
print(f"uniao cobre {len(ball(0, n)) * 2 - len(inter)} pontos "
      f"(independentes cobririam {2*(n+1)})")
print(f"desperdicio por par = {len(inter)} pontos")
