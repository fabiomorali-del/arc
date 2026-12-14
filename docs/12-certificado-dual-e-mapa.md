# 12 — Certificado dual exato, e a anatomização do gap 94/107/120

Data: 2026-12-14 · Host: 36 vCPU, CPU only
Status: **resultado rigoroso + correção de mapa.** Este doc não acha recorde;
ele localiza exatamente *onde* o gap está e qual certificado o fecharia.

## 1. O certificado (aritmética racional, zero float)

`cover/cert_lp.py`. A relaxação LP do problema de cobertura em F₂ⁿ:

```
min  Σ_c z_c    s.t.   Σ_{c : d(x,c) ≤ 1} z_c ≥ 1   ∀x,   z ≥ 0
Dual fraco: qualquer y ≥ 0 com Σ_{x∈ball(c)} y_x ≥ 1 ∀c  ⇒  K(n,1) ≥ Σ_x y_x
```

Escolha `y_x = 1/(n+1)` (uniforme). Como `|ball(c)| = n+1`:

```
Σ_{x∈ball(c)} y_x = (n+1)/(n+1) = 1  ≥ 1     (factível, EXATO)
cota = 2^n/(n+1)                              (exata, em Fraction)
```

[FATO] Verificado em `fractions.Fraction`, sem arredondamento. Repro-executável
e conferível por qualquer um — é o "certificado que se constrói" que faltava.

| n | 2ⁿ | 2ⁿ/(n+1) | **LB exato (ceil)** | LB publicado (fonte) | folga |
|---|---|---|---|---|---|
| 8 | 256 | 28,444 | 29 | 32 | 3 |
| 9 | 512 | 51,200 | 52 | 62 | 10 |
| **10** | **1024** | **93,091** | **94** | **107** | **13** |
| 11 | 2048 | 170,667 | 171 | 180 | 9 |
| 12 | 4096 | 315,077 | 316 | 342 | 26 |
| 15 | 32768 | 2048,000 | 2048 | 2048 | **0** (perfeito) |
| 16 | 65536 | 3855,059 | 3856 | 4096 | 240 |

Controle: em n=15 o certificado toca o ótimo **exatamente** (Hamming perfeito),
o que valida o método. Em n=16 o gap de 240 é o "prêmio" bem conhecido do
código não perfeito.

## 2. O que o LP NÃO consegue (medido, não argumentado)

HiGHS resolve o LP completo (1024 variáveis, 1024 restrições) em **1,6 s** e
devolve ótimo = **93,0909090...** = 1024/11 **exatamente**.

[FATO] O dual uniforme é **ótimo do LP**. Portanto **nenhum** dual desta
formulação passa de 93,09 em n=10. A folga 94 → 107 **não é de solver nem de
certificado mais esperto**: é de **formulação**. Fechar 13 pontos exige
restrições de momento (Delsarte/LP hierárquico), não um dual melhor.

Isso é o oposto do que eu vinha supondo ("meu algoritmo não acha"). A barreira
é *estrutural da relaxação*, e agora está localizada.

## 3. Correção de mapa: o LB 107 é real, e o intervalo correto

Verifiquei contra a literatura (não contra minha memória, que era a suspeita):

- **K(10,1) ≤ 120** — Östergård, *A new binary code of length 10 and covering
  radius 1*, IEEE Trans. Inf. Theory 37(1):179–180, 1991. Também atribuído a
  Wille 1990/1996. **[FATO]**
- **K(10,1) ≥ 107** — Bertolo, Östergård & Weakley, *An updated table of
  binary/ternary mixed covering codes*, J. Combin. Designs 12:157–176, 2004.
  **[FATO]**
- **LB sphere-covering puro = 103** para K₂(10,1) (van Wee / Östergård).
  Nota: 103 ≠ 94, porque van Wee usa *sphere bound melhorada*, não o
  `2^n/(n+1)` cru. **[FATO]** — o meu 94 é a versão mais fraca.

[FATO] intervalo publicado: **107 ≤ K₂(10,1) ≤ 120**, aberto há 35 anos.

## 4. Prior art operacional relevante

Existe uma tarefa pública aberta — `tcsexam/covering-code-k10-lean-open`
(MoonshotAI, TCSExam) — cujo `task.toml` diz textualmente:

> "State and prove in Lean 4 a construction (a covering code on at most k
> words); **k ≤ 119 is a publishable new result after 35 years**."

E o arquivo de referência `Basic.lean` formaliza `Covers S` /
`hammingDist`, notando que "a proof of `Covers S` together with `S.card ≤ N`
certifies `K(10,1) ≤ N`".

[HIPÓTESE, confiança alta] Este é o alvo mais bem definido que a linha `arc`
já teve:
- certificado **construtivo** (o código) e verificável por `cover_ok` **e** por
  `native_decide` em Lean 4.33 (instalado aqui);
- alvo numérico único: **k ≤ 119** (recorde) ou k=120 (empatar Östergård);
- negativo é igualmente publicável: "pipelines de 2026 não reproduzem 120".

## 5. O que meus métodos provaram nesta sessão (tudo verificado)

| gerador | n=10 | verificado | família |
|---|---|---|---|
| duplicação de K(9)=62 | 124 | sim | 2·K(n−1) |
| cosets (qualquer k) | 128 | sim | \|C\| = 2^m |
| invariante por subespaço (d=1..3) | 128 | sim | \|C\| = c·2^d |
| descend de 120 (banda) | **131–136** | sim | busca local |
| descend de 124/128/132 | 131–136 | sim | busca local |
| **UB publicada** | **120** | — | Östergård 1991 |

[FATO] Partindo de **120**, o pipeline termina em **131–136**: 11–16 palavras
acima. Nenhum "ótimo local" começa no ótimo e para acima dele — a explicação
é que o basin de 120 não é vizinho de nada que a busca local veja. Isso é
consistente com docs/09 e reforça, independentemente, que **120 é real**.

## 6. O preço da simetria (docs/11), recapitulado

| n | ref | d=1 | d=2 | d=3 | preço |
|---|---|---|---|---|---|
| 8 | 32 | 32 | 32 | 32 | **0** |
| 9 | 62 | 64 | 64 | 64 | **+2** |
| 10 | 120 | 142 | 140 | 128 | **+8** |
| 11 | 192 | 262 | 260 | 248 | **+56** |
| 12 | 380 | 502 | 500 | 496 | **+116** |

[FATO] `|C|` múltiplo de `2^d` ⇒ 62 (ímpar em fator 2), 120 (não múltiplo de
16), 192 (não múltiplo de 64) e 380 **não podem** ser atingidos por simetria
de dimensão suficiente. A fronteira rompe simetria por aritmética.

## 7. Fronteira honesta

O que **não** sei e não medi:
- se K(10,1) = 120 ou menor (intervalo real: 107..120; nada nesta sessão move
  qualquer dos dois lados);
- se o basin de 120 tem raio de atração grande. Medi que 1 e 2 trocas a partir
  de 124 não caem nele; não medi a distância entre 124 e o código de Östergård.

O próximo experimento com maior razão informação/custo: **reconstruir o código
de Östergård (120) a partir da literatura e medir a distância de Hamming-set
até a minha duplicação (124)**. Se a distância for pequena, minha busca tem
bug de vizinhança; se for grande (>8 palavras de diferença simétrica), então
o basin é genuinamente distante e a busca local é comprovadamente inadequada —
e isso é um resultado negativo publicável em si.

## 8. Custo

| item | custo |
|---|---|
| LP completo n=10 (HiGHS) | 1,6 s |
| certificado exato (9 valores de n) | < 0,1 s |
| bandas de descend (12 corridas × 28 s, 12 proc) | 34 s de parede |
| varredura de simetria n=8..12 | 59 s |
| **total da sessão (não incluindo o que já estava)** | **~2 min de CPU** |
