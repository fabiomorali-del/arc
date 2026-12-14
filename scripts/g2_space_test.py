"""Teste do espaco g2: MI (inercia modificada) prediz area ZERO, DM prediz area != 0.

Base: arXiv:1710.03096v3 (Ghari, Haghi & Amiri 2017).
  Percorrendo r de dentro para fora, (g_N, g_tot) desenha um laco fechado.
  MI: area ZERO -- os ramos r < r_N e r >= r_N coincidem (r_N = raio de g_N max).
  DM com core: laco fechado com area != 0.

Medida operacional, sem supor o modelo verdadeiro:
  ajusta log g_tot = a + b log g_N no ramo INTERNO e prediz o ramo EXTERNO.
  MI exige residuo zero em todas as galaxias.

Controles:
  (1) embaralhar o pareamento radial -> a estrutura some; o residuo deve piorar.
  (2) ajuste no ramo EXTERNO predizendo o INTERNO -> assimetria diagnostica:
      se o erro aparece so numa direcao, e' artefato do ajuste, nao fisica.
"""
import numpy as np, sys, json, os

KPC_M = 3.0856775814913673e19

def load(path):
    ids,R,Vo,eV,Vg,Vd,Vb = ([] for _ in range(7))
    for line in open(path,encoding="utf-8",errors="ignore"):
        s=line.split()
        if len(s)<10 or not s[0][0].isalpha(): continue
        try: v=[float(x) for x in s[1:9]]
        except ValueError: continue
        ids.append(s[0]); R.append(v[1]); Vo.append(v[2]); eV.append(v[3])
        Vg.append(v[4]); Vd.append(v[5]); Vb.append(v[6])
    return np.array(ids), *(np.array(x) for x in (R,Vo,eV,Vg,Vd,Vb))

def acc(V,R): return (V*1e3)**2/(R*KPC_M)

def _fit_pred(xtr, ytr, xte, yte, te_eV, te_Vo):
    A = np.polyfit(xtr, ytr, 1)
    res = yte - np.polyval(A, xte)
    sg  = np.clip(2*te_eV/te_Vo, 1e-3, None)
    return float(np.sqrt(np.mean(res**2))), float(np.sqrt(np.mean((res/sg)**2)))

def one_galaxy(R,Vo,eV,Vg,Vd,Vb,ml,rng=None,reverse=False):
    o=np.argsort(R)
    R,Vo,eV,Vg,Vd,Vb = R[o],Vo[o],eV[o],Vg[o],Vd[o],Vb[o]
    if rng is not None:
        p=rng.permutation(R.size); Vo=Vo[p]
    gN=acc(np.sqrt(Vg**2+ml*(Vd**2+Vb**2)),R); gt=acc(Vo,R)
    ok=(gN>0)&(gt>0)
    if ok.sum()<6: return None
    gN,gt,eV,Vo,R = gN[ok],gt[ok],eV[ok],Vo[ok],R[ok]
    rN=R[np.argmax(gN)]
    inner=R<rN; outer=~inner
    if inner.sum()<3 or outer.sum()<2 or gN[inner].min()<=0 or gN[outer].min()<=0:
        return None
    if reverse:
        rms,z = _fit_pred(np.log(gN[outer]),np.log(gt[outer]),
                          np.log(gN[inner]),np.log(gt[inner]),eV[inner],Vo[inner])
    else:
        rms,z = _fit_pred(np.log(gN[inner]),np.log(gt[inner]),
                          np.log(gN[outer]),np.log(gt[outer]),eV[outer],Vo[outer])
    return rms, z, int(inner.sum()), int(outer.sum())

def summarize(tag, arr):
    a=np.array(arr)
    print(f"  {tag:32s} n={a.size:3d}  mediana={np.median(a):7.2f}σ  "
          f"q16={np.percentile(a,16):7.2f}  q84={np.percentile(a,84):7.2f}  "
          f"frac<3σ={np.mean(a<3):.2f}")

def run(path, ml=0.5, minpts=8):
    ids,R,Vo,eV,Vg,Vd,Vb = load(path)
    ok=(R>0)&(Vo>0)&(Vg**2+Vd**2+Vb**2>0)
    ids,R,Vo,eV,Vg,Vd,Vb = ids[ok],R[ok],Vo[ok],eV[ok],Vg[ok],Vd[ok],Vb[ok]
    rng=np.random.default_rng(7)
    fwd=[]; rev=[]; shuf=[]; rmsf=[]; rmss=[]
    for gid in sorted(set(ids)):
        m=ids==gid
        if m.sum()<minpts: continue
        a=one_galaxy(R[m],Vo[m],eV[m],Vg[m],Vd[m],Vb[m],ml)
        b=one_galaxy(R[m],Vo[m],eV[m],Vg[m],Vd[m],Vb[m],ml,reverse=True)
        c=one_galaxy(R[m],Vo[m],eV[m],Vg[m],Vd[m],Vb[m],ml,rng=rng)
        if a: fwd.append(a[1]); rmsf.append(a[0])
        if b: rev.append(b[1])
        if c: shuf.append(c[1]); rmss.append(c[0])
    print(f"  galaxias: {len(fwd)}")
    print("\n  residuo em SIGMA (ramo interno preve o externo):")
    summarize("MI exige ~0", fwd)
    print("\n  controles:")
    summarize("invertido (ext->int)", rev)
    summarize("pareamento embaralhado", shuf)
    print(f"\n  residuo mediano em dex: real={np.median(rmsf):.4f}  "
          f"embaralhado={np.median(rmss):.4f}")
    return fwd, rev, shuf

if __name__=="__main__":
    print("="*72); print("ESPACO g2 — MI prediz area zero, DM prediz area != 0"); print("="*72)
    f,r,s = run(sys.argv[1] if len(sys.argv)>1 else "data/SPARC_Lelli2016c.mrt")
    os.makedirs("docs",exist_ok=True)
    json.dump({"n_gal":len(f),
               "median_sigma_forward":float(np.median(f)),
               "frac_below_3sigma":float(np.mean(np.array(f)<3)),
               "median_sigma_reverse":float(np.median(r)),
               "median_sigma_shuffled":float(np.median(s))},
              open("docs/g2_space_result.json","w"),indent=1)
    print("\n  salvo: docs/g2_space_result.json")
