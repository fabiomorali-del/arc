# 01 — Teste do piso de aceleração (Gillot 2507.11524) contra SPARC

Data: 2026-12-14 · Host: Linux, 36 cores, RTX 3050 6 GB · Python 3.12.3 (venv eureka-lab)
Dados: SPARC mass models, Lelli, McGaugh & Schombert 2016 (AJ 152, 157).
`sha256 9108994b12cc401b94a1768beca61c53ec354779385c9c9cc571049f3043244c`
Script: `scripts/sparc_rar_test.py`. Saída bruta: `docs/sparc_qmi_result.json`.

## O que foi testado

O modelo "Quantum Modified Inertia" de Gillot propõe, para a relação de
aceleração radial (RAR), a forma fechada da eq. 27:

    g_obs = g_bar + a_min · [1 − tanh(g_bar / a_min)],     a_min = 1.8×10⁻¹¹ m s⁻²

O autor afirma que a curva não é ajuste aos dados: é o *plot direto* com
`a_min` fixo, derivado independentemente de dados de anãs (Karukes & Salucci 2017).

Isso faz uma previsão **estrutural**, independente de M/L, distância,
inclinação ou qualquer modelagem da componente bariônica:

> **g_obs ≥ a_min para todo ponto.**

Porque o termo aditivo `a_min[1−tanh(·)]` é sempre ≥ 0. Qualquer ponto
observado abaixo disso refuta o piso rígido — sem ajustar nada.

## T1 — Teste modelo-independente: refutado

`g_obs = V_obs²/R` é medido diretamente. Contra `a_min = 1.8×10⁻¹¹`:

| limiar | pontos abaixo | abaixo por >3σ | maior desvio |
|---|---|---|---|
| 1,8×10⁻¹¹ (Gillot) | 382 / 3391 (11,3%) | **124 (3,7%)** | **38,4 σ** |
| 9,0×10⁻¹² (plateau Lelli+17) | 89 (2,6%) | 3 (0,1%) | 20,6 σ |

O pior caso: `g_obs = 4,04×10⁻¹²` com `σ_log = 0,039`. Isso é **38σ** abaixo
de 1,8×10⁻¹¹.

**Conclusão:** o piso rígido em `a_min = 1,8×10⁻¹¹` está refutado por 124
pontos, com o pior caso a 38σ. Não é margem estatística. É refutação.
O plateau em 9×10⁻¹² sobrevive a esse teste com apenas 3 pontos em 3391 (0,1%).

Confiança: **alta** — o teste não usa nenhum modelo da componente bariônica.

## T2 — O plateau existe? Sim, em ~1,8×10⁻¹¹

RAR binned, 13 bins em `g_bar`, mediana de `g_obs` por bin:

| g_bar (med) | n | mediana g_obs | q16 | q84 |
|---|---|---|---|---|
| 1,56×10⁻¹² | 53 | 1,44×10⁻¹¹ | 7,97×10⁻¹² | 2,20×10⁻¹¹ |
| 2,88×10⁻¹² | 286 | 1,76×10⁻¹¹ | 1,07×10⁻¹¹ | 2,65×10⁻¹¹ |
| 5,39×10⁻¹² | 609 | 2,49×10⁻¹¹ | 1,59×10⁻¹¹ | 3,61×10⁻¹¹ |
| 9,92×10⁻¹² | 591 | 3,83×10⁻¹¹ | 2,53×10⁻¹¹ | 5,52×10⁻¹¹ |
| 2,03×10⁻¹¹ | 400 | 5,95×10⁻¹¹ | 4,42×10⁻¹¹ | 8,32×10⁻¹¹ |
| 8,42×10⁻¹¹ | 354 | 1,46×10⁻¹⁰ | 1,07×10⁻¹⁰ | 2,04×10⁻¹⁰ |

Os dois bins mais baixos têm mediana **abaixo** de 1,8×10⁻¹¹ (1,44 e 1,76).
Mediana dos 3 bins mais baixos: **1,76×10⁻¹¹** — coincide com Gillot.

**[HEURÍSTICA]** O plateau é real e está na casa de 1,5–1,8×10⁻¹¹, mas é
uma *mediana com dispersão de ~0,4 dex*, não um corte: `q16 = 7,97×10⁻¹²`
no bin mais baixo. Um piso duro e um plateau com dispersão são coisas
diferentes, e é essa diferença que a T1 captura.

## T3 — Ajuste: QMI perde para MOND por 12 mil em χ²

175 galáxias, 3391 pontos, `Υ` (M/L) livre por galáxia, scatter intrínseco
em log g marginalizado por perfil (0 a 0,12 dex). Um parâmetro global extra
por modelo.

| modelo | a_min ajustado | χ² | χ²/dof |
|---|---|---|---|
| Newton puro | — | 42 886 | 13,34 |
| FLOOR (g_bar + a_min) | 1,78×10⁻¹¹ | 8 798 | 2,74 |
| **QMI (Gillot eq.27)** | **2,46×10⁻¹¹** | **16 928** | **5,27** |
| MOND simples | 8,34×10⁻¹¹ | 4 840 | **1,51** |
| MOND padrão | 1,06×10⁻¹⁰ | 5 144 | 1,60 |

Com o mesmo número de parâmetros livres (1 global + 1 Υ por galáxia):

    χ²_QMI − χ²_MOND = +12 088

QMI perde para a MOND simples por 12 mil unidades de χ², com 3215 dof.
**[FATO]** (medido neste host, sobre estes dados, com este estimador).

E o `a_min` que os dados pedem é 2,46×10⁻¹¹, **não** 1,8×10⁻¹¹: 37% acima do
valor que o autor apresenta como derivado e não ajustado.

Teste de robustez — três valores de scatter fixo dão a mesma ordem:

| scatter | QMI | MOND simples | FLOOR |
|---|---|---|---|
| 0,00 dex | 254 930 (dof 79) | 33 546 (dof 10,4) | 105 565 (dof 32,8) |
| 0,05 dex | 50 262 | 11 082 | 23 933 |
| 0,10 dex | 21 605 | 5 865 | 11 009 |

QMI perde em todas as configurações, por fatores de 2 a 8 em χ².

## O que isso ensina (e o que NÃO ensina)

**Quebrou:** a afirmação de que a forma QMI, com `a_min` não ajustado,
descreve a RAR melhor que MOND. Sobre SPARC com Υ por galáxia, ela é
pior que o piso puro `g_bar + a_min`, que é ainda pior que MOND.

**Não quebrou:** a derivação de `a_min` a partir do limite quântico de
velocidade (a matemática das eqs. 27–32 é uma derivação heurística; eu não
auditei a consistência interna dela). Um `a_min` derivado de primeiros
princípios pode estar certo e a *forma funcional* errada — e essa é a
hipótese que sobra.

**A hipótese que sobra e é testável:** se a forma do RAR é derivada de
`a_min`, então a curvatura de `g_obs(g_bar)` perto de `a_min` deve ser
`d g_obs/d g_bar = 1 − sech²(g_bar/a_min)`, que vai a **0** em `g_bar=0`.
O piso puro tem inclinação 1. MOND simples tem inclinação 0 no limite.
Medir essa inclinação nos 2 bins mais baixos, com o erro de Υ controlado
por galáxia, separa QMI de piso puro de MOND **sem** depender da
normalização absoluta — e é a próxima medida que eu faria.

## Erros cometidos neste experimento (registro)

1. Primeiro ajuste usou M/L fixo (0,5/0,7) e scatter com teto em 0,30 dex.
   O scatter travou no teto e o χ²/nu saiu 0,42, abaixo de 1 — sinal de que
   o modelo estava absorvendo o desvio no parâmetro errado. Corrigido com Υ
   livre por galáxia e scatter até 0,12.
2. O script `sparc_pergal_ml.py` (loops aninhados, sem vetorização) rodou
   2min09s produzindo zero output; morto e reescrito com broadcasting (11 s).
   Regra: se o resultado não sai em segundos, o desenho do cálculo está errado.
3. A leitura do paper via `web_extract` truncou o corpo; o texto completo
   veio de `https://arxiv.org/html/2507.11524v3` (411 KB, local em
   `docs/gillot_2507.11524.html`). A eq. 27 estava no corpo, não no abstract.
