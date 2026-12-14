"""Teste minimo: o RAR do SPARC tem piso de aceleracao? Ajusta a_min livre.

Dados: Lelli, McGaugh & Schombert 2016 (SPARC), tabela de mass models.
  https://astroweb.case.edu/SPARC/MassModels_Lelli2016c.mrt
  sha256 9108994b12cc401b94a1768beca61c53ec354779385c9c9cc571049f3043244c

Modelos comparados, todos com UM parametro livre a_min (ou a0):
  M1 piso aditivo      a_obs = a_bar + a_min
  M2 MOND simples      a_obs = a_bar / (1 - exp(-sqrt(a_bar/a_min)))
  M3 MOND mu=x/(1+x)   a_obs = (a_bar/2)(1 + sqrt(1 + 4 a_min/a_bar))
  M4 sem novo parametro (Newton puro) a_obs = a_bar  -> so M/L livre

Metrica: chi2 com erro de Vobs + scatter intrinseco em dex (s) marginalizado
por perfil, integrado sobre s. Reporta a_min, chi2/nu, e o ganho sobre Newton.
"""
import numpy as np, sys

KPC_M = 3.0856775814913673e19

def load(path):
    ids, D, R, Vo, eV, Vg, Vd, Vb = [], [], [], [], [], [], [], []
    for line in open(path, encoding="utf-8", errors="ignore"):
        s = line.split()
        if len(s) < 10 or not s[0][0].isalpha():
            continue
        try:
            v = [float(x) for x in s[1:9]]
        except ValueError:
            continue
        ids.append(s[0]); D.append(v[0]); R.append(v[1]); Vo.append(v[2]); eV.append(v[3])
        Vg.append(v[4]); Vd.append(v[5]); Vb.append(v[6])
    return (np.array(ids), *(np.array(x) for x in (D, R, Vo, eV, Vg, Vd, Vb)))

def accel(V_kms, R_kpc):
    return (V_kms * 1e3) ** 2 / (R_kpc * KPC_M)

def models(abar, amin):
    x = abar / amin
    m1 = abar + amin
    m2 = abar / (1.0 - np.exp(-np.sqrt(np.clip(x, 1e-12, None))))
    m3 = 0.5 * abar * (1.0 + np.sqrt(1.0 + 4.0 / x))
    return {"M1+piso": m1, "M2-simple": m2, "M3-mu=x/(1+x)": m3}

def chi2_log(abar, aobs, sig_log, model_obs):
    """chi2 em espaco log (a aceluracao), com erro relativo de Vobs propagado.
    Vobs ~ sqrt(g R) -> dlog g = 2 dV/V."""
    r = np.log(aobs / model_obs)
    return np.sum((r / sig_log) ** 2)

def fit(abar, aobs, sig_log, grid, fn):
    best = (np.inf, None)
    for a in grid:
        c = chi2_log(abar, aobs, sig_log, fn(abar, a))
        if c < best[0]:
            best = (c, a)
    return best

def main(path, ml_disk=0.5, ml_bul=0.7, smin=0.0, smax=0.60, ns=61):
    ids, D, R, Vo, eV, Vg, Vd, Vb = load(path)
    abar0 = accel(np.sqrt(Vg**2 + ml_disk*Vd**2 + ml_bul*Vb**2), R)
    aobs = accel(Vo, R)
    ok = (abar0 > 0) & (aobs > 0) & (Vo > 0) & (R > 0)
    sel = ok
    abar0, aobs, Vo, eV, R = abar0[sel], aobs[sel], Vo[sel], eV[sel], R[sel]
    print(f"pontos usados: {sel.sum()}  galaxias: {len(set(ids[sel]))}")
    print(f"g_bar: {abar0.min():.2e} .. {abar0.max():.2e} m/s^2")
    print(f"g_obs/g_bar mediano: {np.median(aobs/abar0):.3f}")

    sgrid = np.linspace(smin, smax, ns)
    grid = np.logspace(-12, -9, 121)

    # Newton puro: nenhum a_min
    tot = {}
    for name, fn in models(abar0, 1.0).items():
        pass
    res = {}
    for name in ["M1+piso", "M2-simple", "M3-mu=x/(1+x)"]:
        fn = lambda ab, a, n=name: models(ab, a)[n]
        best = (np.inf, None, None)
        for a in grid:
            m = fn(abar0, a)
            tots = [chi2_log(abar0, aobs, np.sqrt((2*eV/Vo)**2 + s**2), m) for s in sgrid]
            i = int(np.argmin(tots))
            if tots[i] < best[0]:
                best = (tots[i], a, sgrid[i])
        res[name] = best
        print(f"  {name:16s} a_min={best[1]:.3e} m/s^2  s_int={best[2]:.3f} dex  chi2={best[0]:.1f}  chi2/N={best[0]/len(abar0):.2f}")

    # Newton (zero parametro extra) com o mesmo scatter
    tots = [chi2_log(abar0, aobs, np.sqrt((2*eV/Vo)**2 + s**2), abar0) for s in sgrid]
    i = int(np.argmin(tots))
    best_newton = (tots[i], sgrid[i])
    print(f"  {'Newton puro':16s} (sem a_min)                s_int={best_newton[1]:.3f} dex  chi2={best_newton[0]:.1f}  chi2/N={best_newton[0]/len(abar0):.2f}")
    # delta AIC
    N = len(abar0)
    print("\n  Delta chi2 vs Newton (positivo = modelo melhor):")
    for k, (c, a, s) in res.items():
        print(f"    {k:16s} dchi2={best_newton[0]-c:8.1f}")

    # distribuicao de a_min por galaxia (M2-simple), so galaxias com >=5 pontos
    print("\n  a_min por galaxia (M2-simple, galaxias com >=5 pontos):")
    vals = []
    for gid in sorted(set(ids[sel])):
        m = ids[sel] == gid
        if m.sum() < 5:
            continue
        b = fit(abar0[m], aobs[m], np.sqrt((2*eV[m]/Vo[m])**2 + 0.1**2), grid,
                lambda ab, a: models(ab, a)["M2-simple"])
        vals.append((gid, b[1], m.sum()))
    arr = np.array([v[1] for v in vals])
    print(f"    n_gal={len(vals)}  mediana={np.median(arr):.2e}  q16={np.percentile(arr,16):.2e}  q84={np.percentile(arr,84):.2e}")
    print(f"    fracao de galaxias com a_min no limite inferior da grade: {(arr<=grid[0]*1.01).mean():.2f}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/SPARC_Lelli2016c.mrt")
