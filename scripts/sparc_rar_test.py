"""SPARC RAR: existe piso de aceleracao? Analise honesta com 3 testes.

Dados: Lelli, McGaugh & Schombert 2016, AJ 152, 157 (SPARC mass models).
  sha256 9108994b12cc401b94a1768beca61c53ec354779385c9c9cc571049f3043244c

Modelo de Gillot (arXiv:2507.11524v3, eq. 27), "not a fit":
    g_obs = g_bar + a_min [1 - tanh(g_bar / a_min)],  a_min = 1.8e-11 m/s^2
  Consequencia ESTRUTURAL: g_obs >= a_min para TODO ponto. Nao depende de
  M/L, distancia, inclinacao, nada. E' a assinatura mais dura do modelo.

Testes:
  T1 (modelo-independente)  quantos pontos observados estao >3sigma abaixo de a_min?
  T2 (RAR binned)           o plateau existe? em que valor? ha bins abaixo de a_min?
  T3 (ajuste com scatter)   QMI vs MOND vs Newton, s_intrinseco marginalizado,
                            Upsilon por galaxia. Delta chi2 e Delta AIC.
"""
import numpy as np, sys, json, os

KPC_M  = 3.0856775814913673e19
AMIN   = 1.8e-11

def load(path):
    ids,R,Vo,eV,Vg,Vd,Vb = ([] for _ in range(7))
    for line in open(path, encoding="utf-8", errors="ignore"):
        s = line.split()
        if len(s) < 10 or not s[0][0].isalpha(): continue
        try: v=[float(x) for x in s[1:9]]
        except ValueError: continue
        ids.append(s[0]); R.append(v[1]); Vo.append(v[2]); eV.append(v[3])
        Vg.append(v[4]); Vd.append(v[5]); Vb.append(v[6])
    return np.array(ids), *(np.array(x) for x in (R,Vo,eV,Vg,Vd,Vb))

def acc(V,R): return (V*1e3)**2/(R*KPC_M)

# ---------------- T1 ----------------
def test1(gobs, eV, Vo):
    print("="*72)
    print("T1 — TESTE MODELO-INDEPENDENTE (QMI implica g_obs >= a_min)")
    print("="*72)
    print(f"  g_obs observado: min={gobs.min():.3e}  q1={np.percentile(gobs,1):.3e}  "
          f"mediana={np.median(gobs):.3e}")
    sg = 2*eV/Vo                      # dlog g = 2 dV/V (V, R medidos)
    for thr,name in [(1.8e-11,"a_min de Gillot"),(9e-12,"plateau de Lelli+17")]:
        below = gobs < thr
        nsig  = (np.log(thr) - np.log(gobs))/sg      # quantos sigma abaixo
        hard  = nsig > 3
        print(f"\n  limiar {thr:.1e} ({name}):")
        print(f"    pontos abaixo:            {below.sum():4d} / {gobs.size} ({100*below.mean():.1f}%)")
        print(f"    abaixo por >3 sigma:      {hard.sum():4d} ({100*hard.mean():.1f}%)")
        print(f"    maior desvio em sigma:    {nsig.max():.1f}")
        if hard.sum():
            print(f"    -> {hard.sum()} pontos excluem esse piso a >3 sigma. "
                  f"Modelo com piso rígido em {thr:.1e} nao descreve estes pontos.")
            print(f"       pior caso: g_obs={gobs[hard][np.argmax(nsig[hard])]:.2e}, "
                  f"sigma_log={sg[hard][np.argmax(nsig[hard])]:.3f}")
    return sg

# ---------------- T2 ----------------
def test2(gobs, gbar):
    print("\n"+"="*72)
    print("T2 — RAR BINNED: o plateau existe?")
    print("="*72)
    edges = np.logspace(np.log10(gbar.min()), np.log10(gbar.max()), 15)
    print(f"  {'g_bar (med)':>12} {'n':>5} {'mediana g_obs':>14} {'q16':>10} {'q84':>10} {'>a_min?':>8}")
    rows=[]
    for lo,hi in zip(edges[:-1],edges[1:]):
        m=(gbar>=lo)&(gbar<hi)
        if m.sum()<8: continue
        g=gobs[m]; med=np.median(g)
        rows.append((np.median(gbar[m]), m.sum(), med, np.percentile(g,16), np.percentile(g,84)))
        flag = "sim" if med>=AMIN else "NAO"
        print(f"  {np.median(gbar[m]):12.2e} {m.sum():5d} {med:14.2e} "
              f"{np.percentile(g,16):10.2e} {np.percentile(g,84):10.2e} {flag:>8}")
    meds=np.array([r[2] for r in rows]); gbs=np.array([r[0] for r in rows])
    lo_half=gbs<np.median(gbs)
    print(f"\n  bins com mediana ABAIXO de a_min=1.8e-11: {(meds<AMIN).sum()} / {len(meds)}")
    print(f"  bins com mediana abaixo do plateau 9e-12:  {(meds<9e-12).sum()} / {len(meds)}")
    print(f"  plateau medido (mediana dos 3 bins mais baixos): {np.median(np.sort(meds)[:3]):.2e}")
    return rows

# ---------------- T3 ----------------
def pred(kind, gb, a):
    x=np.clip(gb/a,1e-14,None)
    if kind=="QMI":     return gb + a*(1.0-np.tanh(x))
    if kind=="MOND_S":  return gb/(1.0-np.exp(-np.sqrt(x)))
    if kind=="MOND_ST": return np.sqrt(gb**2/2+np.sqrt(gb**4/4+gb**2*a**2))
    if kind=="FLOOR":   return gb + a
    if kind=="NEWTON":  return gb
    raise ValueError(kind)

def gal_chi2(kind, g, agrid, mls, sgrid):
    """chi2 somado sobre o grid de scatter; devolve (n_a,) chi2 ja min sobre
    Upsilon e marginalizado (min) sobre o scatter -> perfil."""
    gb = acc(np.sqrt(g["Vg"]**2 + mls[:,None]*(g["Vd"]**2+g["Vb"]**2)), g["R"])
    P  = pred(kind, gb[:,None,:], agrid[None,:,None])
    lr = np.log(acc(g["Vo"],g["R"]))[None,None,:] - np.log(P)
    base = (2*g["eV"]/g["Vo"])[None,None,:]**2
    out = np.empty((sgrid.size, agrid.size))
    for k,s in enumerate(sgrid):
        c = np.sum(lr**2/(base+s**2), axis=2)     # (n_ml, n_a)
        out[k] = c.min(axis=0)
    return out.min(axis=0), out

def test3(ids,R,Vo,eV,Vg,Vd,Vb):
    print("\n"+"="*72)
    print("T3 — AJUSTE com scatter intrinseco marginalizado + Upsilon por galaxia")
    print("="*72)
    ok=(R>0)&(Vo>0)&(Vg**2+Vd**2+Vb**2>0)
    G=[]
    for gid in sorted(set(ids[ok])):
        m=ids[ok]==gid
        if m.sum()<4: continue
        G.append(dict(R=R[ok][m],Vo=Vo[ok][m],eV=eV[ok][m],
                      Vg=Vg[ok][m],Vd=Vd[ok][m],Vb=Vb[ok][m]))
    npts=sum(len(g["R"]) for g in G); ngal=len(G)
    print(f"  {ngal} galaxias, {npts} pontos")
    agrid=np.logspace(-12.2,-8.7,100)
    mls=np.linspace(0.05,3.0,32)
    sgrid=np.linspace(0.0,0.12,25)          # dex
    res={}
    for kind in ["NEWTON","QMI","MOND_S","MOND_ST","FLOOR"]:
        tot=np.zeros(agrid.size)
        for g in G:
            c,_=gal_chi2(kind,g,agrid,mls,sgrid); tot+=c
        k=int(np.argmin(tot)); a=1.0 if kind=="NEWTON" else agrid[k]
        kpar=0 if kind=="NEWTON" else 1
        dof=npts-ngal-kpar
        res[kind]=dict(a_min=float(a),chi2=float(tot[k]),dof=int(dof),
                       chi2_dof=float(tot[k]/dof))
        print(f"  {kind:8s} a_min={a:.3e}  chi2={tot[k]:10.1f}  chi2/dof={tot[k]/dof:6.2f}")
    print("\n  Delta chi2 vs NEWTON:")
    for k in ["QMI","MOND_S","MOND_ST","FLOOR"]:
        print(f"    {k:8s} {res['NEWTON']['chi2']-res[k]['chi2']:10.1f}")
    print("\n  QMI vs MOND_S (mesmo numero de parametros extra):")
    print(f"    chi2_QMI - chi2_MOND_S = {res['QMI']['chi2']-res['MOND_S']['chi2']:+.1f}")
    print(f"    (positivo = MOND_S melhor)")
    for s in (0.0,0.05,0.10):
        i=int(np.argmin(np.abs(sgrid-s)))
        print(f"\n  scatter fixo em {sgrid[i]:.3f} dex:")
        for kind in ["QMI","MOND_S","FLOOR"]:
            tot=np.zeros(agrid.size)
            for g in G:
                _,full=gal_chi2(kind,g,agrid,mls,sgrid[i:i+1]); tot+=full[0]
            k=int(np.argmin(tot))
            print(f"    {kind:7s} a_min={agrid[k]:.3e}  chi2={tot[k]:10.1f}  "
                  f"chi2/dof={tot[k]/(npts-ngal-1):6.2f}")
    return res

if __name__=="__main__":
    path=sys.argv[1] if len(sys.argv)>1 else "data/SPARC_Lelli2016c.mrt"
    ids,R,Vo,eV,Vg,Vd,Vb=load(path)
    ok=(R>0)&(Vo>0)
    gobs=acc(Vo[ok],R[ok])
    gbar=acc(np.sqrt(Vg[ok]**2+0.5*Vd[ok]**2+0.7*Vb[ok]**2),R[ok])
    test1(gobs,eV[ok],Vo[ok])
    test2(gobs,gbar)
    r3=test3(ids,R,Vo,eV,Vg,Vd,Vb)
    os.makedirs("docs",exist_ok=True)
    json.dump(r3,open("docs/sparc_qmi_result.json","w"),indent=1)
    print("\n  salvo: docs/sparc_qmi_result.json")
