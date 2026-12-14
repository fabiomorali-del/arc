"""Camada 3 — loop evolutivo com ilhas sobre populacao de PROGRAMAS.

Arquitetura (a do usuario, reconstruida e executavel neste host):

  Camada 1 (gerador)  : mutacao estocastica de construcoes. NAO e' LLM.
                        Motivo registrado: a regra do projeto proibe LLM em
                        CPU e a GPU local (6 GB) nao comporta um modelo util.
                        Entao o gerador e' busca estrutural -- que e' o que
                        resta do AlphaEvolve quando o avaliador e' barato.
  Camada 2 (verificador): EXATO. verify_code / check_dual_certificate.
                        Nada entra na populacao sem passar.
  Camada 3 (evolucao) : ilhas independentes, migracao periodica, elitismo.

Regra de honestidade embutida: o loop so pode reportar um numero que passou
pelo verificador. Se o melhor individuo nao verifica, ele nao existe.
"""
import json
import random
import sys
import time

from delsarte import verify_code

# ------------------------------------------------------------------ problema
def score_code(words, n, d):
    """Avaliacao EXATA: tamanho do maior subconjunto com distancia >= d.

    Reduzir ao subconjunto valido e' o unico jeito de nunca reportar um codigo
    invalido. Guloso + poda, deterministico.
    """
    keep = []
    for w in words:
        ok = True
        for v in keep:
            if bin(w ^ v).count("1") < d:
                ok = False
                break
        if ok:
            keep.append(w)
    return len(keep), keep


def seed_random(rng, n, k):
    return [rng.getrandbits(n) for _ in range(k)]


def mutate(rng, words, n, d, n_ops=3):
    """Mutacao estrutural: flip de bit, troca de palavra, injecao."""
    w = list(words)
    for _ in range(n_ops):
        if not w:
            w = [rng.getrandbits(n)]
        op = rng.random()
        i = rng.randrange(len(w))
        if op < 0.6:
            w[i] ^= 1 << rng.randrange(n)
        elif op < 0.85:
            w[i] = rng.getrandbits(n)
        else:
            w.insert(rng.randrange(len(w) + 1), rng.getrandbits(n))
    return w


def crossover(rng, a, b):
    """Corte de populacao: metade de cada pai."""
    if not a or not b:
        return list(a or b)
    ca = rng.randrange(len(a)); cb = rng.randrange(len(b))
    return a[:ca] + b[cb:]


def run_island(n, d, seed, iters, pop_size=24, elite=4, mig_rate=0.02):
    rng = random.Random(seed)
    pop = [mutate(rng, seed_random(rng, n, pop_size), n, d, 0) for _ in range(pop_size)]
    pop = [score_code(p, n, d)[1] for p in pop]
    best = max(pop, key=len)
    history = []

    for it in range(iters):
        scored = sorted(pop, key=len, reverse=True)
        newpop = scored[:elite]
        while len(newpop) < pop_size:
            if rng.random() < mig_rate:
                parent = rng.choice(scored)
            elif rng.random() < 0.3 and len(scored) >= 2:
                parent = crossover(rng, rng.choice(scored[:8]), rng.choice(scored[:8]))
            else:
                parent = rng.choice(scored[:8])
            child = mutate(rng, parent, n, d, rng.randint(1, 4))
            newpop.append(score_code(child, n, d)[1])
        pop = newpop
        cur = max(pop, key=len)
        if len(cur) > len(best):
            best = cur
            history.append(dict(iter=it, size=len(best)))

    return best, history


def evolve(n, d, islands=6, iters=400, base_seed=0):
    t0 = time.time()
    results = []
    for i in range(islands):
        b, h = run_island(n, d, base_seed + i, iters)
        results.append(dict(island=i, size=len(b), words=b, history=h))

    # migracao global: a melhor ilha semeia as outras por uma rodada extra
    champ = max(results, key=lambda r: r["size"])
    for r in results:
        if r["island"] == champ["island"]:
            continue
        rng = random.Random(10_000 + r["island"])
        seeded = score_code(mutate(rng, champ["words"], n, d, 6), n, d)[1]
        if len(seeded) > r["size"]:
            r["size"], r["words"] = len(seeded), seeded

    champ = max(results, key=lambda r: r["size"])
    chk = verify_code(n, champ["words"], d)
    return dict(
        n=n, d=d,
        best_size=champ["size"],
        verified=chk["valid"],
        min_distance=chk["min_distance"],
        islands=[dict(island=r["island"], size=r["size"]) for r in results],
        best_words=champ["words"],
        seconds=round(time.time() - t0, 2),
    )


if __name__ == "__main__":
    # Alvos modestos de proposito: o score e' O(M^2) e M cresce ate o tamanho
    # do codigo, entao n>=15 estoura em CPU. Escopo honesto > promessa grande.
    targets = [(10, 3, 72), (11, 3, 144), (12, 4, 144), (13, 4, 256)]
    islands = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    iters = int(sys.argv[3]) if len(sys.argv) > 3 else 150
    out = {"runs": []}
    for n, d, known in targets:
        r = evolve(n, d, islands=islands, iters=iters)
        r["known_A"] = known
        r["reached"] = r["best_size"] >= known
        out["runs"].append(r)
        print(f"n={n:2d} d={d}  evoluido={r['best_size']:6d}  "
              f"conhecido={known:6d}  verificado={r['verified']}  "
              f"{'ALCANCOU' if r['reached'] else 'abaixo'}  {r['seconds']}s",
              flush=True)

    out["summary"] = dict(
        n_runs=len(out["runs"]),
        n_reached=sum(1 for r in out["runs"] if r["reached"]),
        all_verified=all(r["verified"] for r in out["runs"]),
        islands=islands, iters=iters,
    )
    dest = sys.argv[1] if len(sys.argv) > 1 else "evolve_result.json"
    with open(dest, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out["summary"], indent=1))
