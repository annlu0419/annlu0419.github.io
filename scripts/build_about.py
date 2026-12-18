"""Generate the About page from its maintained records, without network access."""
import json
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
GROUPS = [
    ('experience', '學經歷', ['employment', 'education']),
    ('services', '學術與校務服務', ['academic-service', 'department-service']),
    ('projects', '研究與合作', ['research-projects', 'industry-projects', 'ministry-projects', 'university-projects', 'supported-projects', 'patents']),
    ('activities', '學術活動', ['workshop-chairs', 'program-chair', 'program-member', 'advisory-chair', 'session-chair', 'invited-speaker', 'tutorial-speaker', 'editorial-board', 'guest-editor', 'session-organizer', 'journal-review', 'conference-review', 'conference-attendance']),
    ('honors', '榮譽與獎勵', ['academic-honors', 'university-awards']),
    ('engagement', '指導與專業參與', ['student-exhibitions', 'directorships', 'memberships', 'certifications']),
]

def text(value):
    return escape(str(value), quote=True)

def url(value):
    if not value.startswith(('https://', 'http://', '#')):
        raise ValueError('Unsupported About page link')
    return text(quote(value, safe=':/?=&%#(),;+-'))

def ordered(section):
    if section.get('sort_mode') == 'source-desc':
        return list(reversed(section['items']))
    indexed = enumerate(section['items'])
    return [item for _, item in sorted(indexed, key=lambda pair: (tuple(pair[1].get('sort_date', [0,0,0])), pair[0]), reverse=True)]

def render_record(item, section):
    year = item.get('sort_date', [0])[0]
    attrs = f'id="{text(item["id"])}" class="about-record'
    if section['kind'] == 'list':
        attrs += ' about-list-record"'
        year_tag = f'<span class="record-year">{year}</span>' if year else '<span class="record-dot" aria-hidden="true"></span>'
        links = ''.join(f' <a href="{url(link["url"])}">{text(link["label"] or link["url"])}</a>' for link in item.get('links', []))
        return f'<li {attrs}>{year_tag}<p class="record-text">{text(item["text"])}{links}</p></li>'
    attrs += ' about-data-record"'
    values, headers = item['values'], section['headers']
    title_col = 0 if section['id'] == 'education' else 1
    skip = {title_col}
    if title_col == 1:
        skip.add(0)  # Historical row numbers are not publication identifiers.
    badge = ''
    if section['id'] == 'education':
        badge = f'<span class="degree-badge">{text(values[2])}</span>'
        skip.add(2)
    fields = []
    for index, (label, value) in enumerate(zip(headers, values)):
        if index in skip or not value or value == label:
            continue
        if label == '經費總額' and value.isdigit():
            value = f'{int(value):,}'
        fields.append(f'<div><dt>{text(label)}</dt><dd>{text(value)}</dd></div>')
    return f'<li {attrs}><div class="data-record-heading"><h4>{text(values[title_col])}</h4>{badge}</div><dl class="record-fields">{"".join(fields)}</dl></li>'

def render_collection(section):
    items = ordered(section)
    primary = items[:3]
    remaining = items[3:]
    style = 'data-records' if section['kind'] == 'fields' else 'text-records'
    listing = lambda records: '<ol class="record-list ' + style + '">' + '\n'.join(render_record(i, section) for i in records) + '</ol>'
    body = listing(primary)
    if remaining:
        body += f'<details class="more-records"><summary>更多紀錄 <span>{len(remaining)}</span><span class="disclosure-icon" aria-hidden="true">＋</span></summary>{listing(remaining)}</details>'
    return f'<article class="about-collection" id="{text(section["id"])}"><div class="collection-heading"><h3>{text(section["title"])}</h3></div>{body}</article>'

def build():
    payload = json.loads((ROOT / 'data/about.json').read_text())
    sections = {s['id']: s for s in payload['sections']}
    assigned = [sid for _, _, children in GROUPS for sid in children]
    assert len(assigned) == len(set(assigned)) and set(assigned) == set(sections)
    records = [item for s in sections.values() for item in s['items']]
    assert len({item['id'] for item in records}) == len(records)
    nav = ''.join(f'<a href="#group-{key}"><span class="nav-index">{i:02d}</span>{text(label)}</a>' for i, (key, label, _) in enumerate(GROUPS, 1))
    groups = []
    for key, title, children in GROUPS:
        content = '\n'.join(render_collection(sections[sid]) for sid in children)
        groups.append(f'<section class="about-group" id="group-{key}" data-group="{key}" aria-labelledby="heading-{key}"><div class="group-heading"><h2 id="heading-{key}">{text(title)}</h2></div><div class="about-collections">{content}</div></section>')
    # Recent cards link to existing records; the complete record is rendered once below.
    candidates = [(item, s) for s in sections.values() for item in s['items'] if item['sort_date'][0] > 0]
    candidates.sort(key=lambda pair: tuple(pair[0]['sort_date']), reverse=True)
    recent = []
    for item, section in candidates[:3]:
        description = item.get('text') or item['values'][1]
        recent.append(f'<a class="recent-card" href="#{text(item["id"])}"><div class="recent-meta"><span>{text(section["title"])}</span><time>{item["sort_date"][0]}</time></div><p>{text(description)}</p><span class="recent-arrow" aria-hidden="true">↗</span></a>')
    output = '''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>關於我 - Tzu-Chuen Lu</title>
    <meta name="description" content="呂慈純 Tzu-Chuen Lu 的學經歷、學術服務、研究計畫、學術活動與獲獎紀錄。">
    <link rel="stylesheet" href="css/style.css">
    <link rel="stylesheet" href="css/about.css">
    <script src="js/about.js" defer></script>
</head>
<body class="about-view">
<header id="header"><div>
    <a href="index.html" id="logo"><img src="images/farm.png" alt="首頁" width="120"></a>
    <nav aria-label="主導覽"><ul>
        <li><a href="index.html">首頁</a></li>
        <li><a href="blog.html">學生</a></li>
        <li class="selected"><a href="about.html" aria-current="page">關於我</a></li>
        <li><a href="contact.html">論文著作</a></li>
        <li><a href="course.html">課程資料</a></li>
    </ul></nav>
</div></header>
<main id="body" class="about-page">
    <section class="about-hero" aria-labelledby="about-title">
        <div class="hero-copy"><p class="about-eyebrow">ABOUT</p><h1 id="about-title">NAME<span>ENGLISH_NAME</span></h1>
        <div class="hero-links"><a href="https://orcid.org/{{ORCID}}">ORCID <span>{{ORCID}}</span> ↗</a><a href="contact.html">論文著作 ↗</a></div></div>
        <img class="profile-photo" src="images/me.jpg" alt="呂慈純" width="180" height="180">
    </section>
    <section class="recent-section" id="recent-updates" aria-labelledby="recent-title"><div class="section-label"><h2 id="recent-title">近期紀錄</h2></div><div class="recent-grid">RECENT</div></section>
    <div class="about-tools" hidden><label class="about-search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"></circle><path d="m16 16 4.5 4.5"></path></svg><span class="sr-only">搜尋關於我頁面</span><input id="about-search" type="search" placeholder="搜尋經歷、計畫、學術服務…" autocomplete="off"></label><button type="button" id="expand-records" aria-expanded="false">展開全部</button></div>
    <p id="search-status" class="search-status" role="status" aria-live="polite"></p>
    <div class="about-layout"><aside class="about-sidebar"><nav class="about-navigation" aria-label="關於我分類">NAVIGATION</nav></aside><div class="about-content">GROUPS</div></div>
</main>
<footer id="footer"><div><p>&#169; NCUT</p><a href="#about-title">回頁首 ↑</a></div></footer>
</body>
</html>
'''
    replacements = {'NAME': text(payload['name']), 'ENGLISH_NAME': text(payload['name_en']), '{{ORCID}}': text(payload['orcid']), 'RECENT': ''.join(recent), 'NAVIGATION': nav, 'GROUPS': '\n'.join(groups)}
    # Replace longer names first so the NAME marker cannot alter ENGLISH_NAME.
    for marker in sorted(replacements, key=len, reverse=True):
        output = output.replace(marker, replacements[marker])
    (ROOT / 'about.html').write_text(output, encoding='utf-8')
    print(f'Generated about.html: {len(sections)} collections, {len(records)} records.')

if __name__ == '__main__':
    build()
