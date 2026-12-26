import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import json
from datetime import datetime, timezone

# البحث مركز على تحضير وتصنيع المواد النانوية
query = 'all:("nanoparticles" OR "nanomaterials" OR "nanotechnology") AND all:("synthesis" OR "preparation" OR "fabrication" OR "sol-gel" OR "hydrothermal" OR "green synthesis")'
encoded_query = urllib.parse.quote(query)
url = f'http://export.arxiv.org/api/query?search_query={encoded_query}&sortBy=submittedDate&sortOrder=descending&max_results=20'

req = urllib.request.Request(url, headers={'User-Agent': 'NanoRadar/1.0'})
with urllib.request.urlopen(req) as response:
    data = response.read()

root = ET.fromstring(data)
ns = {'atom': 'http://www.w3.org/2005/Atom'}

# قاموس طرق التحضير والتوصيف
METHODS_KEYWORDS = {
    'Sol-Gel': ['sol-gel', 'sol gel'],
    'Hydrothermal': ['hydrothermal'],
    'Solvothermal': ['solvothermal'],
    'Green Synthesis': ['green synthesis', 'biosynthesis', 'plant extract', 'eco-friendly synthesis'],
    'Co-precipitation': ['co-precipitation', 'coprecipitation'],
    'CVD': ['cvd', 'chemical vapor deposition'],
    'Electrospinning': ['electrospinning', 'electrospun'],
    'Ball Milling': ['ball milling', 'mechanical milling'],
    'Laser Ablation': ['laser ablation'],
    'Sputtering': ['sputtering', 'magnetron'],
    'Electrodeposition': ['electrodeposition', 'electrochemical deposition'],
    'Microwave-assisted': ['microwave-assisted', 'microwave synthesis'],
    'Sonochemical': ['sonochemical', 'ultrasonic'],
    'Template-assisted': ['template-assisted', 'template method'],
    'FTIR': ['ftir', 'fourier-transform infrared'],
    'XRD': ['xrd', 'x-ray diffraction'],
    'SEM / TEM': ['sem', 'tem', 'scanning electron', 'transmission electron'],
}

papers = []
for entry in root.findall('atom:entry', ns):
    title = ' '.join(entry.find('atom:title', ns).text.split())
    # الملخص بالكامل بدون أي قص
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
