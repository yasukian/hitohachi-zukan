# -*- coding: utf-8 -*-
"""ひと鉢図鑑の data.json から、公開用の静的データ一式（試作）を書き出す。
使い方: SCRUB_RULES=<scrub_rules.json> python3 -I export_public.py <図鑑の data.json> <出力フォルダ>
- 写真はまだ書き出さない（顔・著作権・場所の点検が済んでから）。
- 自由記述の一部の語は、手元の scrub_rules.json に従って言い換える。
- 値ごとに出どころ（origin）を付ける: measured（計器の実測）/ observed（本人の観察・作業記録）
  / derived（実測からの計算値）/ ai_written（Claude が書いた文）。
"""
import json, csv, os, sys, hashlib, re, datetime

SRC, OUT = sys.argv[1], sys.argv[2]
d = json.load(open(SRC, encoding='utf-8'))
ASOF = d['asof']
TITLE = 'ひと鉢図鑑 Hitohachi Zukan — orchid & bonsai growing records'
AUTHOR = '寧樹庵 (Yasukian)'
LICENSE = 'CC-BY-4.0'            # 数値データ（本人 2026-12-08 決定）
LICENSE_TEXT = 'CC-BY-SA-4.0'    # 文章と写真
BASE_URL = "https://yasukian.github.io/hitohachi-zukan/"
DOI = '10.5281/zenodo.24967475'   # Zenodo の全版共通の DOI（Concept DOI）
CITE = f'寧樹庵『ひと鉢図鑑』(You and the Plants and the CPS), {ASOF} 版, {BASE_URL}, https://doi.org/{DOI}（数値 CC BY 4.0／文章・写真 CC BY-SA 4.0）'
DISCLAIMER = 'データの正確さには細心の注意を払っていますが、記録や集計に誤りが含まれている可能性があります。 We take great care to keep the data accurate, but the records and computed values may contain errors.'
CREDIT = {'source': CITE, 'author': AUTHOR, 'license_numeric_data': LICENSE, 'license_text_and_photos': LICENSE_TEXT, 'disclaimer': DISCLAIMER}

# 公開前の言い換え（[元の語, 置き換え] の並び）。中身はリポジトリに入れず、手元のファイルに置く。
_rules = os.environ.get('SCRUB_RULES')
if not _rules or not os.path.exists(_rules):
    sys.exit('SCRUB_RULES（言い換えの規則ファイル）を指定してください')
SCRUB = json.load(open(_rules, encoding='utf-8'))

# 時刻（時:分）は公開しない（本人 2026-12-10）。日付の直後なら時刻だけ、それ以外は「に」「ごろ」も一緒に消す。
_T_AFTER_DATE = re.compile(r'(?<=[0-9/])\s*(?<![0-9])[0-2]?[0-9]:[0-5][0-9](?![0-9])')
_T_OTHER = re.compile(r'\s*(?<![0-9:])[0-2]?[0-9]:[0-5][0-9](?![0-9])\s*(?:に|ごろ|頃)?\s*')
# 鉢の名前から外すもの（ご本人 12/12）: 個人の名前「（〇〇さん）」「（〇〇氏）」、野生採取と読める語と産地
_NAME_DROP = [re.compile(r'\s*（[^（）]*(?:さん|氏)）'), re.compile(r'\s*自然種\s*山取り(?:\s*\d{4}/\d{1,2})?'),
              re.compile(r'\s*野生種（[^（）]*）(?:\s*喜界島)?')]
def clean_name(s):
    if not isinstance(s, str): return s
    for r in _NAME_DROP: s = r.sub('', s)
    return s.strip()
PESTICIDE_NOTE = ('農薬・資材の名前が出てくる記録は、栽培者が使った事実の記録で、使い方を勧めるものではない。使うときは製品のラベルの適用と使用方法に従うこと。 '
                  'Records mentioning pesticides or other products only document what the grower did; they are not recommendations. Follow the product label when using any of them.')
PHOTO_NOTE = ('写真の背景のグレーシートは、ホワイトバランスを補正するための基準として意図的に写している。金属製の直尺（金尺）が写っている写真は、株の大きさの目安として置いたもの（写真の解像度によっては目盛りを読めないことがある）。写真は撮影情報（EXIF）を付けずに保存している。 '
              'The grey sheet in the background is placed on purpose as a reference for white-balance correction. A steel ruler, when present, is placed as a size reference (its scale may not be readable at the published resolution). Photos are saved without EXIF metadata.')

def scrub(s):
    if not isinstance(s, str): return s
    for a, b in SCRUB: s = s.replace(a, b)
    s = _T_AFTER_DATE.sub('', s)
    s = _T_OTHER.sub('', s)
    return s

# 花の記録の自動判定（図鑑の build2.py の fstate と同じ規則。12/08 に「花茎跡」「開花前…中に開花」を修正）
def fstate(t):
    if re.search(r'花期終了|花終|咲き終|花がら|落花|作落ち', t): return 'ended'
    if re.search(r'花茎かどうか不明|古い花茎を[^　]*除|(花茎|シース|花芽)跡|花芽の鞘か不明', t): return 'unclear'
    if re.search(r'確認できず|見当たらない|花芽なし|なし$|(花|花芽|蕾|つぼみ)は見えない', t): return 'none_seen'
    m = re.search(r'(\d+)輪中(\d+)輪', t)
    if m: return 'blooming' if int(m.group(2)) > 0 else 'bud_or_spike'
    if re.search(r'開花近し|間もなく', t): return 'bud_or_spike'
    if re.search(r'開花|満開|咲', t) and (not re.search(r'開花前|未開花|開花しなかった', t) or re.search(r'輪開花|開花中|中に開花', t)): return 'blooming'
    if re.search(r'花芽|蕾|つぼみ|シース|花茎|花房', t): return 'bud_or_spike'
    return 'unclear'

def deep(x):
    if isinstance(x, str): return scrub(x)
    if isinstance(x, list): return [deep(y) for y in x]
    if isinstance(x, dict): return {k: deep(v) for k, v in x.items()}
    return x

os.makedirs(OUT + '/plants', exist_ok=True)
os.makedirs(OUT + '/environment', exist_ok=True)
CAT = {k: v['name'] for k, v in d['G'].items()}
WCODE = {'0': None, '1': 'watered', '2': 'watered_with_fertilizer', '3': 'misted'}
asof = datetime.date.fromisoformat(ASOF)

# 購入元の記号: make_shop_codes.py が作る shop_codes.json（手元に置き、公開しない）を SHOP_CODES で渡す
SHOP = json.load(open(os.environ['SHOP_CODES'], encoding='utf-8'))['plants'] if os.environ.get('SHOP_CODES') else {}
PNOTE = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/purchase_note.json', encoding='utf-8'))['note']
# 写真: 点検を通った写真だけ（PHOTO_APPROVED の写真番号の一覧）。PHOTO_DIR に図鑑から取り出した 1枚ずつの JPEG を置く。
from PIL import Image
PHOTO_DIR = os.environ.get('PHOTO_DIR'); APPROVED = set()
if os.environ.get('PHOTO_APPROVED'):
    APPROVED = {int(x) for x in json.load(open(os.environ['PHOTO_APPROVED'], encoding='utf-8'))['approved']}
def photos_of(i):
    out = []; seq = {}
    for pid in i.get('ph', []):
        if pid not in APPROVED or not PHOTO_DIR: continue
        ts = d['P'][str(pid)][0]
        day = ts[:8]; seq[day] = seq.get(day, 0) + 1   # 撮影時刻は出さない: 日付＋その日の通し番号
        rel = f"photos/{i['n']}/{day}-{seq[day]:02d}.jpg"
        dst = f'{OUT}/{rel}'
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            im = Image.open(f'{PHOTO_DIR}/{pid}.jpg'); im.save(dst, 'JPEG', quality=88)   # 撮影データ（EXIF）を付けずに保存
        out.append({'path': rel, 'taken_on': f'{ts[:4]}-{ts[4:6]}-{ts[6:8]}',
                    'origin': 'photo', 'license': LICENSE_TEXT, 'main': pid == i.get('hero')})
    return out

def flowering(i):
    ev = [{'date': a, 'detected': fstate(b), 'note': b} for a, b in i.get('fl', [])]
    cur = None
    for e in ev:
        if (asof - datetime.date.fromisoformat(e['date'])).days <= 45 and e['detected'] != 'unclear':
            cur = {'state': e['detected'], 'as_of': e['date']}
    return {'origin': 'observed',
            'about': ('Notes from the grower that mention flowers, buds or flower stalks. "detected" is a keyword-based '
                      'classification of each note and can be wrong: read the note. A note being listed here does NOT mean the plant flowered. '
                      '花・つぼみ・花茎に触れた観察の記録。detected は文からの機械判定で、誤ることがある。'),
            'bloom_recorded': any(e['detected'] == 'blooming' for e in ev),
            'current_state_last_45_days': cur or {'state': 'no_recent_flower_note'},
            'events': ev}

rows = []
for i in d['I']:
    i = deep(i)
    n = i['n']
    # 灌水: 直近56日の日別コード
    wd = i.get('w', {}).get('d', '')
    watering = []
    wb = i.get('w', {}).get('b', '')   # 日ごとの数え方（build4.py）: i＝その鉢として記録、b＝まとめ記号から展開、r＝雨の日
    BASIS = {'i': 'individual', 'b': 'bulk', 'r': 'rain'}
    for k, c in enumerate(wd):
        if c != '0':
            day = (asof - datetime.timedelta(days=len(wd) - 1 - k)).isoformat()
            ev = {'date': day, 'action': WCODE.get(c, c)}
            if k < len(wb) and wb[k] in BASIS: ev['basis'] = BASIS[wb[k]]
            watering.append(ev)
    ev = i.get('ev')
    light = None
    if ev:
        d0 = datetime.date.fromisoformat(d['E']['d0'])
        light = {
            'origin': 'derived',
            'method': '照度計 DANOPLUS の実測から置き場ごとに日積算光量子量（DLI）を推定。rank A/B/C は根拠の確かさ',
            'unit': 'mol/m2/day',
            'daily': [{'date': (d0 + datetime.timedelta(days=k)).isoformat(), 'dli': v, 'rank': ev['r'][k]}
                      for k, v in enumerate(ev['v']) if v is not None],
            'total': ev.get('sum'), 'mean': ev.get('mean'),
        }
    plant = {
        'id': n,
        'name': clean_name(i['nm']),
        'scientific_name': clean_name(i.get('la')),
        'category': CAT.get(i['c'], i['c']),
        'kind': i.get('kl'), 'family': i.get('fam'), 'genus': i.get('gen'), 'origin_region': i.get('org'),
        'acquired': i.get('buy'),
        'location': i.get('loc'),
        'pot': i.get('pot'), 'substrate': i.get('soil'),
        'description': {'origin': 'ai_written', 'license': LICENSE_TEXT, 'text': i.get('intro'), 'trivia': i.get('tri')},
        'current_status': {'origin': 'observed', 'date': (i.get('now') or [None, None])[0], 'text': (i.get('now') or [None, None])[1]},
        'flowering': flowering(i),
        'history': {'origin': 'observed', 'license_of_notes': LICENSE_TEXT, 'note': PESTICIDE_NOTE, 'events': [{'date': a, 'type': b, 'note': c} for a, b, c in i.get('tl', [])]},
        'watering': {'origin': 'observed', 'window_days': len(wd), 'events': watering,
                     'note': json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/watering_note.json', encoding='utf-8'))['note'],
                     'count_30d': i.get('w', {}).get('n30'), 'mean_interval_days_30d': i.get('w', {}).get('iv'),
                     'last': i.get('w', {}).get('last')},
        'fertilizer': {'origin': 'observed', 'records': i.get('fz')},
        'pot_weight': {'origin': 'measured', 'unit': 'g', 'records': [{'date': a, 'grams': c, 'note': e} for a, b, c, e in i.get('wt', [])]} if i.get('wt') else None,
        'ppfd': {'origin': 'measured', 'date': i['ppfd'][0], 'umol_m2_s': i['ppfd'][1]} if i.get('ppfd') else None,
        'light': light,
        'purchase': {'origin': 'observed', 'source': SHOP.get(str(n)), 'note': PNOTE},
        'photos': photos_of(i),
        'photos_note': PHOTO_NOTE,
        'credit': CREDIT,
    }
    if not plant.get('photos'): plant.pop('photos_note', None)
    plant = {k: v for k, v in plant.items() if v not in (None, [], {})}
    json.dump(plant, open(f'{OUT}/plants/{n}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    rows.append({'id': n, 'name': clean_name(i['nm']), 'scientific_name': clean_name(i.get('la')) or '', 'category': CAT.get(i['c'], i['c']),
                 'kind': i.get('kl') or '', 'family': i.get('fam') or '', 'genus': i.get('gen') or '',
                 'acquired': i.get('buy') or '', 'location': i.get('loc') or '', 'pot': i.get('pot') or '',
                 'substrate': i.get('soil') or '', 'watering_count_30d': i.get('w', {}).get('n30', ''),
                 'mean_watering_interval_days': i.get('w', {}).get('iv', ''), 'last_watered': i.get('w', {}).get('last', ''), 'purchase_source': SHOP.get(str(n), '')})

PCOLS = list(rows[0].keys())
with open(OUT + '/plants.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, PCOLS); w.writeheader(); w.writerows(rows)
json.dump({'credit': CREDIT, 'as_of': ASOF, 'plants': rows}, open(OUT + '/plants.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 環境: 置き場ごとの日別温湿度（SwitchBot、実測の日別集計）＋ 基準DLI と東京の天気
E = d['E']; d0 = datetime.date.fromisoformat(E['d0'])
ECOLS = ['date', 't_min_c', 't_max_c', 't_mean_c', 'rh_min_pct', 'rh_max_pct', 'rh_mean_pct', 't_day_mean_c', 't_night_mean_c', 'full_day_coverage']
sites = []
for k, s in E['S'].items():
    fn = f'environment/site_{k}.csv'
    with open(OUT + '/' + fn, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(ECOLS)
        for j, r in enumerate(s['d']):
            if r: w.writerow([(d0 + datetime.timedelta(days=j)).isoformat()] + ['' if v is None else v for v in r])
    sites.append({'id': k, 'name': s['nm'], 'path': fn})
with open(OUT + '/environment/reference_dli_weather.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['date', 'reference_dli_mol_m2_day', 'rank', 'weather_tokyo_jma'])
    for j, v in enumerate(E['base']['v']):
        w.writerow([(d0 + datetime.timedelta(days=j)).isoformat(), v, E['base']['r'][j], E['base']['wx'][j]])

# datapackage.json（Frictionless Data Package v1）
def field(name, typ, desc, unit=None):
    f = {'name': name, 'type': typ, 'description': desc}
    if unit: f['unit'] = unit
    return f
env_fields = [field('date', 'date', '日付 (JST)'), field('t_min_c', 'number', '日最低気温', '°C'), field('t_max_c', 'number', '日最高気温', '°C'),
              field('t_mean_c', 'number', '日平均気温', '°C'), field('rh_min_pct', 'integer', '日最低湿度', '%'), field('rh_max_pct', 'integer', '日最高湿度', '%'),
              field('rh_mean_pct', 'integer', '日平均湿度', '%'), field('t_day_mean_c', 'number', '6〜18時の平均気温', '°C'),
              field('t_night_mean_c', 'number', '18〜6時の平均気温', '°C'), field('full_day_coverage', 'integer', '22時間以上記録がある日は1')]
resources = [
    {'name': 'plants', 'path': 'plants.csv', 'format': 'csv', 'origin': 'observed', 'licenses': [{'name': LICENSE}],
     'description': '個体の一覧 / list of plants (one row per pot)',
     'schema': {'fields': [field(c, 'string', c) for c in PCOLS]}},
    {'name': 'reference-dli-weather', 'path': 'environment/reference_dli_weather.csv', 'format': 'csv', 'origin': 'derived',
     'description': '基準の日DLI（DANOPLUS の実測から推定）と気象庁の東京の天気概況', 'licenses': [{'name': LICENSE}]},
]
for s in sites:
    resources.append({'name': 'environment-' + s['id'], 'path': s['path'], 'format': 'csv', 'origin': 'measured',
                      'description': f"{s['name']} の日別の気温・湿度（SwitchBot 温湿度計の記録を日ごとに集計） / daily temperature & humidity",
                      'instrument': 'SwitchBot 温湿度計', 'licenses': [{'name': LICENSE}], 'schema': {'fields': env_fields}})
pkg = {
    'name': 'hitohachi-zukan', 'id': f'https://doi.org/{DOI}', 'title': TITLE, 'version': ASOF,
    'description': ('東京の個人宅で育てているラン・盆栽約500鉢の実測・実記録データ。灌水・施肥・植替え・開花の記録、置き場ごとの温湿度、推定DLI。'
                    ' Real-world records (not AI-generated) of ~500 potted orchids and bonsai grown at a home in Tokyo: watering, fertilizer, repotting, flowering, '
                    'daily temperature/humidity per location and estimated daily light integral. Introductory texts marked ai_written were written by Claude. ' + DISCLAIMER + ' ' + PESTICIDE_NOTE + ' ' + PHOTO_NOTE),
    'licenses': [{'name': LICENSE, 'path': 'https://creativecommons.org/licenses/by/4.0/', 'title': 'Creative Commons Attribution 4.0 (numeric data / 数値データ)'},
                 {'name': LICENSE_TEXT, 'path': 'https://creativecommons.org/licenses/by-sa/4.0/', 'title': 'Creative Commons Attribution-ShareAlike 4.0 (texts and photos / 文章・写真)'}],
    'disclaimer': DISCLAIMER,
    'contributors': [{'title': AUTHOR, 'role': 'author'}],
    'keywords': ['orchid', 'bonsai', 'cyber-physical system', 'plant cultivation', 'watering', 'DLI', 'temperature', 'humidity', 'ラン', '盆栽'],
    'created': ASOF,
    'citation': CITE,
    'provenance': {
        'origin_values': {'measured': '計器の実測', 'observed': '本人の観察・作業の記録', 'derived': '実測からの計算値', 'ai_written': 'Claude が書いた文'},
        'instruments': ['SwitchBot 温湿度計（置き場ごと）', 'DANOPLUS 照度計（DLI 推定の元）', '電子はかり（鉢の重さ）'],
        'weather': '気象庁 東京の天気概況',
        'process': '記録Excel（正本）→ 図鑑の作り直しの道具（build2.py・env.py）→ 本スクリプトで公開用に書き出し',
    },
    'resources': resources,
}
# 各ファイルの指紋
for r in pkg['resources']:
    r['hash'] = 'sha256:' + hashlib.sha256(open(OUT + '/' + r['path'], 'rb').read()).hexdigest()
json.dump(pkg, open(OUT + '/datapackage.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

open(OUT + '/CITATION.cff', 'w', encoding='utf-8').write(f"""cff-version: 1.2.0
message: "このデータを使うときは、次のとおり出典を示してください / Please cite as below."
title: "{TITLE}"
authors:
  - name: "{AUTHOR}"
version: "{ASOF}"
date-released: "{ASOF}"
license: [{LICENSE}, {LICENSE_TEXT}]
url: "{BASE_URL}"
doi: "{DOI}"
type: dataset
keywords: [orchid, bonsai, cyber-physical system, watering, DLI]
""")

open(OUT + '/llms.txt', 'w', encoding='utf-8').write(f"""# {TITLE}

> Real-world, hand-recorded and instrument-measured data (not AI-generated) on ~500 potted orchids and bonsai grown at a home in Tokyo, Japan.
> 東京の個人宅で育てているラン・盆栽の実測・実記録データ。出典を示せば自由に使えます（数値 {LICENSE}、文章・写真 {LICENSE_TEXT}）。

Cite as: {CITE}

Note: {DISCLAIMER}

Note: {PESTICIDE_NOTE}
Photos: {PHOTO_NOTE}

Every value carries an `origin`: measured (instrument), observed (grower's own record), derived (computed from measurements), ai_written (texts written by Claude). Do not present ai_written texts as measurements.

## Data
- [plants.csv / plants.json](plants.csv): one row per pot
- plants/{{id}}.json: full record of one pot (history, watering, fertilizer, light)
- environment/site_*.csv: daily temperature & humidity per location (SwitchBot)
- environment/reference_dli_weather.csv: reference DLI and Tokyo weather
- [datapackage.json](datapackage.json): schema, units, license, provenance (Frictionless Data Package)
""")

open(OUT + '/robots.txt', 'w').write('User-agent: *\nAllow: /\n')
print(len(rows), 'plants;', len(sites), 'sites')

# index.html（人向けの入口＋schema.org Dataset の JSON-LD）
ld = {
    '@context': 'https://schema.org', '@type': 'Dataset', 'name': TITLE, 'description': pkg['description'],
    'url': BASE_URL, 'identifier': f'https://doi.org/{DOI}', 'sameAs': f'https://doi.org/{DOI}', 'version': ASOF, 'license': 'https://creativecommons.org/licenses/by/4.0/',
    'creator': {'@type': 'Person', 'name': AUTHOR}, 'keywords': pkg['keywords'],
    'isAccessibleForFree': True, 'spatialCoverage': 'Tokyo, Japan',
    'measurementTechnique': ['SwitchBot 温湿度計による気温・湿度の記録', 'DANOPLUS 照度計の実測からのDLI推定', '栽培者による灌水・作業・観察の記録'],
    'variableMeasured': ['air temperature (°C)', 'relative humidity (%)', 'daily light integral (mol/m2/day)', 'watering events', 'pot weight (g)'],
    'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': BASE_URL + 'plants.csv'},
                     {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': BASE_URL + 'datapackage.json'}],
    'citation': CITE,
}
import html as _h
open(OUT + '/index.html', 'w', encoding='utf-8').write(f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_h.escape(TITLE)}</title>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>body{{font-family:system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;line-height:1.7;color:#222}}code{{background:#f3f3f3;padding:0 .3em}}</style></head>
<body><h1>ひと鉢図鑑 データ</h1>
<p>東京の個人宅で育てているラン・盆栽 約{len(rows)}鉢の<strong>実測・実記録データ</strong>です（AIの自動生成ではありません。紹介文だけは Claude が書いたもので、<code>ai_written</code> と印を付けています）。</p>
<p>{_h.escape(PESTICIDE_NOTE.split(' Records')[0])}</p>
<p>{_h.escape(PHOTO_NOTE.split(' The grey')[0])}</p>
<p>データの正確さには細心の注意を払っていますが、記録や集計に誤りが含まれている可能性があります。<br>We take great care to keep the data accurate, but the records and computed values may contain errors.</p>
<p>Real-world records (not AI-generated) of potted orchids and bonsai grown in Tokyo. Every value carries an <code>origin</code>: measured / observed / derived / ai_written.</p>
<h2>使い方 / Use</h2><ul>
<li><a href="plants.csv">plants.csv</a>・<a href="plants.json">plants.json</a> — 個体の一覧</li>
<li><code>plants/&lt;id&gt;.json</code> — 1鉢の記録（例: <a href="plants/259.json">259</a>）</li>
<li><code>environment/</code> — 置き場ごとの日別の気温・湿度、基準DLIと東京の天気</li>
<li><a href="datapackage.json">datapackage.json</a> — 列の意味・単位・ライセンス・来歴</li>
<li><a href="llms.txt">llms.txt</a> — AI 向けの案内 / guide for AI agents</li></ul>
<h2>出典 / Cite</h2><p>{_h.escape(CITE)}</p>
<p>ライセンス: 数値データは <a href="https://creativecommons.org/licenses/by/4.0/deed.ja">CC BY 4.0</a>、文章（紹介文・生育記録の文）と写真は <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.ja">CC BY-SA 4.0</a>（版 {ASOF}）</p>
</body></html>
""")
