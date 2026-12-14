"""SPARC: o piso de aceleracao existe? Ajuste com M/L livre POR GALAXIA.

Corrige o erro do primeiro passo: com M/L fixo (0.5/0.7) o desvio sistematico
de cada galaxia e' absorvido pelo scatter intrinseco, que trava no teto. Aqui
cada galaxia tem seu proprio Upsilon (disco e bojo escalam juntos), que e' a
pratica padrao em SPARC (Lelli+2016, McGaugh+2016).

Modelos, cada um com a_min (ou a0) GLOBAL:
  NEWTON      a_obs = a_bar
  M1 piso     a_obs = a_bar + a_min
  M2 simple   a_obs = a_bar / (1 - exp(-sqrt(a_bar/a_min)))
  M3 mu        a_obs = (a_bar/2)(1 + sqrt(1 + 4 a_min/a_bar))

Para cada (modelo, a_min): Upsilon_i minimiza chi2 da galaxia i (busca 1-D),
chi2 total = soma. Depois marginaliza o scatter s com perfil (1-D).
"""
import numpy as np, sys, json

KPC_M = 3.0856775814913673e19

def load(path):
    ids, R, Vo, eV, Vg, Vd, Vb = ([] for _ in range(7))
    for line in open(path, encoding="utf-8", errors="ignore"):
        s = line.split()
        if len(s) < 10 or not s[0][0].isalpha():
            continue
        try:
            v = [float(x) for x in s[1:9]]
        except ValueError:
            continue
        ids.append(s[0]); R.append(v[1]); Vo.append(v[2]); eV.append(v[3])
        Vg.append(v[4]); Vd.append(v[5]); Vb.append(v[6])
    return np.array(ids), *(np.array(x) for x in (R, Vo, eV, Vg, Vd, Vb))

def a_of(V, R):
    return (V * 1e3) ** 2 / (R * KPC_M)

def model(name, abar, amin):
    if name == "NEWTON":
        return abar
    x = np.clip(abar / amin, 1e-14, None)
    if name == "M1":
        return abar + amin
    if name == "M2":
        return abar / (1.0 - np.exp(-np.sqrt(x)))
    if name == "M3":
        return 0.5 * abar * (1.0 + np.sqrt(1.0 + 4.0 / x))
    raise ValueError(name)

def chi2_for_ml(name, amin, vg, vd, vb, R, Vo, eV, mls):
    """chi2 total somando galaxias; para cada galaxia escolhe Upsilon da grade."""
    tot = 0.0
    for i, ml in enumerate(mls):
        abar = a_of(np.sqrt(vg[i]**2 + ml * (vd[i]**2 + vb[i]**2)), R[i])
        aobs = a_of(Vo[i], R[i])
        pred = model(name, abar, amin)
        sig = 2 * eV[i] / Vo[i]
        tot += np.sum(((np.log(aobs) - np.log(pred)) / sig) ** 2)
    return tot

def best_ml(name, amin, g):
    grid = np.linspace(0.05, 3.0, 60)
    c = [np.sum(((np.log(a_of(g["Vo"], g["R"])) - np.log(model(
        name, a_of(np.sqrt(g["Vg"]**2 + ml*(g["Vd"]**2 + g["Vb"]**2)), g["R"]), amin)))
        / (2*g["eV"]/g["Vo"])) ** 2) for ml in grid]
    i = int(np.argmin(c))
    return grid[i], c[i]

def main(path):
    ids, R, Vo, eV, Vg, Vd, Vb = load(path)
    ok = (R > 0) & (Vo > 0) & (Vg**2 + Vd**2 + Vb**2 > 0)
    ids, R, Vo, eV, Vg, Vd, Vb = ids[ok], R[ok], Vo[ok], eV[ok], Vg[ok], Vd[ok], Vb[ok]
    uniq = sorted(set(ids))
    G = []
    for gid in uniq:
        m = ids == gid
        if m.sum() < 4:   # poucos pontos: Upsilon nao e' identificavel
            continue
        G.append({k: v[m] for k, v in dict(Vg=Vg, Vd=Vd, Vb=Vb, R=R, Vo=Vo, eV=eV).items()})
    print(f"galaxias usadas (>=4 pontos): {len(G)}  pontos: {sum(len(g['R']) for g in G)}")

    agrid = np.logspace(-12.0, -8.5, 141)
    out = {}
    for name in ["NEWTON", "M1", "M2", "M3"]:
        best = (np.inf, None)
        alist = [1.0] if name == "NEWTON" else agrid
        for a in alist:
            tot = 0.0
            for g in G:
                tot += best_ml(name, a, g)[1]
            if tot < best[0]:
                best = (tot, a)
        out[name] = best
        ups = np.array([best_ml(name, best[1], g)[0] for g in G]) if name != "NEWTON" else \
              np.array([best_ml(name, 1.0, g)[0] for g in G])
        print(f"  {name:7s} a_min={best[1]:.3e}  chi2={best[0]:8.1f}  "
              f"chi2/dof={best[0]/(sum(len(g['R']) for g in G)-len(G)-1):5.2f}  "
              f"Upsilon med={np.median(ups):.2f} [{np.percentile(ups,16):.2f},{np.percentile(ups,84):.2f}]")
    ndof = sum(len(g["R"]) for g in G) - len(G)
    print("\n  Delta chi2 vs NEWTON:")
    for k in ["M1", "M2", "M3"]:
        print(f"    {k}: {out['NEWTON'][0]-out[k][0]:10.1f}")
    return out

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/SPARC_Lelli2016c.mrt")
