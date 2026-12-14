"""Wave 3: as duas queries que voltaram vazias na wave 2, com sintaxe corrigida.

Na wave 2, 'all:"Mach effect" AND all:"propulsion"' e
'all:"gravitational decoherence" AND all:"tabletop"' retornaram 0 --
nao por falta de papers, mas porque a sintaxe falhou silenciosamente
(a API do arXiv devolve feed vazio em vez de erro).
Testado manualmente: as duas familias existem. Aqui vao com termos simples.
"""
import urllib.request, urllib.parse, xml.etree.ElementTree as ET, time, json, sys, os

BASE="https://export.arxiv.org/api/query?"
NS={'a':'http://www.w3.org/2005/Atom'}
QUERIES=[
 ("woodward_mach",   'all:"Mach effect"'),
 ("mach_thruster",   'all:Woodward+AND+all:propulsion'),
 ("grav_decoherence",'all:"gravitational decoherence"'),
 ("levitated_decoh", 'all:"decoherence" AND all:"levitated"'),
]

def fetch(q,n=8,retries=4):
    url=BASE+urllib.parse.urlencode({"search_query":q,"max_results":str(n),
                                     "sortBy":"relevance","sortOrder":"descending"})
    req=urllib.request.Request(url,headers={"User-Agent":"arc-scan/1.0 (research)"})
    for i in range(retries):
        try:
            with urllib.request.urlopen(req,timeout=60) as r: return ET.fromstring(r.read())
        except Exception as e:
            print(f"retry {i+1} {q}: {e}",file=sys.stderr,flush=True); time.sleep(30*(i+1))
    return None

def parse(root):
    out=[]
    for e in root.findall('a:entry',NS):
        out.append({"id":e.find('a:id',NS).text.split('/abs/')[-1],
                    "date":e.find('a:published',NS).text[:10],
                    "title":' '.join(e.find('a:title',NS).text.split()),
                    "abs":' '.join(e.find('a:summary',NS).text.split()),
                    "cats":','.join(c.get('term') for c in e.findall('a:category',NS))})
    return out

def main():
    dest="docs/arXiv_raw_scan3.json"
    res=json.load(open(dest)) if os.path.exists(dest) else {}
    for k,q in QUERIES:
        if res.get(k): continue
        root=fetch(q); res[k]=parse(root) if root is not None else []
        print(f"{k}: {len(res[k])}",flush=True)
        json.dump(res,open(dest,"w"),indent=1,ensure_ascii=False); time.sleep(10)
    print("total:",sum(len(v) for v in res.values()))

if __name__=="__main__": main()
