"""Wave 2: wilder theories. Appends to docs/arXiv_raw_scan2.json"""
import urllib.request, urllib.parse, xml.etree.ElementTree as ET, time, json, sys, os

BASE = "https://export.arxiv.org/api/query?"
NS = {'a': 'http://www.w3.org/2005/Atom'}

QUERIES = [
    ("many_interacting_worlds", 'all:"many interacting worlds"'),
    ("pilot_wave_hydro",        'all:"pilot-wave" AND all:"hydrodynamics"'),
    ("orchor_microtubule",      'all:"Orch OR" OR (all:"microtubule" AND all:"quantum coherence")'),
    ("woodward_mach",           'all:"Mach effect" AND all:"propulsion"'),
    ("dynamic_casimir",         'all:"dynamical Casimir effect"'),
    ("superconductor_gravity",  'all:"superconductor" AND all:"gravitational" AND all:"quantum"'),
    ("black_hole_info_page",    'all:"island formula" AND all:"Page curve"'),
    ("hooft_ca",                'all:"cellular automaton" AND all:"quantum field theory" AND all:"discreteness"'),
    ("vacuum_friction",         'all:"quantum vacuum friction"'),
    ("anomalous_heating",       'all:"anomalous heating" AND all:"ion trap"'),
    ("dark_matter_direct",      'all:"direct detection" AND all:"dark matter" AND all:"annual modulation"'),
    ("nano_mech_decoherence",   'all:"decoherence" AND all:"levitated" AND all:"nanoparticle"'),
    ("gravitational_decoherence",'all:"gravitational decoherence" AND all:"tabletop"'),
    ("arrow_of_time",           'all:"arrow of time" AND all:"entanglement" AND all:"cosmology"'),
    ("fine_structure_vary",     'all:"fine-structure constant" AND all:"varying" AND all:"quasar"'),
    ("isotropy_quasar",         'all:"cosmological principle" AND all:"quasar" AND all:"anisotropy"'),
    ("ai_theory_discovery",     'all:"AI" AND all:"scientific discovery" AND all:"symbolic regression" AND all:"physics"'),
    ("stochastic_thermo_info",  'all:"information engine" AND all:"feedback" AND all:"experiment"'),
    ("maxwell_demon",           'all:"Maxwell demon" AND all:"measurement"'),
    ("quantum_darwinism",       'all:"quantum Darwinism"'),
]

def fetch(query, n=8, retries=4):
    p = {"search_query": query, "max_results": str(n),
         "sortBy": "relevance", "sortOrder": "descending"}
    url = BASE + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={
        "User-Agent": "arc-scan/1.0 (research)",
        "Accept": "application/atom+xml"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return ET.fromstring(data)
        except Exception as e:
            print(f"retry {attempt+1} {query}: {e}", file=sys.stderr, flush=True)
            time.sleep(30 * (attempt + 1))
    return None

def parse(root):
    out = []
    for e in root.findall('a:entry', NS):
        out.append({
            "id": e.find('a:id', NS).text.split('/abs/')[-1],
            "date": e.find('a:published', NS).text[:10],
            "title": ' '.join(e.find('a:title', NS).text.split()),
            "abs": ' '.join(e.find('a:summary', NS).text.split()),
            "cats": ','.join(c.get('term') for c in e.findall('a:category', NS)),
        })
    return out

def main():
    dest = "docs/arXiv_raw_scan2.json"
    res = json.load(open(dest)) if os.path.exists(dest) else {}
    for key, q in QUERIES:
        if res.get(key):
            continue
        root = fetch(q)
        res[key] = parse(root) if root is not None else []
        print(f"{key}: {len(res[key])}", flush=True)
        json.dump(res, open(dest, "w"), indent=1, ensure_ascii=False)
        time.sleep(10)
    print("total:", sum(len(v) for v in res.values()))

if __name__ == "__main__":
    main()
