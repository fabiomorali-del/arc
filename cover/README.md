# cover/ — K(n,R): codigos de cobertura binarios

Verificador exato + geradores. Ver `docs/06-codigos-cobertura-K.md`.

- covering.py   verificador exato (bola de Hamming em bitmap) + tabela de Keri
- exact_sat.py  K(n,R) por SAT com at-most-k (Cadical195); controle n<=7
- search.py     guloso vetorizado + remocao monotona (baseline 1,29x UB)
- tabu.py       busca tabu com delta medido (empata otimo n=8)
- descent.py    warm start + descida (empata otimo n=9; 62)
- chain.py      duplicacao Cx{0,1}: n=10 -> 124 (1,033x UB)

Interpretes: numpy -> /home/fabio/eureka-lab/.venv ; pysat -> /home/fabio/records-lab/.venv
Rodar com PYTHONPATH=. (os modulos se importam por nome).
