import urllib.request
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET
import json
import time
import os
from datetime import datetime, timezone

# بحث مركز أكثر على طرق التحضير والتخليق الفعلية للمواد النانوية
query = (
    'all:("nanoparticles" OR "nanomaterials" OR "nanocomposites" OR "quantum dots") '
    'AND all:("sol-gel" OR "hydrothermal" OR "solvothermal" OR "green synthesis" OR '
    '"co-precipitation" OR "electrospinning" OR "cvd" OR "ball milling" OR '
    '"laser ablation" OR "sputtering" OR "microwave-assisted" OR "sonochemical" OR '
    '"thermal decomposition" OR "pyrolysis" OR "detonation")'
)
encoded_query = urllib.parse.quote(query)
url = (
    f'https://export.arxiv.org/api/query?search_query={encoded_query}'
    '&sortBy=submittedDate&sortOrder=descending&max_results=20'
)

HEADERS = {
    'User-Agent': 'AhmedSamirNanoRadar/1.0 (https://ahmedsamirabc456-bot.github.io/nano-radar/)'
}

def fetch_arxiv_data(target_url, max_retries=4):
    wait_seconds = 15
    for attempt in range(1, max_retries + 1):
        try:
            print(f"Attempt {attempt}/{max_retries}: Fetching data from arXiv...")
            req = urllib.request.Request(target_url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                print(f"HTTP Error {e.code} received. Waiting {wait_seconds}s before retrying...")
                if attempt < max_retries:
                    time.sleep(wait_seconds)
                    wait_seconds *= 2
                else:
                    raise
            else:
                raise
        except Exception as e:
            print(f"Network error: {e}. Waiting {wait_seconds}s before retrying...")
            if attempt < max_retries:
                time.sleep(wait_seconds)
                wait_seconds *= 2
            else:
                raise

try:
    data = fetch_arxiv_data(url)
except Exception as final_error:
    print(f"Failed after multiple retries: {final_error}")
    if os.path.exists('papers.json'):
        print("Keeping existing papers.json intact so the site stays online.")
        exit(0)
    else:
        raise

root = ET.fromstring(data)
ns = {'atom': 'http://www.w3.org/2005/Atom'}

# قاموس موسّع لطرق التحضير والتوصيف
METHODS_KEYWORDS = {
    # طرق التحضير (Synthesis Methods)
    'Sol-Gel': ['sol-gel', 'sol gel'],
    'Hydrothermal': ['hydrothermal'],
    'Solvothermal': ['solvothermal'],
    'Green Synthesis': ['green synthesis', 'biosynthesis', 'plant extract', 'eco-friendly synthesis', 'biogenic'],
    'Co-precipitation': ['co-precipitation', 'coprecipitation'],
    'CVD': ['cvd', 'chemical vapor deposition'],
    'PVD': ['pvd', 'physical vapor deposition'],
    'ALD': ['ald', 'atomic layer deposition'],
    'Electrospinning': ['electrospinning', 'electrospun'],
    'Ball Milling': ['ball milling', 'mechanical milling', 'mechanochemical'],
    'Laser Ablation': ['laser ablation', 'pulsed laser'],
    'Sputtering': ['sputtering', 'magnetron'],
    'Electrodeposition': ['electrodeposition', 'electrochemical deposition'],
    'Microwave-assisted': ['microwave-assisted', 'microwave synthesis'],
    'Sonochemical': ['sonochemical', 'ultrasonic'],
    'Microemulsion': ['microemulsion'],
    'Thermal Decomposition': ['thermal decomposition'],
    'Pyrolysis': ['pyrolysis', 'spray pyrolysis'],
    'Detonation Synthesis': ['detonation', 'detonation-driven'],
    'Wet Chemical': ['wet chemical', 'chemical reduction', 'polyol'],
    'Template-assisted': ['template-assisted', 'template method'],
    'Photochemical': ['photochemical', 'photoreduction'],
    # طرق التوصيف (Characterization)
    'FTIR': ['ftir', 'fourier-transform infrared'],
    'XRD': ['xrd', 'x-ray diffraction'],
    'SEM / TEM': ['sem', 'tem', 'hrtem', 'fesem', 'scanning electron', 'transmission electron'],
    'UV-Vis': ['uv-vis', 'uv-visible', 'absorbance', 'photoluminescence'],
    'XPS': ['xps', 'x-ray photoelectron'],
    'Raman': ['raman'],
    'DLS': ['dls', 'dynamic light scattering'],
    'TGA': ['tga', 'thermogravimetric'],
    'AFM': ['afm', 'atomic force microscopy'],
    'BET': ['bet', 'surface area'],
}

papers = []
for entry in root.findall('atom:entry', ns):
    title = ' '.join(entry.find('atom:title', ns).text.split())
    summary = ' '.join(entry.find('atom:summary', ns).text.split())
    published = entry.find('atom:published', ns).text[:10]
    link = entry.find('atom:id', ns).text

    text_to_check = (title + ' ' + summary).lower()
    detected_methods = []
    for method, keywords in METHODS_KEYWORDS.items():
        if any(kw in text_to_check for kw in keywords):
            detected_methods.append(method)

    if not detected_methods:
        detected_methods = ['Nanomaterials Synthesis']

    papers.append({
        'title': title,
        'summary': summary,
        'published': published,
        'link': link,
        'methods': detected_methods
    })

output = {
    'last_updated': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
    'total_papers': len(papers),
    'papers': papers
}

with open('papers.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Successfully fetched {len(papers)} papers.")
