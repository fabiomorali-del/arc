# 02 — Triagem: 289 papers, o que dá para testar hoje

Data: 2026-12-14. Fonte: `docs/arXiv_raw_scan.json` + `docs/arXiv_raw_scan2.json`
(37 queries, 289 papers únicos, coletados via API do arXiv).

## Critério de triagem

Uma teoria entra na fila de teste se cumpre **os quatro**:

1. faz uma previsão **estrutural** (não só "é compatível com") — algo que
   pode estar errado de forma observável;
2. existe **dado público** que eu posso baixar e versionar com hash;
3. o teste roda em **CPU** neste host (numpy/scipy), sem depender de GPU,
   cluster ou simulação de dias;
4. o autor **não fez** esse teste, ou fez com uma escolha que favorece a tese
   (M/L fixo, scatter livre, amostra escolhida).

Os quatro critérios separam "teoria heterodoxa" de "artigo de opinião".
Das 289, **11 passam**. As outras 278 são registro, não fila.

## Fila — ordenada por (força da previsão) × (barreira de dado)

| # | cluster | papers | previsão estrutural | dado | custo | estado |
|---|---|---|---|---|---|---|
| 1 | **Piso de aceleração / RAR (SPARC)** | 4 | g_obs ≥ a_min em todo ponto; curvatura do RAR fixada pela forma | SPARC, 269 KB, já baixado e hasheado | minutos | **FEITO** → docs/01 |
| 2 | **Modified inertia vs gravity, partes interna/externa das curvas** | 3 | MI e MG divergem no *perfil radial* da aceleração, não no valor | SPARC (mesmo arquivo) | horas | fila 1 |
| 3 | **Dipolo de quasares vs dipolo do CMB** | 4 | se o princípio cosmológico vale, as direções coincidem; se não, o dipolo é local | CatWISE/Quaia (público, VizieR) | 1 dia | fila 2 |
| 4 | **DESI: energia escura evolutiva** | 4 | w(z) ≠ −1 com significância que depende do prior | DESI DR2 BAO + Pantheon+ (público) | 1 dia | fila 3 |
| 5 | **Entropic gravity vs qBounce** | 2 | σ ≳ 250 a 90% CL, e a forma do master equation fixa o espectro de decoerência | dados publicados do qBounce (tabela do paper) | horas | fila 4 |
| 6 | **Ordem causal indefinida: vantagem termodinâmica** | 3 | a vantagem existe ou é artefato da definição de trabalho | simulação local (qutip, CPU) | horas | fila 5 |
| 7 | **Colapso objetivo: conservação sem constante nova** | 2 | a taxa de colapso é fixada por potenciais de interação, sem parâmetro livre | simulação local | horas | fila 6 |
| 8 | **Drift de α (estrutura fina)** | 2 | α(z) varia ou não; o erro domina a medida | quasar spectra (público, grande) | dias | fila 7 |
| 9 | **LIV / birrefringência do vácuo** | 3 | limite superior em escala de Planck; testável só com polarimetria de GRB | Fermi/INTEGRAL (público, formato hostil) | dias | fila 8 |
| 10 | **Cristais de tempo / Floquet** | 3 | subharmônico estável ou não sob ruído | simulação local | horas | fila 9 |
| 11 | **Walking droplets: gás de Lorentz ativo** | 3 | colapso de ilhas de estabilidade em conjuntos atratores | simulação local (integração de EDO) | horas | fila 10 |

## Fora da fila, com o motivo

| cluster | papers | por que não |
|---|---|---|
| Superdeterminismo | 8 | não faz previsão que se distinga de QM com os dados existentes; é escolha interpretativa. Testar exigiria acesso à distribuição conjunta dos parâmetros ocultos, que nenhum experimento mede |
| Retrocausalidade | 8 | as contas são sobre algoritmos quânticos, não sobre o mundo; "explicação" sem observable novo |
| Regra de Born (derivações) | 6 | auditoria matemática é possível, mas é revisão de prova, não medida. Sem número para comparar |
| Causal sets / QCA | 12 | a escala de rede está 15+ ordens abaixo do acessível; os bounds já publicados são o teto do que dá para dizer |
| Gravidade estocástica | 6 | precisa de dados de flutuação do tensor de Weyl em escalas cosmológicas; não existe |
| Acoplamento cosmológico de BHs | 8 | **já há tensão na literatura**: 2302.07878 alega 99,98% de confiança, 2302.12386 (NGC 3201) contradiz. Não é heterodoxia esquecida, é disputa ativa — e reproduzir exige catálogo de aglomerados, não SPARC |
| Muon g-2 | 8 | já é o teste mais apertado da física de partículas; nada a acrescentar sem accelerator |
| Many interacting worlds / Orch-OR / Mach effect | 5 | sem previsão numérica comparável ou sem dado; o Woodward/Mach não retornou query válida |

## O que o experimento 01 já mudou na fila

O teste do piso de aceleração (docs/01) mostrou que o padrão de teste
"pegar a forma fechada do autor e ajustar" é rápido e destrutivo: 11 s
para derrubar uma afirmação publicada em 2025 com 3 versões. Isso reordena
a fila: **forma fechada explícita sobe**, elegância teórica desce.

Reordenei a fila por isso. O cluster 2 (MI vs MG nas partes interna/externa)
usa o mesmo arquivo já baixado e testa uma previsão que os dois modelos
fazem de forma *diferente no perfil*, o que é mais informativo que um único
número global.
