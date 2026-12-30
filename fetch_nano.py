import urllib.request
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET
import json
import time
import os
import re
from datetime import datetime, timezone

HEADERS = {
    'User-Agent': 'AhmedSamirNanoRadar/2.0 (https://ahmedsamirabc456-bot.github.io/nano-radar/; mailto:ahmedsamir@example.com)'
}

# الحد الأقصى للأرشيف التراكمي عشان ملف الموقع يفضل سريع (تقدر ترفعه براحتك)
MAX_ARCHIVE_SIZE = 3000

# الحد الأدنى لطول الملخص (لاستبعاد الملخصات القصيرة جداً)
MIN_SUMMARY_LENGTH = 250

# قواميس التصنيف التلقائي
METHODS_KEYWORDS = {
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
    'FTIR': ['ftir', 'fourier-transform infrared', 'fourier transform infrared'],
    'XRD': ['xrd', 'x-ray diffraction'],
    'SEM / TEM': ['sem', 'tem', 'hrtem', 'fesem', 'scanning electron', 'transmission electron'],
    'UV-Vis': ['uv-vis', 'uv-visible', 'uv/vis', 'absorbance', 'photoluminescence'],
    'XPS': ['xps', 'x-ray photoelectron'],
    'Raman': ['raman'],
    'DLS': ['dls', 'dynamic light scattering'],
    'TGA': ['tga', 'thermogravimetric'],
    'AFM': ['afm', 'atomic force microscopy'],
    'BET': ['bet', 'surface area'],
}

MATERIALS_KEYWORDS = {
    'ZnO': ['zno', 'zinc oxide'],
    'TiO2': ['tio2', 'titanium dioxide'],
    'Graphene': ['graphene', 'rgo', 'graphene oxide'],
    'Carbon Dots': ['carbon dots', 'c-dots', 'carbon quantum dots'],
    'Silver NPs (Ag)': ['silver nanoparticles', 'ag nps', 'agnps', 'nano-silver'],
    'Gold NPs (Au)': ['gold nanoparticles', 'au nps', 'aunps', 'nano-gold'],
    'Fe3O4': ['fe3o4', 'magnetite', 'iron oxide'],
    'CuO': ['cuo', 'copper oxide'],
    'SiO2': ['sio2', 'silica nanoparticles'],
    'Quantum Dots': ['quantum dots', 'qds'],
    'MXene': ['mxene', 'ti3c2'],
    'MOF': ['mof', 'metal-organic framework'],
    'CNTs': ['carbon nanotube', 'cnt', 'mwcnt', 'swcnt'],
    'Perovskite': ['perovskite'],
}

APPS_KEYWORDS = {
    'Photocatalysis': ['photocatalys', 'photocatalytic', 'dye degradation'],
    'Drug Delivery': ['drug delivery', 'cancer', 'therapeutic', 'biomedical'],
    'Solar Cells': ['solar cell', 'photovoltaic'],
    'Water Treatment': ['water treatment', 'wastewater', 'adsorption', 'heavy metal'],
    'Gas Sensors': ['gas sensor', 'sensing', 'biosensor'],
    'Antibacterial': ['antibacterial', 'antimicrobial', 'bactericidal'],
    'Batteries / Energy': ['battery', 'batteries', 'supercapacitor', 'energy storage', 'lithium-ion'],
    'Catalysis': ['catalyst', 'catalytic', 'hydrogen evolution', 'her', 'oer'],
}

def clean_text(text):
    if not text:
        return ''
    text = re.sub(r'<[^>]+>', ' ', text)
    return ' '.join(text.split())

def detect_keywords(text, rules):
    lower = text.lower()
    found = []
    for label, keywords in rules.items():
        if any(kw in lower for kw in keywords):
            found.append(label)
    return found

def fetch_url(url, max_retries=3):
    wait_seconds = 10
    for attempt in range(1, max_retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as e:
            print(f"HTTP {e.code} on attempt {attempt}/{max_retries} for {url[:60]}...")
            if e.code == 429 or e.code >= 500:
                if attempt < max_retries:
                    time.sleep(wait_seconds)
                    wait_seconds *= 2
                else:
                    return None
            else:
                return None
        except Exception as e:
            print(f"Error on attempt {attempt}/{max_retries}: {e}")
            if attempt < max_retries:
                time.sleep(wait_seconds)
                wait_seconds *= 2
            else:
                return None

def reconstruct_openalex_abstract(inverted_index):
    if not inverted_index or not isinstance(inverted_index, dict):
        return ''
    word_positions = []
    for word, positions in inverted_index.items():
        for pos in positions:
            word_positions.append((pos, word))
    word_positions.sort(key=lambda x: x[0])
    return ' '.join(word for _, word in word_positions)

def build_paper(title, summary, published, link, source, pdf_link=''):
    title = clean_text(title)
    summary = clean_text(summary)
    if not title or not link:
        return None
    # استبعاد الأبحاث ذات الملخص القصير جداً
    if not summary or len(summary) < MIN_SUMMARY_LENGTH:
        return None
    full_text = f"{title} {summary}"
    methods = detect_keywords(full_text, METHODS_KEYWORDS)
    if not methods:
        methods = ['Nanomaterials Synthesis']
    materials = detect_keywords(full_text, MATERIALS_KEYWORDS)
    applications = detect_keywords(full_text, APPS_KEYWORDS)
    return {
        'title': title,
        'summary': summary,
        'published': (published or '')[:10],
        'link': link,
        'pdf_link': pdf_link or link,
        'source': source,
        'methods': methods,
        'materials': materials,
        'applications': applications,
    }

# 1. المصدر الأول: arXiv (50 بحث)
def fetch_arxiv():
    print("Fetching from arXiv...")
    query = (
        'all:("nanoparticles" OR "nanomaterials" OR "nanocomposites" OR "quantum dots" OR '
        '"nanofibers" OR "nanocrystals" OR "nanotubes" OR "nanostructures" OR "graphene" OR "MXene" OR "MOF") '
        'AND all:("sol-gel" OR "hydrothermal" OR "solvothermal" OR "green synthesis" OR '
        '"co-precipitation" OR "electrospinning" OR "cvd" OR "ball milling" OR '
        '"laser ablation" OR "sputtering" OR "microwave-assisted" OR "sonochemical" OR '
        '"thermal decomposition" OR "pyrolysis" OR "detonation")'
    )
    url = (
        f'https://export.arxiv.org/api/query?search_query={urllib.parse.quote(query)}'
        '&sortBy=submittedDate&sortOrder=descending&max_results=50'
    )
    data = fetch_url(url)
    if not data:
        return []
    papers = []
    try:
        root = ET.fromstring(data)
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        for entry in root.findall('atom:entry', ns):
            title = entry.find('atom:title', ns).text
            summary = entry.find('atom:summary', ns).text
            published = entry.find('atom:published', ns).text[:10]
            link = entry.find('atom:id', ns).text
            pdf_link = link.replace('arxiv.org/abs/', 'arxiv.org/pdf/') + '.pdf' if 'arxiv.org/abs/' in link else link
            p = build_paper(title, summary, published, link, 'arXiv', pdf_link)
            if p:
                papers.append(p)
    except Exception as e:
        print(f"arXiv parse error: {e}")
    print(f"  -> Got {len(papers)} papers from arXiv")
    return papers

# 2. المصدر الثاني: Europe PMC (PubMed) (50 بحث)
def fetch_europe_pmc():
    print("Fetching from Europe PMC (PubMed)...")
    query = (
        '("nanoparticles" OR "nanomaterials" OR "nanocomposites" OR "nanofibers" OR "nanocrystals" OR "nanotubes") '
        'AND ("green synthesis" OR "hydrothermal" OR "sol-gel" OR "biosynthesis" OR "co-precipitation" OR "electrospinning")'
    )
    url = (
        f'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={urllib.parse.quote(query)}'
        '&format=json&pageSize=50&sort=P_PDATE_D%20desc'
    )
    data = fetch_url(url)
    if not data:
        return []
    papers = []
    try:
        js = json.loads(data.decode('utf-8'))
        results = js.get('resultList', {}).get('result', [])
        for r in results:
            title = r.get('title', '')
            summary = r.get('abstractText', '')
            published = r.get('firstPublicationDate', '')
            pmid = r.get('id', '')
            doi = r.get('doi', '')
            if doi:
                link = f"https://doi.org/{doi}"
            elif pmid:
                link = f"https://europepmc.org/article/MED/{pmid}"
            else:
                continue
            journal = r.get('journalTitle', 'Europe PMC')
            p = build_paper(title, summary, published, link, f"PubMed ({journal})" if journal else 'Europe PMC')
            if p:
                papers.append(p)
    except Exception as e:
        print(f"Europe PMC parse error: {e}")
    print(f"  -> Got {len(papers)} papers from Europe PMC")
    return papers

# 3. المصدر الثالث: OpenAlex (50 بحث)
def fetch_openalex():
    print("Fetching from OpenAlex...")
    search = 'nanoparticles nanomaterials nanocomposites nanofibers nanotubes synthesis'
    url = (
        f'https://api.openalex.org/works?search={urllib.parse.quote(search)}'
        '&sort=publication_date:desc&per-page=50'
    )
    data = fetch_url(url)
    if not data:
        return []
    papers = []
    try:
        js = json.loads(data.decode('utf-8'))
        for w in js.get('results', []):
            title = w.get('title', '')
            summary = reconstruct_openalex_abstract(w.get('abstract_inverted_index'))
            published = w.get('publication_date', '')
            link = w.get('doi') or w.get('id', '')
            pdf_link = ''
            oa = w.get('open_access') or {}
            if oa.get('oa_url'):
                pdf_link = oa['oa_url']
            loc = w.get('primary_location') or {}
            src = (loc.get('source') or {}).get('display_name', 'OpenAlex')
            p = build_paper(title, summary, published, link, f"OpenAlex ({src})" if src else 'OpenAlex', pdf_link)
            if p:
                papers.append(p)
    except Exception as e:
        print(f"OpenAlex parse error: {e}")
    print(f"  -> Got {len(papers)} papers from OpenAlex")
    return papers

def main():
    # تحميل الأرشيف القديم (عشان يفضل تراكمي ومفيش بحث يتمسح)
    existing_papers = []
    if os.path.exists('papers.json'):
        try:
            with open('papers.json', 'r', encoding='utf-8') as f:
                old_data = json.load(f)
                raw_old = old_data.get('papers', []) if isinstance(old_data, dict) else old_data
                # تصفية أي أبحاث قديمة ملخصها قصير جداً
                existing_papers = [p for p in raw_old if len(clean_text(p.get('summary', ''))) >= MIN_SUMMARY_LENGTH]
            print(f"Loaded {len(existing_papers)} existing papers from archive.")
        except Exception as e:
            print(f"Warning: could not read old papers.json ({e}), starting fresh.")

    # جمع الأبحاث الجديدة من الـ 3 مصادر
    new_papers = []
    new_papers.extend(fetch_arxiv())
    new_papers.extend(fetch_europe_pmc())
    new_papers.extend(fetch_openalex())

    if not new_papers and existing_papers:
        print("No new papers fetched this cycle. Keeping existing archive intact.")
        exit(0)

    # دمج بدون تكرار (بناءً على الرابط أو العنوان)
    seen_links = set()
    seen_titles = set()
    merged = []

    for p in new_papers + existing_papers:
        link_key = (p.get('link') or '').strip().lower().rstrip('/')
        title_key = re.sub(r'\W+', '', (p.get('title') or '').lower())
        if not title_key:
            continue
        if link_key in seen_links or title_key in seen_titles:
            continue
        if link_key:
            seen_links.add(link_key)
        seen_titles.add(title_key)
        merged.append(p)

    # ترتيب من الأحدث للأقدم
    merged.sort(key=lambda x: x.get('published', ''), reverse=True)

    # الحفاظ على حد أقصى مناسب لسرعة الموقع
    merged = merged[:MAX_ARCHIVE_SIZE]

    added_count = len(merged) - len(existing_papers)
    output = {
        'last_updated': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
        'total_papers': len(merged),
        'papers': merged
    }

    with open('papers.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Done! Added {max(0, added_count)} new papers. Total archive: {len(merged)} papers.")
        # تحديث جميع الإحصائيات وتاريخ آخر تحديث تلقائياً في index.html
    total = len(merged)
    last_updated = output['last_updated']
    
    prep_methods_list = {
        'Hydrothermal', 'Solvothermal', 'Sol-Gel', 'CVD', 'PVD', 'ALD',
        'Green Synthesis', 'Co-precipitation', 'Electrospinning', 'Ball Milling',
        'Laser Ablation', 'Sputtering', 'Electrodeposition', 'Microwave-assisted',
        'Sonochemical', 'Microemulsion', 'Thermal Decomposition', 'Pyrolysis',
        'Detonation Synthesis', 'Wet Chemical', 'Template-assisted', 'Photochemical'
    }
    prep_count = sum(1 for p in merged if any(m in prep_methods_list for m in p.get('methods', [])))
    
    method_freq = {}
    for p in merged:
        for m in p.get('methods', []):
            if m != 'Nanomaterials Synthesis':
                method_freq[m] = method_freq.get(m, 0) + 1
    
    if method_freq:
        top_m, top_c = max(method_freq.items(), key=lambda x: x[1])
        top_method_str = f"{top_m} ({top_c})"
    else:
        top_method_str = "-"

    if os.path.exists('index.html'):
        try:
            with open('index.html', 'r', encoding='utf-8') as f:
                html = f.read()

            html = re.sub(
                r'(<!-- TOTAL_PAPERS_START -->).*?(<!-- TOTAL_PAPERS_END -->)',
                rf'\g<1>{total}\g<2>',
                html,
                flags=re.DOTALL
            )
            html = re.sub(
                r'(<!-- PREP_PAPERS_START -->).*?(<!-- PREP_PAPERS_END -->)',
                rf'\g<1>{prep_count}\g<2>',
                html,
                flags=re.DOTALL
            )
            html = re.sub(
                r'(<!-- TOP_METHOD_START -->).*?(<!-- TOP_METHOD_END -->)',
                rf'\g<1>{top_method_str}\g<2>',
                html,
                flags=re.DOTALL
            )
            html = re.sub(
                r'(<!-- LAST_UPDATED_START -->).*?(<!-- LAST_UPDATED_END -->)',
                rf'\g<1>{last_updated}\g<2>',
                html,
                flags=re.DOTALL
            )

            with open('index.html', 'w', encoding='utf-8') as f:
                f.write(html)
            print(f"Updated index.html: total={total}, prep={prep_count}, top={top_method_str}")
        except Exception as e:
            print(f"Warning: could not update index.html ({e})")

if __name__ == '__main__':
    main()
