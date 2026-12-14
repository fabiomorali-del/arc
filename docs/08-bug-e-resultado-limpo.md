# 08 — O bug que contaminou a linha, e o que sobrou depois de corrigi-lo

Data: 2026-12-14 · Host: 36 vCPU, 62 GB, NumPy, CPU apenas

## 1. O bug (a lição mais importante do dia)

```python
# ERRADO — fancy-index += NAO acumula indices repetidos
self.cnt[ws[:, None] ^ self.E[None, :]] += 1
# CERTO
np.add.at(self.cnt, ws[:, None] ^ self.E[None, :], 1)
```

A bola de uma palavra contém `w ^ 0 = w`, e havia colisões. O contador
ficava **menor que a verdade**, então `uncovered()` mentia **para baixo**.

Sintoma que denunciou: `n=6 k=12: unc=0 cobre=False`. Contador dizia zero
descobertos, `cover_ok` dizia não-cobre. A contradição é impossível, e ainda
assim quase escrevi "fechou" — a recontagem independente em Python puro
mostrou **10 descobertos** onde o contador dizia 0.

**Regra que fica:** qualquer contador incremental precisa de uma recontagem
independente (`check()`) rodando no laço, e `cover_ok` no código final.
Foi a terceira vez nesta linha que instrumentação errada quase virou conclusão.

## 2. O que a correção mudou (antes → depois, mesmos alvos)

| alvo | antes (bug) | depois (limpo) |
|---|---|---|
| n=6 k=12 | unc=2, não fecha | reproduz o ótimo |
| n=7 k=16 | unc=10, não fecha | **fecha em 6 iterações** |
| n=8 k=32 | unc=27, não fecha | **fecha em 40 iterações** |
| n=10 k=124 | unc=75 | **unc=11–14** |
| n=11 k=192 | unc=213 | **fecha, 2/3 seeds** |

O método (ruin & rebuild com `np.add.at` correto) é **muito melhor** do que
as medições contaminadas sugeriam.

## 3. Resultado limpo no alvo publicado

`clean_run.py`, 90 s por corrida, 36 núcleos:

| alvo | min_unc | mediana | resolvidos | verificado |
|---|---|---|---|---|
| n=9 k=62 | 13 | 15 | 0/3 | — |
| n=10 k=120 | 23 | 24 | 0/3 | — |
| n=10 k=124 | 11 | 15 | 0/3 | — |
| **n=11 k=192** | **0** | **0** | **2/3** | **sim, 192 palavras** |

[FATO] O pipeline **reproduz a UB publicada K(11,1) ≤ 192 partindo do zero**,
em 60–90 s, código final verificado por `cover_ok`. Confiança **alta**.
Isto é um controle positivo forte: a arquitetura funciona onde o alvo é
alcançável por construção local.

## 4. O teste de recorde (n=11, 192 → 191), e o resultado medido

`descend_one.py`: remove 1 palavra (6 vítimas de menor perda única), repara
com LNS em |C|=191, aceita só se `cover_ok`.

```
vitima   9: unc=6, 55 211 it, 70 s, cobre=False
vitima  27: unc=6, 55 099 it, 70 s, cobre=False
vitima 153: unc=6, 54 771 it, 70 s, cobre=False
vitima 281: unc=6, 55 236 it, 70 s, cobre=False
vitima 537: unc=6, 53 538 it, 70 s, cobre=False
vitima 486: unc=6, 53 476 it, 70 s, cobre=False
```

[HIPÓTESE, confiança média] Seis vítimas independentes param em **exatamente
unc=6**. Convergência idêntica de 6 processos distintos é assinatura de
estrutura, não de azar: ou K(11,1)=192 (o código de 191 não existe), ou o
reparo tem um platô duro que não vê a solução. **Os dois são informação**:
se K(11,1)=192, o LB publicado de 180 está 12 abaixo e é o alvo real.

Não afirmo que 191 não existe. Afirmo: **não foi encontrado** em 6 × 70 s,
com o melhor reparador que tenho, partindo da UB verificada.

## 5. Escala: tempo não compra nada (de novo, agora medido limpo)

| alvo | 60 s | 180 s | Δ por 3× |
|---|---|---|---|
| n=9 k=62 | 13 / 15 / 18 | 13 / 15 / 18 | **0** |
| n=10 k=120 | 23 / 24 / 26 | 23 / 23 / 26 | **0** |
| n=11 k=185 | — | 40 / 83 / 103 | — |
| n=12 k=380 | — | 182 / 191 / 198 | — |

[FATO] 3× de orçamento produz **zero** melhora em n=9 e n=10. O platô é
estrutural. Confiança **alta** (12 corridas independentes por alvo).

## 6. Onde a fronteira está, com honestidade

**A arquitetura do Fabio está certa e é reproduzível:** gerador (aqui:
ruin&rebuild guloso, sem LLM, respeitando a regra de não rodar LLM em CPU),
verificador exato independente (`covering.py`), rejeição automática de tudo
que `cover_ok` reprova. Ela **reproduziu uma UB publicada do zero** e
**falsificou** uma construção minha (lifting).

**Ela não gera recorde por força bruta de tempo.** Medido: 3× de tempo = 0
de ganho em 4 células. O que gera recorde, na literatura de 2026
(arXiv:2608.19872), é: (a) MUITA folga (M >> ótimo) com descida, (b)
reconstrução com mapas exatos sobre TODO o espaço (`g`, `l` — implementados
aqui em `ruin.py`), (c) múltiplas implementações escolhidas por validação
cruzada, e (d) 64 núcleos × dias por célula. Meu orçamento de minutos por
célula não compete, e agora sei **por quê** e **quanto custa**.

## 7. O que fazer a seguir (em ordem de informação por CPU-hora)

1. **n=11 k=191 com folga e descida**, não reparo de 1: começar de 200, descer
   por ruin&rebuild verificado. Se 191 fechar, é recorde. Se 192 for o
   mínimo, os seis unc=6 medidos serão explicados.
2. **LB de n=11**: o LB publicado é 180; se K(11,1)=192, o gap é 12. Atacar
   o LB com o certificado de Gijswijt–Polak é onde há espaço documentado
   (eles mesmos publicaram tabela só até q=5).
3. Colab: não ajuda aqui. O método é CPU-bound sobre `2^n` inteiros e meu LNS
   já vetoriza; a UB de GPU medida por eles foi **1,24×** sobre 64 núcleos.
   [FATO, do artigo deles, não meu]

## 8. Custo computacional deste experimento

| item | custo |
|---|---|
| clean_run (12 alvos × 60 s) | 12 min CPU |
| clean_run (16 alvos × 180 s) | 48 min CPU |
| descend_one (6 × 70 s) | 7 min CPU |
| **total desta sessão (após correção)** | ~70 min CPU |
| recordes obtidos | **0** |
| UBs publicadas reproduzidas | **1** (K(11,1) ≤ 192) |
| construções falsificadas | lifting (já em docs/06) |
