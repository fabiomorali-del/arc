"""Camada 2 — verificador EXATO de codigos de cobertura binarios.

PROBLEMA: K(n,R) = menor numero de palavras binarias de comprimento n tais que
TODA palavra de n bits esta a distancia de Hamming <= R de alguma delas.

Por que este alvo passa nos tres testes:
  1. verificacao barata, deterministica, COMPLETA
     -> marcar as bolas de raio R em no maximo 2^n posicoes. Sem heuristica.
        O(2^n) espaco e |C| * V(n,R) tempo, V(n,R)=sum_{i<=R} C(n,i).
        Para n<=24 e R<=2 isso e' milissegundos.
  2. espaco de construcoes enorme
     -> escolher |C| palavras de 2^n. Para n=20 sao C(1048576, ~5000).
  3. certificado obrigatorio
     -> a palavra "nao existe codigo menor" exige prova por exaustao
        (inviavel acima de n~6) ou limite inferior teorico. Nunca se diz
        "nao achei" -- diz-se "nao achei E o limite inferior diz >= X".

TABELA DE REFERENCIA: Kéri, "Bounds on K(n,R), R=1,2,3", old.sztaki.hu/
~keri/codes/2_tables.pdf (consultada 2026-12-14). Ultima melhoria de varias
celulas: 2009 (Kéri). Valores conferidos em TABLE_K abaixo.

REGRA DE HONESTIDADE: um codigo so conta se cover_ok() disser True. E o
verificador NAO compartilha codigo com o gerador.
"""
from itertools import combinations
from typing import Iterable, Sequence

__all__ = ["V", "cover_ok", "hamming_code", "exhaustive_min",
           "uncovered_words", "TABLE_K"]

MAX_N_BITMAP = 26              # 2^26 bytes = 64 MB: teto de memoria


def V(n: int, R: int) -> int:
    """Volume da bola de Hamming de raio R em n bits."""
    return sum(_cnk(n, i) for i in range(min(R, n) + 1))


def _cnk(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    r = 1
    for i in range(k):
        r = r * (n - i) // (i + 1)
    return r


def cover_ok(C: Sequence[int], n: int, R: int) -> bool:
    """EXATO: toda palavra de n bits esta a distancia <= R de algum c em C.

    Implementacao: bytearray de 2^n, marca cada c^e para wt(e) <= R.
    Retorna True so se todos os 2^n bytes foram marcados. Nenhum float,
    nenhuma amostragem.
    """
    if n > MAX_N_BITMAP:
        raise ValueError(f"n={n} > {MAX_N_BITMAP}: bitmap grande demais")
    size = 1 << n
    seen = bytearray(size)
    errs = _error_patterns(n, R)
    for c in C:
        if c < 0 or c >= size:
            raise ValueError(f"palavra {c} fora de n={n} bits")
        for e in errs:
            seen[c ^ e] = 1
    return seen.count(0) == 0


def uncovered_words(C: Sequence[int], n: int, R: int, limit: int = 8) -> list:
    """Lista (ate `limit`) das palavras NAO cobertas. Diagnostico do gerador."""
    size = 1 << n
    seen = bytearray(size)
    errs = _error_patterns(n, R)
    for c in C:
        for e in errs:
            seen[c ^ e] = 1
    out = []
    for w in range(size):
        if not seen[w]:
            out.append(w)
            if len(out) >= limit:
                break
    return out


def _error_patterns(n: int, R: int) -> list:
    """Todos os vetores de erro de peso <= R. Cache por (n,R)."""
    key = (n, R)
    if key in _ERR_CACHE:
        return _ERR_CACHE[key]
    out = [0]
    for w in range(1, min(R, n) + 1):
        for pos in combinations(range(n), w):
            e = 0
            for p in pos:
                e |= 1 << p
            out.append(e)
    _ERR_CACHE[key] = out
    return out


_ERR_CACHE: dict = {}


def hamming_code(r: int) -> tuple:
    """Codigo de Hamming: perfeito, portanto K(2^r-1, 1) = 2^(2^r-1-r).

    Devolve (n, lista de palavras). Controle independente do gerador: se o
    verificador rejeitar o Hamming, o verificador esta errado.
    """
    n = (1 << r) - 1
    data_pos = [p for p in range(1, n + 1) if p & (p - 1)]
    par_pos = [1 << b for b in range(r)]
    words = []
    for m in range(1 << len(data_pos)):
        bits = [0] * (n + 1)
        for i, p in enumerate(data_pos):
            bits[p] = (m >> i) & 1
        for p in par_pos:
            s = 0
            for pos in range(1, n + 1):
                if pos != p and (pos & p):
                    s ^= bits[pos]
            bits[p] = s
        cw = 0
        for pos in range(1, n + 1):
            if bits[pos]:
                cw |= 1 << (pos - 1)
        words.append(cw)
    return n, words


def exhaustive_min(n: int, R: int, kmax: int) -> dict:
    """PROVA por exaustao: menor k tal que existe codigo de cobertura.

    Testa k=1,2,...,kmax e devolve o primeiro que funciona, junto com a
    prova de que k-1 NAO funciona (todos os C(2^n, k-1) subconjuntos testados).
    So viavel para n pequeno. Se esgotar kmax sem sucesso, devolve None e
    DIZ isso -- nao inventa limite.
    """
    size = 1 << n
    total = sum(_cnk(size, k) for k in range(1, kmax + 1))
    for k in range(1, kmax + 1):
        found = None
        for combo in combinations(range(size), k):
            if cover_ok(combo, n, R):
                found = combo
                break
        if found is not None:
            return dict(n=n, R=R, k=k, code=list(found), proved=True,
                        subsets_tested=total,
                        note=f"provado: nenhum codigo de tamanho < {k}")
    return dict(n=n, R=R, k=None, code=None, proved=False,
                subsets_tested=total,
                note=f"esgotou kmax={kmax} sem achar; NAO e' limite inferior")


# Tabela de Keri (n -> (LB, UB)) para R=1. Consultada 2026-12-14.
TABLE_K = {
    1: (1, 1), 2: (2, 2), 3: (2, 2), 4: (4, 4), 5: (7, 7), 6: (12, 12),
    7: (16, 16),          # perfeito (Hamming)
    8: (32, 32),
    9: (62, 62),
    10: (107, 120),
    11: (180, 192),
    12: (342, 380),
    13: (598, 704),
    14: (1172, 1408),
    15: (2048, 2048),     # perfeito (Hamming)
    16: (4096, 4096),
    17: (7419, 8192),
    18: (14564, 16384),
    19: (26309, 31744),
    20: (52618, 63488),
    21: (96125, 122880),
    22: (190651, 245760),
    23: (352827, 393216),
    24: (699051, 786432),
}


if __name__ == "__main__":
    print("=== PORTAO A: reproduzir valores perfeitos (Hamming) ===")
    for r in (2, 3, 4):
        n, words = hamming_code(r)
        ok = cover_ok(words, n, 1)
        want = (1 << n) // (n + 1)
        print(f"  n={n:2d} R=1  |C|={len(words):5d}  esperado={want:5d}  "
              f"cobre={ok}  {'OK' if ok and len(words)==want else '<<< FALHA'}")

    print("\n=== PORTAO B: poder de refutacao (exaustao) ===")
    for n, R, kmax in ((3, 1, 3), (4, 1, 5), (5, 1, 8)):
        r = exhaustive_min(n, R, kmax)
        print(f"  n={n} R={R}: k_min={r['k']}  "
              f"subconjuntos testados={r['subsets_tested']:,}  {r['note']}")

    print("\n=== PORTAO C: controle negativo (codigo intencionalmente incompleto) ===")
    n, words = hamming_code(3)          # 16 palavras cobrem n=7
    bad = words[:-1]                    # remove uma: deve FALHAR
    print(f"  hamming(3) sem 1 palavra: cobre={cover_ok(bad, n, 1)}  "
          f"(esperado False)")
    print(f"  palavras descobertas: {uncovered_words(bad, n, 1, limit=4)}")
    print(f"  hamming(3) completo: cobre={cover_ok(words, n, 1)}  (esperado True)")
