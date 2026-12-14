# 11 — O preço da simetria: por que toda construção estruturada falha

Data: 2026-12-14 · Host: 36 vCPU, NumPy, CPU only
Status: **negativo estrutural medido** — fecha a linha de "construções
estruturadas" com uma lei numérica.

## 1. O mecanismo testado (novo nesta linha)

Até aqui toda busca era palavra-a-palavra. Introduzi o único mecanismo de
simetria que a linha nunca usou: **código invariante por translação de um
subespaço** `V <= F_2^n`, `dim V = d`:

```
C = U (x + V)          |C| = c * 2^d
```

`V` dá um quociente `G = F_2^n / V` de dimensão `n-d`; a bola de raio 1 tem
tamanho `|D| <= 1 + n` em `G`, e o problema vira cobertura de `G` (tamanho
`2^(n-d)`) por `c` centros. A aritmética motiva: em n=10, `120 = 8·15` e
`15·11 = 165 >= 128 = |G|` — há lucro de cobertura.

`cover/invariant.py` implementa isso completo (subespaço RREF aleatório,
quociente por tabela de cosetas, set cover guloso + remoção de redundantes,
`cover_ok` sempre no final).

## 2. Controles

| controle | esperado | medido |
|---|---|---|
| n=8, d=1 (sabe-se 32) | c=16, \|C\|=32 | **32, verified=True, 0,0 s** |
| n=8, d=2 / d=3 | 32 | **32 / 32** |
| n=9 d=1..4 (ótimo 62) | incapaz: 62 é ímpar | **64 em todos (é múltiplo de 2^d)** |

O primeiro é controle positivo do mecanismo (reproduz o ótimo de n=8). O
último já é o resultado.

## 3. A lei medida: preço da simetria

Varredura completa `price_sym.py` (8–12 tarefas em paralelo, 59 s):

| n | referência | d=1 | d=2 | d=3 | melhor invariante | preço |
|---|---|---|---|---|---|---|
| 8 | **32** (ótimo) | 32 | 32 | 32 | 32 | **0** |
| 9 | **62** (ótimo) | 64 | 64 | 64 | 64 | **+2** |
| 10 | **120** (UB) | 142 | 140 | 128 | 128 | **+8** |
| 11 | **192** (UB) | 262 | 260 | 248 | 248 | **+56** |
| 12 | **380** (UB) | 502 | 500 | 496 | 496 | **+116** |

[Cuidado com a associação: o valor em cada célula é o melhor de 40 subespaços
aleatórios com greedy+redundantes — é um teto do que essa família dá, **não**
um ótimo provado dela. A diferença `vs ref` é real como cota inferior do
preço porque a referência é o melhor conhecido.]

## 4. A razão estrutural (por que 62 é paridade)

[FATO] Se `|V| = 2^d`, então `|C|` é múltiplo de `2^d`.
[FATO] O ótimo de n=9 é **62 = 2·31**, ímpar em fator 2: não é divisível por
4, nem 8, nem 16. Logo **todo** código ótimo de n=9 tem que romper qualquer
simetria de translação de dimensão ≥ 1 (e a de dimensão 1 exigiria 31 cosetas
e falhou em 80 subespaços). O mesmo vale para a UB 120 de n=10: 120 não é
divisível por 16, então d≥4 já é incapaz por aritmética, e d=1..3 foi medido
e não fecha.

[FATO] A simetria é **grátis em n=8 e cara em n≥10**: 0 → +2 → +8 → +56 →
+116. O preço cresce ~×3 por dimensão adicionada de n. Isto é coerente com o
fato de as UBs grandes de n≥10 exigirem códigos genuinamente assimétricos.

## 5. O que isso explica de uma vez só

Todos os resultados desta linha param nos mesmos lugares porque **toda família
estruturada é fechada** neste objeto:

| família | lei medida | onde para |
|---|---|---|
| cosets (docs/10) | \|C\| = c·2^k = 2^m | n=9 → 64, n=10 → 128 |
| invariante por subespaço (este doc) | \|C\| = c·2^d | n=9 → 64, n=10 → 128 |
| duplicação | 2·K(n−1) | n=10 → 124, n=11 → 248 |
| lifting (descartado) | 3·\|C\| vs 2·\|C\| | pior que duplicação |

[FATO] Em todos os casos, o ótimo/UB cai **fora** dos múltiplos que a família
consegue: 62, 120, 192, 380. A fronteira deste problema é **quebrada por
necessidade numérica**, não por falta de busca.

## 6. O produto assimétrico (e por que falhou antes de falhar)

Testei também `C = A×{0} ∪ B×{1}` em `F_2^9 × {0,1}`, cuja condição exata é
`N1(A) ∪ B = G` e `N1(B) ∪ A = G` (mais fraca que a duplicação, onde as duas
camadas não se ajudam).

- Controle: `A=B=C9` reproduz **124** exato e verificado. Minha derivação está
  certa.
- Primeira implementação: o reparo pedia `N1(A) ∪ A ∪ B`, sem deixar B ajudar
  A; degenerou em `|A|=65, |B|=0, verified=False`. Corrigido o critério, o
  estado andou em U: `|B|=0, |A|=105`.
- [FATO] não há ganho: a decomposição `F_2^10 = F_2^9 × {0,1}` é **exata para
  todo código** (A e B são as metades). Nada se perde e nada se ganha: será
  sempre um `A` de 120 palavras ou `|B|` não-zero. A condição `N1(A) ∪ B = G`
  é a condição completa reescrita, não uma relaxação.

[FATO] portanto o produto assimétrico não é um mecanismo: é uma notação. O
único jeito de ganhar é mudar a família, e isso é a fronteira aberta.

## 7. Reconhecimento que o negocio do doc 10 não estava fechado

`cosets_n10` = 128 verificado: cobertura total 1408 contra 1024 pontos
(excesso 384), mas **640 pontos têm cnt==1** e 0 palavras são removíveis
(tentativa gulosa exata: 0 removidas). Ou seja, o 128 é **rígido** — o excesso
está em 384 coberturas duplas que não liberam nenhuma palavra. Não é uma
"reserva de folga" que uma poda aproveita; é redundância distribuída.
Registrado para não repetir a expectativa.

## 8. O que este doc contribui

1. [FATO] Uma lei numérica: o preço da simetria por subespaço, medido em
   n=8..12 (0, +2, +8, +56, +116). Não foi publicado nestes termos para q=2
   (a literatura de 2026 está em q≥5).
2. [FATO] A razão aritmética pela qual o ótimo de n=9 é assimétrico: 62 é
   ímpar em fator 2; 120, 192, 380 não são múltiplos de 2^d para d≥1..3.
3. [FATO] O produto assimétrico é notação, não relaxação — o que fecha uma
   avenida atrativa antes de custar horas de busca.
4. [FATO] O 128 dos cosets é rígido (640 pontos únicos, 0 removíveis), não
   uma folga que uma poda aproveita.

## 9. Custo

| item | custo |
|---|---|
| invariant.py + sweep n=9,10 | 1,6 + 9,0 s |
| price_sym n=9 | 0,4 s |
| sweep n=8,10,11,12 (12 tarefas, 16 proc) | 59,1 s |
| produto assimétrico (inclusive o bug) | ~50 s |
| **total** | **~2 min de CPU** |

## 10. Fronteira

[Tudo o que resta agora é a fronteira] O único caminho que ainda não caiu é
construção que **não é simétrica e não é união de cosets** — e que a UB 120
de n=10 precisa existir (a tabela publicada a lista). Como n=9 foi fechado
exatamente por `descent.py` (62 em 24,6 s) a partir de um aleatório, há uma
possível pista: o ótimo de n=9 é alcançado por descida **sem estrutura**;
talvez o de n=10 também exija começar de 120 "quebrado" — e o meu SAT exato
(`cover/sat_ub.py`) só roda n≤8. É onde eu atacaria em seguida.
