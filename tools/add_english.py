# -*- coding: utf-8 -*-
"""公開データに英訳を足す（日本語の原文はそのまま残し、横に *_en を置く）。
Adds English translations next to the Japanese originals in the published data. The Japanese text stays as it is and is authoritative.

使い方 / usage:  python3 -I tools/add_english.py <data dir>
- 訳は tools/i18n/en.json（日本語の原文 → 英訳）。書き出しのたびに機械で訳すのではなく、保存した訳を引くだけ。
  Translations are looked up in tools/i18n/en.json (made once and stored, not translated on the fly).
- 訳の無い日本語は英語欄を付けずに残し、件数と先頭を表示する（新しい記録が入ったら en.json に訳を足してから公開する）。
  Japanese strings with no stored translation are left without *_en and reported; add them to en.json before publishing.
- 文字列の値 k → k_en、文字列のリスト k → k_en（リスト）。各ファイルに translation（出どころの説明）を付ける。
- plants.csv と環境の CSV には *_en の列を足し、datapackage.json のスキーマにも足す。用語の対訳表 glossary.json と glossary.csv を書き出す。
"""
import csv, hashlib, io, json, os, re, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
EN = json.load(open(os.path.join(HERE, 'i18n', 'en.json'), encoding='utf-8'))
GLOSS = json.load(open(os.path.join(HERE, 'i18n', 'glossary.json'), encoding='utf-8'))
BASE_URL = 'https://yasukian.github.io/hitohachi-zukan/'
JP = re.compile(r'[\u3040-\u30ff\u3400-\u9fff]')
SKIP_KEYS = {'translation', 'path', 'url', 'date', 'taken_on', 'acquired', 'last', 'a', 'b', 'license', 'license_of_notes', 'origin'}
TRANSLATION = {
    'original_language': 'ja',
    'authoritative': 'ja',
    'fields': 'Every Japanese text field k has an English translation in k_en (a list for lists). / 日本語の欄 k の英訳は k_en。',
    'origin': 'ai_translated',
    'translator': 'Claude (Anthropic), translated once and stored; reviewed terms are in the glossary',
    'note': ('English text is a machine translation of the grower\'s Japanese records and texts. The Japanese original is '
             'authoritative; when in doubt, read it. Numbers, dates and measured values are not translated and are identical. '
             '英訳は AI による翻訳。原文（日本語）が正。数値・日付・実測値は訳していない。'),
    'glossary': BASE_URL + 'glossary.json',
}
missing = {}


# 書き出しのたびに変わる決まった形の文（出典の文、紹介文の定型部分「〇〇のひと鉢。…日が経つ。」）は規則で訳す
_CITE = re.compile(r'^寧樹庵『ひと鉢図鑑』\(You and the Plants and the CPS\), (\S+) 版, (\S+), (\S+)（数値 CC BY 4\.0／文章・写真 CC BY-SA 4\.0）$')
HEAD = {'Chy': 'Chysis', 'Cyc': 'Cycnodes', 'M': 'Meiracyllium', 'エピデンドラム': 'Epidendrum', 'オンシジウム': 'Oncidium',
        'カトレア': 'Cattleya', 'カトレアの仲間': 'Cattleya-alliance', 'シダ': 'fern', 'ジゴペタラム': 'Zygopetalum',
        'セロジネ': 'Coelogyne', 'デンドロキラム': 'Dendrochilum', 'デンドロビウム': 'Dendrobium', 'トルムニア': 'Tolumnia',
        'バルボフィラム': 'Bulbophyllum', 'バンダの仲間': 'Vanda-alliance', 'パフィオペディルム': 'Paphiopedilum', 'ホヤ': 'Hoya',
        'ミルトニア': 'Miltonia', 'リカステ': 'Lycaste', '和ラン': 'Japanese orchid', '多肉植物': 'succulent',
        '山野草': 'wild plant (sansōsō)', '松柏': 'conifer (shōhaku)', '洋ラン': 'tropical orchid', '胡蝶蘭': 'Phalaenopsis',
        '観葉植物': 'foliage plant', '野菜': 'vegetable', '雑木': 'deciduous tree (zōki)', '食虫植物': 'carnivorous plant'}
MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def _head(h):
    m = re.match(r'^(.*?)の(交配種|原種)$', h)
    if m and m.group(1) in HEAD:
        return f"A {HEAD[m.group(1)]} {'hybrid' if m.group(2) == '交配種' else 'species'} in a pot."
    if h in HEAD:
        g = HEAD[h]
        return f"{'An' if g[0].lower() in 'aeiou' else 'A'} {g} in a pot."
    return None


_SENT = [
    (re.compile(r'^(\d{4})年(\d+)月に迎え、(\d+)日が経つ$'), lambda m: f"Acquired in {MON[int(m.group(2)) - 1]} {m.group(1)}; {m.group(3)} days since."),
    (re.compile(r'^これまでに(\d+)件の世話と観察を記録した$'), lambda m: f"{m.group(1)} care and observation records so far."),
    (re.compile(r'^いま花を咲かせている$'), lambda m: 'Currently in bloom.'),
    (re.compile(r'^花芽やつぼみがあり、開花を待っている$'), lambda m: 'It has flower buds and is waiting to bloom.'),
    (re.compile(r'^ふるさとは(.+)$'), lambda m: f"Native to {EN[m.group(1)]}." if m.group(1) in EN else None),
]


# 科・属の欄（図鑑の F・G 列）: 「カエデ属（Acer）」「シノブ属（Davallia）　旧 Humata」
_GENUS = re.compile(r'^[^（）]+属（([A-Z][A-Za-z ×.\-]+)）(?:\u3000旧 ([A-Z][A-Za-z ×.\-]+))?$')
_LEAFT = re.compile(r'^葉温 ([\d.]+)℃（管理者の測定、時刻は報告の時刻、LED 点灯中）$')
_ROT = re.compile(r'^鉢を回転させ、葉温の最も高い点が (\d+)℃台に下がった（管理者の報告、時刻は報告の時刻。回転前は ([\d.]+)℃）$')
_EVERY = re.compile(r'^(\d+)回に1回$')


# 水苔の表面温度（放射温度計）の定型文: 値と測り方
_MOSS = re.compile(r'^水苔の表面温度 ([\d.]+)℃（(.+)）$')
MOSS_HOW = {
    '放射温度計 シンワ73014、放射率0.95、テーブルの上で水苔の真上 約30cm・葉のない所を1鉢1回、実測':
        'infrared thermometer Shinwa 73014, emissivity 0.95, on the table, about 30 cm straight above the sphagnum at a spot without leaves, once per pot, measured',
    '放射温度計 シンワ73014、放射率0.95、テーブルの上で、鉢の縁の目印の側・縁から1cm内側の水苔を真上 約10cmから1回、根・バルブ・葉を避ける、実測':
        'infrared thermometer Shinwa 73014, emissivity 0.95, on the table, the sphagnum 1 cm inside the rim on the marked side, from about 10 cm straight above, once, avoiding roots, pseudobulbs and leaves, measured',
    '放射温度計 シンワ73014、放射率0.95、水苔の真上10〜15cm・葉のない所を1点、実測':
        'infrared thermometer Shinwa 73014, emissivity 0.95, 10–15 cm straight above the sphagnum at one spot without leaves, measured',
}
# 開花の終わりを「みなし」で記帳した定型文（管理者 12/24 の決まり）
_BLOOM_END = re.compile(r'^花期終了（みなしの日付。実際に花が終わった日の記録はなく、最後の開花の確認 (\d{4}-\d\d-\d\d) から2週間後に花期終了とした扱い。管理者 12/24・の指示で一律に記帳）$')
_BLOOM_END2 = re.compile(r'^花期終了（みなしの日付。実際に花が終わった日の記録はなく、最後の記録「開花直前」(\d{4}-\d\d-\d\d) から2週間後に花期終了とした扱い。管理者 12/24・・の指示）$')
_BLOOM_END3 = re.compile(r'^花期終了（終了日不明。行の日付は管理者から連絡のあった日で、花が終わった日ではない。最後の開花の確認は (\d{4}-\d\d-\d\d)。管理者 12/24 の連絡）$')


def rule(s):
    m = _MOSS.match(s)
    if m and m.group(2) in MOSS_HOW:
        return f'Sphagnum surface temperature {m.group(1)} °C ({MOSS_HOW[m.group(2)]})'
    m = _BLOOM_END.match(s)
    if m:
        return (f'Flowering ended (assumed date: there is no record of the actual end; treated as ended 2 weeks after the last '
                f'confirmed flowering on {m.group(1)}. Recorded uniformly on the grower’s instruction of 12/24)')
    m = _BLOOM_END2.match(s)
    if m:
        return (f'Flowering ended (assumed date: there is no record of the actual end; treated as ended 2 weeks after the last '
                f'record, "about to flower", on {m.group(1)}. On the grower’s instruction of 12/24)')
    m = _BLOOM_END3.match(s)
    if m:
        return (f'Flowering ended (end date unknown. The row date is the day the grower reported it, not the day flowering ended. '
                f'Last confirmed flowering {m.group(1)}. Reported by the grower on 12/24)')
    m = _GENUS.match(s)
    if m:
        return f'Genus {m.group(1)}' + (f' (formerly {m.group(2)})' if m.group(2) else '')
    m = _LEAFT.match(s)
    if m:
        return f'Leaf temperature {m.group(1)} °C (measured by the grower; time is the time of the report; LED on)'
    m = _ROT.match(s)
    if m:
        return (f'Turned the pot; the hottest point on the leaves dropped to the {m.group(1)}s °C '
                f'(reported by the grower; time is the time of the report; {m.group(2)} °C before turning)')
    m = _EVERY.match(s)
    if m:
        return f'Once every {m.group(1)} times'
    m = _CITE.match(s)
    if m:
        return (f'Yasukian (寧樹庵), "Hitohachi Zukan" (You and the Plants and the CPS), {m.group(1)} edition, '
                f'{m.group(2)}, {m.group(3)} (numeric data CC BY 4.0 / texts and photos CC BY-SA 4.0)')
    if 'のひと鉢。' not in s:
        return None
    out = []
    for p in [p.strip() for p in s.split('。') if p.strip()]:
        r = _head(p[:-4]) if p.endswith('のひと鉢') else next((f(m) for rx, f in _SENT for m in [rx.match(p)] if m), None)
        if r is None:
            return None
        out.append(r)
    return ' '.join(out)


def tr(s):
    if not isinstance(s, str) or not JP.search(s):
        return None
    t = EN.get(s) or rule(s)
    if t is None:
        missing[s] = missing.get(s, 0) + 1
    return t


def walk(x):
    if isinstance(x, list):
        for y in x:
            walk(y)
        return
    if not isinstance(x, dict):
        return
    add = {}
    for k, v in list(x.items()):
        if k.endswith('_en') or k in SKIP_KEYS:
            continue
        if isinstance(v, str):
            t = tr(v)
            if t is not None:
                add[k + '_en'] = t
        elif isinstance(v, list) and v and all(isinstance(y, str) for y in v):
            ts = [tr(y) for y in v]
            if any(JP.search(y) for y in v) and all(t is not None or not JP.search(y) for t, y in zip(ts, v)):
                add[k + '_en'] = [t if t is not None else y for t, y in zip(ts, v)]
        else:
            walk(v)
    # 原文のすぐ後ろに英訳を置く（読みやすさのため）
    if add:
        items = list(x.items())
        x.clear()
        for k, v in items:
            x[k] = v
            if k + '_en' in add:
                x[k + '_en'] = add.pop(k + '_en')
        x.update(add)


def load(p):
    return json.load(open(p, encoding='utf-8'))


def dump(o, p):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


# 1) 各鉢の JSON と一覧
for p in sorted(glob.glob(os.path.join(OUT, 'plants', '*.json'))) + [p for p in (os.path.join(OUT, 'plants.json'), os.path.join(OUT, 'ended_plants.json')) if os.path.exists(p)]:
    o = load(p)
    walk(o)
    o['translation'] = TRANSLATION
    dump(o, p)


# 2) CSV に英語の列を足す
def add_cols(path, cols):
    raw = open(path, encoding='utf-8-sig').read()
    rows = list(csv.DictReader(io.StringIO(raw)))
    if not rows:
        return []
    head = list(rows[0].keys())
    new = []
    for c in cols:
        if c in head and c + '_en' not in head:
            head.insert(head.index(c) + 1, c + '_en')
            new.append(c)
    for r in rows:
        for c in new:
            t = tr(r[c])
            r[c + '_en'] = t if t is not None else ('' if JP.search(r[c] or '') else r[c])
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=head, lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    open(path, 'w', encoding='utf-8-sig').write(buf.getvalue())
    return new

CSV_TEXT = {'plants.csv': ['name', 'category', 'kind', 'family', 'genus', 'location', 'pot', 'substrate', 'purchase_source'],
            'ended_plants.csv': ['name', 'kind', 'summary', 'purchase_source'],
            'environment/reference_dli_weather.csv': ['weather_tokyo_jma']}
added = {}
for rel, cols in CSV_TEXT.items():
    if os.path.exists(os.path.join(OUT, rel)):
        added[rel] = add_cols(os.path.join(OUT, rel), cols)

# 3) 用語の対訳表
dump(GLOSS, os.path.join(OUT, 'glossary.json'))
buf = io.StringIO()
w = csv.writer(buf, lineterminator='\n')
w.writerow(['ja', 'en', 'note'])
for g in GLOSS['terms']:
    w.writerow([g['ja'], g['en'], g['note']])
open(os.path.join(OUT, 'glossary.csv'), 'w', encoding='utf-8-sig').write(buf.getvalue())

# 4) datapackage.json
dpp = os.path.join(OUT, 'datapackage.json')
dp = load(dpp)
for r in dp['resources']:
    cols = added.get(r.get('path'), [])
    flds = r.get('schema', {}).get('fields', [])
    for c in cols:
        i = next((n for n, f in enumerate(flds) if f['name'] == c), None)
        if i is None or any(f['name'] == c + '_en' for f in flds):
            continue
        flds.insert(i + 1, {'name': c + '_en', 'type': 'string',
                            'description': f'English translation of {c} (origin: ai_translated; the Japanese column {c} is authoritative)'})
if not any(r.get('name') == 'glossary' for r in dp['resources']):
    dp['resources'].append({
        'name': 'glossary', 'path': 'glossary.csv', 'format': 'csv', 'origin': 'ai_translated', 'licenses': [{'name': 'CC-BY-SA-4.0'}],
        'description': 'Japanese–English glossary of the specialist terms used in the translations / 英訳の専門用語の対訳表',
        'schema': {'fields': [{'name': 'ja', 'type': 'string'}, {'name': 'en', 'type': 'string'}, {'name': 'note', 'type': 'string'}]}})
walk(dp)
for r in dp['resources']:      # CSV を書き換えたので確かめ用のハッシュも計算し直す
    r['hash'] = 'sha256:' + hashlib.sha256(open(os.path.join(OUT, r['path']), 'rb').read()).hexdigest()
dp['languages'] = ['ja', 'en']
dp['translation'] = TRANSLATION
dump(dp, dpp)

n = sum(missing.values())
print(f'英訳を付けた: plants {len(glob.glob(os.path.join(OUT, "plants", "*.json")))} files; CSV columns {added}')
if missing:
    print(f'訳の無い日本語: {len(missing)} 種類 / {n} 箇所（英語欄なし）。tools/i18n/en.json に足してから公開する。先頭:')
    for s in list(missing)[:20]:
        print('  ', s[:80])
    if os.environ.get('MISSING_OUT'):
        dump(sorted(missing), os.environ['MISSING_OUT'])
    sys.exit(2 if os.environ.get('STRICT_EN') else 0)
