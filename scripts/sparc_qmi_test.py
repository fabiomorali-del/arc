"""SPARC: piso de aceleracao (Gillot 2507.11524, eq. 27) vs MOND vs Newton.

Vetorizado: para cada galaxia, chi2 sobre a grade (Upsilon x a_min) de uma vez.

TESTE MODELO-INDEPENDENTE (o decisivo):
  g_obs = Vobs^2 / R e' quantidade OBSERVADA. O QMI de Gillot,
      g_obs = g_bar + a_min [1 - tanh(g_bar/a_min)],
  implica g_obs > a_min SEMPRE (pois o termo extra e' >= 0). Logo qualquer
  ponto com g_obs < a_min refuta o modelo com a_min fixo, sem ajustar nada.
"""
import numpy as np, sys, json, os

KPC_M = 3.0856775814913673e19
AMIN_LIT = 1.8e-11

def load(path):
    ids, R, Vo, eV, Vg, Vd, Vb = ([] for _ in range(7))
    for line in open(path, encoding="utf-8", errors="ignore"):
        s = line.split()
        if len(s) < 10 or not s[0][0].isalpha(): continue
        try: v = [float(x) for x in s[1:9]]
        except ValueError: continue
        ids.append(s[0]); R.append(v[1]); Vo.append(v[2]); eV.append(v[3])
        Vg.append(v[4]); Vd.append(v[5]); Vb.append(v[6])
    return np.array(ids), *(np.array(x) for x in (R, Vo, eV, Vg, Vd, Vb))

def acc(V, R): return (V*1e3)**2/(R*KPC_M)

def preds(kind, gb, a):
    """gb: (n_ml, n_p); a: (n_a,) -> (n_ml, n_a, n_p)"""
    g = gb[:, None, :]
    aa = a[None, :, None]
    if kind == "NEWTON":  return np.broadcast_to(g, (gb.shape[0], a.size, gb.shape[1]))
    x = np.clip(g/aa, 1e-14, None)
    if kind == "QMI":     return g + aa*(1.0 - np.tanh(x))          # Gillot eq.27
    if kind == "MOND_S":  return g/(1.0 - np.exp(-np.sqrt(x)))      # Lelli+17
    if kind == "MOND_ST": return np.sqrt(g**2/2 + np.sqrt(g**4/4 + g**2*aa**2))
    if kind == "FLOOR":   return g + aa                             # piso puro
    raise ValueError(kind)

def galaxy_chi2(kind, g, agrid, mls):
    """-> (n_a,) chi2 minizado sobre Upsilon, e (n_a,) o Upsilon vencedor"""
    R,Vo,eV,Vg,Vd,Vb = g["R"],g["Vo"],g["eV"],g["Vg"],g["Vd"],g["Vb"]
    gb = acc(np.sqrt(Vg**2 + mls[:,None]*(Vd**2+Vb**2)), R)          # (n_ml, n_p)
    P  = preds(kind, gb, agrid)                                      # (n_ml, n_a, n_p)
    lr = np.log(acc(Vo,R))[None,None,:] - np.log(P)
    sig= (2*eV/Vo)[None,None,:]
    c  = np.sum((lr/sig)**2, axis=2)                                 # (n_ml, n_a)
    i  = np.argmin(c, axis=0)
    return c[i, np.arange(agrid.size)], mls[i], c

def main(path):
    ids, R, Vo, eV, Vg, Vd, Vb = load(path)
    ok = (R>0)&(Vo>0)&(Vg**2+Vd**2+Vb**2>0)
    print(f"pontos totais validos: {ok.sum()}  galaxias: {len(set(ids[ok]))}")

    gobs = acc(Vo[ok], R[ok])
    print("\n=== 1. TESTE MODELO-INDEPENDENTE: g_obs observado ===")
    print(f"  g_obs: min={gobs.min():.3e}  q1={np.percentile(gobs,1):.3e}  "
          f"q5={np.percentile(gobs,5):.3e}  mediana={np.median(gobs):.3e}")
    for thr in (9e-12, 1.8e-11, 2.0e-11):
        n = int((gobs < thr).sum())
        print(f"  pontos com g_obs < {thr:.1e}: {n:4d} / {gobs.size} ({100*n/gobs.size:.1f}%)"
              f"   -> {'REFUTA QMI com a_min fixo' if n else 'compativel'}")

    G=[]
    for gid in sorted(set(ids[ok])):
        m = ids[ok]==gid
        if m.sum()<4: continue
        G.append(dict(R=R[ok][m], Vo=Vo[ok][m], eV=eV[ok][m],
                      Vg=Vg[ok][m], Vd=Vd[ok][m], Vb=Vb[ok][m]))
    npts=sum(len(g['R']) for g in G); ngal=len(G)
    print(f"\n=== 2. AJUSTE (galaxias >=4 pontos: {ngal}, pontos: {npts}) ===")

    agrid = np.logspace(-12.2, -8.7, 120)
    mls   = np.linspace(0.05, 3.0, 40)
    res={}
    for kind in ["NEWTON","QMI","MOND_S","MOND_ST","FLOOR"]:
        tot=np.zeros(agrid.size); ups=np.zeros((ngal,agrid.size))
        for j,g in enumerate(G):
            c,u,_ = galaxy_chi2(kind,g,agrid,mls); tot+=c; ups[j]=u
        k=int(np.argmin(tot)); a=1.0 if kind=="NEWTON" else agrid[k]
        dof=npts-ngal-(0 if kind=="NEWTON" else 1)
        res[kind]=dict(a_min=float(a), chi2=float(tot[k]), dof=int(dof),
                       chi2_dof=float(tot[k]/dof), ups=float(np.median(ups[:,k])))
        print(f"  {kind:8s} a_min={a:.3e}  chi2={tot[k]:9.1f}  chi2/dof={tot[k]/dof:6.2f}  "
              f"Upsilon_med={np.median(ups[:,k]):.2f}")

    print("\n  Delta chi2 vs NEWTON (positivo = modelo melhor):")
    for k in ["QMI","MOND_S","MOND_ST","FLOOR"]:
        print(f"    {k:8s} {res['NEWTON']['chi2']-res[k]['chi2']:10.1f}")

    print(f"\n=== 3. O a_min que Gillot NAO ajustou (1.8e-11) ===")
    for kind in ["QMI","MOND_S","MOND_ST","FLOOR"]:
        idx=int(np.argmin(np.abs(agrid-AMIN_LIT)))
        tot=0.0
        for g in G:
            c,_,_ = galaxy_chi2(kind,g,agrid[idx:idx+1],mls); tot+=c[0]
        d=tot-res[kind]["chi2"]
        print(f"  {kind:8s} chi2(a_min=1.8e-11)={tot:9.1f}  Delta={d:8.1f}  "
              f"Delta/ponto={d/npts:6.2f}")

    os.makedirs("docs",exist_ok=True)
    json.dump(res, open("docs/sparc_qmi_result.json","w"), indent=1)
    print("\n  salvo: docs/sparc_qmi_result.json")

if __name__=="__main__":
    main(sys.argv[1] if len(sys.argv)>1 else "data/SPARC_Lelli2016c.mrt")
