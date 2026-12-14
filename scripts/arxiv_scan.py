"""Scan arXiv for 'crazy theory' papers. Writes JSON to docs/. stdlib only."""
import urllib.request, urllib.parse, xml.etree.ElementTree as ET, time, json, sys, os

BASE = "https://export.arxiv.org/api/query?"
NS = {'a': 'http://www.w3.org/2005/Atom'}

QUERIES = [
    ("qi_star",        'all:"quantized inertia"'),
    ("milgrom_inertia",'all:"modified inertia" AND all:"rotation curves"'),
    ("bh_cosmological",'all:"cosmological coupling" AND all:"black holes"'),
    ("ico",            'all:"indefinite causal order"'),
    ("causalset_liv",  'all:"causal set" AND all:"Lorentz invariance"'),
    ("entropic_grav",  'all:"entropic gravity"'),
    ("superdeterminism",'all:"superdeterminism"'),
    ("retrocausal",    'all:"retrocausal" AND all:"quantum"'),
    ("walking_droplet",'all:"walking droplets" AND all:"quantum"'),
    ("digital_phys",   'all:"discrete spacetime" AND all:"Lorentz invariance"'),
    ("analog_grav",    'all:"analog gravity" AND all:"Bose-Einstein"'),
    ("time_crystal",   'all:"time crystal" AND all:"Floquet"'),
    ("vac_birefringe", 'all:"vacuum birefringence" AND all:"constraint"'),
    ("born_rule",      'all:"Born rule" AND all:"derivation"'),
    ("collapse_models",'all:"objective collapse" AND all:"experiment"'),
    ("cmb_dipole",     'all:"CMB dipole" AND all:"quasars"'),
    ("desi_evolving_de",'all:"evolving dark energy" AND all:"DESI"'),
    ("stochastic_grav",'all:"stochastic gravity" AND all:"decoherence"'),
    ("muon_g2_anomaly",'all:"muon g-2" AND all:"anomaly"'),
    ("quantum_ref_frame",'all:"quantum reference frame"'),
]

def fetch(query, n=8, retries=4):
    p = {"search_query": query, "max_results": str(n),
         "sortBy": "relevance", "sortOrder": "descending"}
    url = BASE + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={
        "User-Agent": "arc-scan/1.0 (research; contact: fabio)",
        "Accept": "application/atom+xml"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return ET.fromstring(data)
        except Exception as e:
            print(f"retry {attempt+1} for {query}: {e}", file=sys.stderr, flush=True)
            time.sleep(30 * (attempt + 1))
    return None

def parse(root):
    out = []
    for e in root.findall('a:entry', NS):
        t = ' '.join(e.find('a:title', NS).text.split())
        aid = e.find('a:id', NS).text.split('/abs/')[-1]
        pub = e.find('a:published', NS).text[:10]
        s = ' '.join(e.find('a:summary', NS).text.split())
        cats = ','.join(c.get('term') for c in e.findall('a:category', NS))
        out.append({"id": aid, "date": pub, "title": t, "abs": s, "cats": cats})
    return out

def main():
    dest = sys.argv[1] if len(sys.argv) > 1 else "docs/arXiv_raw_scan.json"
    only = sys.argv[2:] if len(sys.argv) > 2 else None
    res = {}
    if os.path.exists(dest):
        with open(dest) as f:
            res = json.load(f)
    for key, q in QUERIES:
        if only and key not in only:
            continue
        if key in res and res[key]:
            continue
        root = fetch(q)
        res[key] = parse(root) if root is not None else []
        print(f"{key}: {len(res[key])} hits", flush=True)
        with open(dest, "w") as f:
            json.dump(res, f, indent=1, ensure_ascii=False)
        time.sleep(10)
    print("total papers:", sum(len(v) for v in res.values()))

if __name__ == "__main__":
    main()
