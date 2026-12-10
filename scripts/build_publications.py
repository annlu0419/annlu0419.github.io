"""Build the static bibliography and its counts from the same offline data."""
import json
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = [
    ('international-journal', 'International Journal', '國際期刊'),
    ('book-chapter', 'Book Chapter', '專書論文'),
    ('international-conference', 'International Conference', '國際會議'),
    ('local-journal', 'Local Journal', '國內期刊'),
    ('local-conference', 'Local Conference', '國內會議'),
    ('book', 'Book', '書籍'),
]

def text(value):
    return escape(str(value), quote=True)

def link(url, label):
    if not url.startswith(('https://', 'http://')):
        raise ValueError('Unsupported bibliography URL')
    return f'<a href="{text(quote(url, safe=":/?=&%#(),;+-"))}">{text(label)}</a>'

def number(value):
    return f'{value:.3f}'.rstrip('0').rstrip('.')

def rank_label(best):
    return f"{best['rank']}/{best['total']} = {best['rank'] / best['total'] * 100:.2f}%"

def render_metrics(record, database):
    key = record.get('journal')
    if not key:
        return ''
    journal = database['journals'][key]
    metrics = database['metrics'].get(f"{key}:{record['year']}", {})
    year = record['year']
    issns = ', '.join(journal['issn'])
    jcr, sjr = metrics.get('jcr'), metrics.get('sjr')
    summary = '期刊資訊'
    if issns:
        summary += f' · ISSN: {issns}'
    if jcr:
        summary += f" · {year} JIF: {number(jcr['value'])}"
    if sjr:
        summary += f" · {year} SJR: {number(sjr['value'])}"
    rows = [f'<div><dt>ISSN / eISSN</dt><dd>{text(issns)}</dd></div>'] if issns else []
    if jcr:
        index = f"{jcr['index']}; " if jcr.get('index') else ''
        value = f"{index}Impact Factor: {number(jcr['value'])}"
        best = jcr.get('best')
        if best:
            value += f"; Best Category: {best['category']}; Rank: {rank_label(best)}"
            if best.get('quartile'):
                value += '; ' + best['quartile']
        rows.append(f'<div><dt>{link(jcr["source"], f"JCR {year}")}</dt><dd>{text(value)}</dd></div>')
    if sjr:
        best = sjr['best']
        value = f"SJR: {number(sjr['value'])}; Best Category: {best['category']}; Rank: {rank_label(best)}"
        rows.append(f'<div><dt>{link(sjr["source"], f"SCImago {year}")}</dt><dd>{text(value)}</dd></div>')
    if not rows:
        return ''
    return f'<details class="journal-metadata"><summary>{text(summary)}</summary><dl>{"".join(rows)}</dl></details>'

def render_record(record, database):
    authors = text(record.get('authors', ''))
    year = text(record['year']) if record.get('year') else '年份待查'
    title = text(record['title'])
    prefix = f'{authors} ({year}). ' if authors else f'({year}). '
    citation = f'{prefix}<span class="publication-title">“{title}.”</span> {text(record["details"])}.'
    if record.get('doi'):
        citation += ' ' + link('https://doi.org/' + record['doi'], 'DOI: ' + record['doi'])
    if record['id'] == 'international-conference-55':
        citation += ' ' + link('https://cyber-conf.com/taiis2026/', '會議網站')
    return f'<li id="{text(record["id"])}" class="publication-item"><p class="publication-citation">{citation}</p>{render_metrics(record, database)}</li>'

def build():
    payload = json.loads((ROOT / 'data/publications.json').read_text())
    database = json.loads((ROOT / 'data/journal-metrics.json').read_text())
    records = payload['records']
    ids = [record['id'] for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate publication ID')
    known = {c[0] for c in CATEGORIES} | {'pending'}
    if any(record['category'] not in known for record in records):
        raise ValueError('Unknown publication category')
    dois = [record['doi'].lower() for record in records if record.get('doi') and record['category'] != 'pending']
    if len(dois) != len(set(dois)):
        raise ValueError('Duplicate DOI in counted records')
    counts = Counter(record['category'] for record in records)
    journal_count = counts['international-journal'] + counts['local-journal']
    conference_count = counts['international-conference'] + counts['local-conference']
    total = sum(counts[k] for k, _, _ in CATEGORIES)
    stats = [('期刊論文', journal_count), ('會議論文', conference_count), ('專書論文', counts['book-chapter']), ('書籍', counts['book']), ('合計', total)]
    cards = ''.join(f'<div class="stat-card"><dt>{label}</dt><dd>{value}</dd></div>' for label, value in stats)
    navigation = ''.join(f'<a href="#{key}">{zh} <span>{counts[key]}</span></a>' for key, _, zh in CATEGORIES)
    sections = []
    for key, label, zh in CATEGORIES:
        selected = sorted((r for r in records if r['category'] == key), key=lambda r: -(r.get('year') or 0))
        body = '\n'.join(render_record(r, database) for r in selected)
        unit = '本' if key == 'book' else '篇'
        sections.append(f'<section class="publication-section" id="{key}" aria-labelledby="{key}-heading"><h2 id="{key}-heading">{label}: <span>{zh} · {len(selected)} {unit}</span></h2><ol class="publication-list">\n{body}\n</ol></section>')
    pending = [r for r in records if r['category'] == 'pending']
    if pending:
        sections.append(f'<section class="publication-section pending-section" id="pending"><h2>其他紀錄 <span>{len(pending)} 筆</span></h2><ol class="publication-list">' + '\n'.join(render_record(r, database) for r in pending) + '</ol></section>')
    output = '''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>論文著作 - Tzu-Chuen Lu</title>
    <meta name="description" content="呂慈純 Tzu-Chuen Lu 的期刊論文、會議論文、專書論文與書籍，附篇數統計及期刊指標。">
    <link rel="stylesheet" href="css/style.css">
    <link rel="stylesheet" href="css/publications.css">
</head>
<body>
<header id="header"><div>
    <a href="index.html" id="logo"><img src="images/farm.png" alt="首頁" width="150"></a>
    <nav aria-label="主導覽"><ul>
        <li><a href="index.html">首頁</a></li>
        <li><a href="blog.html">學生</a></li>
        <li><a href="about.html">關於我</a></li>
        <li class="selected"><a href="contact.html" aria-current="page">論文著作</a></li>
        <li><a href="course.html">課程資料</a></li>
    </ul></nav>
</div></header>
<main id="body" class="contact publications-page">
<div class="publications-intro">
    <h1>Publication List <span>論文著作</span></h1>
    <p>呂慈純 Tzu-Chuen Lu · 更新日期：UPDATED</p>
    <dl class="publication-statistics" aria-label="著作篇數統計">CARDS</dl>
    <nav class="publication-navigation" aria-label="著作分類">NAVIGATION</nav>
</div>
SECTIONS
</main>
<footer id="footer"><div><p>&#169; NCUT</p></div></footer>
</body>
</html>
'''
    values = {'UPDATED': text(payload['updated']), 'CARDS': cards, 'NAVIGATION': navigation, 'SECTIONS': '\n'.join(sections)}
    for marker, value in values.items():
        output = output.replace(marker, value)
    (ROOT / 'contact.html').write_text(output, encoding='utf-8')
    print(f'Generated contact.html: {total} counted publications; {len(pending)} pending.')

if __name__ == '__main__':
    build()
