import urllib.request
import xml.etree.ElementTree as ET
import json
from datetime import datetime

# كلمات مفتاحية لاستخراج طرق التحضير تلقائياً من ملخص البحث
SYNTHESIS_METHODS = {
    "Sol-Gel": ["sol-gel", "sol gel"],
    "Hydrothermal": ["hydrothermal", "solvothermal"],
    "Green Synthesis": ["green synthesis", "plant extract", "biosynthesis", "eco-friendly"],
    "Electrospinning": ["electrospinning", "electrospun"],
    "CVD": ["chemical vapor deposition", "cvd"],
    "Ball Milling": ["ball milling", "mechanical milling"],
    "Co-precipitation": ["co-precipitation", "coprecipitation"]
}

# رابط البحث في قاعدة بيانات arXiv عن أحدث أبحاث النانو
url = "http://export.arxiv.org/api/query?search_query=all:nanotechnology+OR+all:nanoparticles+OR+all:nanomaterials&sortBy=submittedDate&sortOrder=descending&max_results=15"

req = urllib.request.urlopen(url)
xml_data = req.read()
root = ET.fromstring(xml_data)

ns = {'atom': 'http://www.w3.org/2005/Atom'}
papers = []

for entry in root.findall('atom:entry', ns):
    title = entry.find('atom:title', ns).text.strip().replace('\n', ' ')
    summary = entry.find('atom:summary', ns).text.strip().replace('\n', ' ')
    link = entry.find('atom:id', ns).text.strip()
    published = entry.find('atom:published', ns).text[:10]
    
    authors = [a.find('atom:name', ns).text for a in entry.findall('atom:author', ns)]
    
    # اكتشاف طريقة التحضير من نص الملخص
    detected_methods = []
    text_lower = (title + " " + summary).lower()
    for method, keywords in SYNTHESIS_METHODS.items():
        if any(kw in text_lower for kw in keywords):
            detected_methods.append(method)
            
    if not detected_methods:
        detected_methods = ["General / Theoretical"]

    papers.append({
        "title": title,
        "summary": summary[:350] + "...",
        "authors": authors[:3],
        "published": published,
        "link": link,
        "methods": detected_methods
    })

output = {
    "last_updated": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    "total_papers": len(papers),
    "papers": papers
}

with open("papers.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Successfully fetched {len(papers)} papers!")
