#!/usr/bin/env python3
"""Tripé de validacao local (decisao de arquitetura do arc).

Toda proposta so vira resultado se passar por tres portoes:
  (A) reproduz o que a literatura ja mediu  -> o instrumento funciona
  (B) derruba o que deveria derrubar        -> tem poder, nao e' tautologia
  (C) sobrevive a um controle negativo      -> o efeito nao vem do estimador

Uso:  python scripts/tripe.py            (roda os tres)
      python scripts/tripe.py --gate B  (roda um)
"""
import sys, json, os, argparse

DEST = "docs/tripe.json"

def gate_A_sparc():
    """(A) O instrumento reproduz um numero da literatura com o dado publico.

    Alvo: o a_min (a0) pedido por MOND simples nos dados SPARC.
    McGaugh, Lelli & Schombert 2016 dao a0 = 1.20e-10 m/s^2.
    Nosso ajuste livre (sparc_rar_test.py, T3) da o mesmo parametro.
    """
    r = json.load(open("docs/sparc_qmi_result.json"))
    a0_mond = r["MOND_S"]["a_min"]
    lit = 1.20e-10
    ratio = a0_mond / lit
    ok = 0.5 < ratio < 2.0
    return dict(gate="A", target="a0 de MOND simples em SPARC",
                lit=lit, measured=a0_mond, ratio=ratio,
                passed=ok,
                note=("reproduz a escala de a0" if ok else
                      "NAO reproduz: instrumento suspeito"))

def gate_B_refutation():
    """(B) O instrumento tem poder: derruba o que deve morrer.

    Um piso rígido em 1.8e-11 (Gillot) implica g_obs >= 1.8e-11 em TODO ponto.
    Se o teste nao encontra pontos abaixo, ele nao tem poder nenhum.
    """
    import numpy as np
    KPC=3.0856775814913673e19
    R=[];Vo=[];eV=[]
    for line in open("data/SPARC_Lelli2016c.mrt",encoding="utf-8",errors="ignore"):
        s=line.split()
        if len(s)<10 or not s[0][0].isalpha(): continue
        try: v=[float(x) for x in s[1:9]]
        except ValueError: continue
        R.append(v[1]);Vo.append(v[2]);eV.append(v[3])
    R=np.array(R);Vo=np.array(Vo);eV=np.array(eV)
    ok=(R>0)&(Vo>0)
    g=((Vo[ok]*1e3)**2)/(R[ok]*KPC)
    sg=2*eV[ok]/Vo[ok]
    thr=1.8e-11
    below=int((g<thr).sum())
    hard=int((((np.log(thr)-np.log(g))/sg)>3).sum())
    ok_gate = hard>10
    return dict(gate="B", target="piso rigido em 1.8e-11",
                points_below=below, points_above_3sigma=hard,
                passed=ok_gate,
                note=("tem poder: refuta com margem" if ok_gate else
                      "SEM PODER: nao distingue nada"))

def gate_C_negative_control():
    """(C) Controle negativo: dados sem a estrutura devem dar NADA.

    Roda o ajuste de MOND simples em dados embaralhados (g_obs trocado entre
    pontos aleatoriamente). A estrutura RAR deve sumir. Se o modelo ainda
    'acha' um a0 bom, o achado e' propriedade do estimador.
    """
    import numpy as np
    KPC=3.0856775814913673e19
    rows=[]
    for line in open("data/SPARC_Lelli2016c.mrt",encoding="utf-8",errors="ignore"):
        s=line.split()
        if len(s)<10 or not s[0][0].isalpha(): continue
        try: v=[float(x) for x in s[1:9]]
        except ValueError: continue
        rows.append([s[0]]+v)
    ids=np.array([r[0] for r in rows])
    R=np.array([r[2] for r in rows]);Vo=np.array([r[3] for r in rows])
    Vg=np.array([r[5] for r in rows]);Vd=np.array([r[6] for r in rows]);Vb=np.array([r[7] for r in rows])
    ok=(R>0)&(Vo>0)&(Vg**2+Vd**2+Vb**2>0)
    ids,R,Vo,Vg,Vd,Vb=ids[ok],R[ok],Vo[ok],Vg[ok],Vd[ok],Vb[ok]
    acc=lambda V,Rr:(V*1e3)**2/(Rr*KPC)
    rng=np.random.default_rng(0)
    gobs=acc(Vo,R)
    gobs_shuf=rng.permutation(gobs)          # destrói o pareamento g_obs<->g_bar
    gbar=acc(np.sqrt(Vg**2+0.5*Vd**2+0.7*Vb**2),R)
    grid=np.logspace(-12,-8.7,80)
    def best(g_obs):
        c=[]
        for a in grid:
            x=np.clip(gbar/a,1e-14,None)
            pred=gbar/(1-np.exp(-np.sqrt(x)))
            lr=np.log(g_obs)-np.log(pred)
            c.append(np.sum(lr**2))
        i=int(np.argmin(c)); return grid[i], c[i]
    a_real,c_real=best(gobs)
    a_shuf,c_shuf=best(gobs_shuf)
    # chi2 com scatter implicito: comparar em log, sem erro (so forma)
    ok_gate = c_shuf > 5*c_real
    return dict(gate="C", target="estrutura RAR sobrevive ao embaralhamento",
                a0_real=a_real, chi2_real=c_real,
                a0_shuffled=a_shuf, chi2_shuffled=c_shuf,
                ratio=c_shuf/max(c_real,1e-30), passed=ok_gate,
                note=("controle negativo funciona: embaralhar destroi o ajuste"
                      if ok_gate else "SUSPEITO: embaralhar ainda ajusta"))

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--gate",default=None)
    args=ap.parse_args()
    gates={"A":gate_A_sparc,"B":gate_B_refutation,"C":gate_C_negative_control}
    out={}
    for k,f in gates.items():
        if args.gate and args.gate!=k: continue
        r=f(); out[k]=r
        print(f"[{'PASS' if r['passed'] else 'FAIL'}] portao {k}: {r['target']}")
        for kk,vv in r.items():
            if kk in ("gate","target","passed"): continue
            print(f"        {kk}: {vv}")
    if out:
        all_prev = {}
        if os.path.exists(DEST): all_prev=json.load(open(DEST))
        all_prev.update(out)
        json.dump(all_prev,open(DEST,"w"),indent=1,default=float)
        print(f"\nsalvo: {DEST}")
    return 0 if all(r["passed"] for r in out.values()) else 1

if __name__=="__main__":
    sys.exit(main())
