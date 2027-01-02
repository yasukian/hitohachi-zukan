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
# 途中で切った文の末尾に残る時刻のかけら（例「12/25 23…」）も消す（12/28）
_T_TRUNC = re.compile(r'(\d{1,2}/\d{1,2})\s+[0-2]?[0-9](?::[0-5]?[0-9]?)?…')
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
PHOTO_NOTE = ('写真の背景のグレーシートは、ホワイトバランスを補正するための基準として意図的に写している。金属製の直尺（金尺）が写っている写真は、株の大きさの目安として置いたもの（写真の解像度によっては目盛りを読めないことがある）。写真は撮影情報（EXIF。撮影の時刻や位置を含む）を付けずに保存している。人の顔・住所・個人の名前・鉢の置き場の棚の番号は写真に出さず、室内で家の中がはっきり写る写真は原則として外している。迎えた日の写真には、値札や店の札が、店の名前や連絡先とともに写っていることがある。 '
              'The grey sheet in the background is placed on purpose as a reference for white-balance correction. A steel ruler, when present, is placed as a size reference (its scale may not be readable at the published resolution). Photos are saved without EXIF metadata (including the time and place of shooting). Faces, addresses, personal names and the shelf numbers of pot locations are not shown, and indoor photos that clearly show the inside of the house are, as a rule, left out. Photos taken when a plant arrived may show price tags or shop labels with the shop\'s name and contact details.')

# 写真の整理番号に撮影時刻が入っているもの（例「#棚02612152240」＝末尾10桁が年月日時分）は日付だけにする（12/18）
_PHOTO_CODE = re.compile(r'（#[^（）\s]*?\d{2}(\d{2})(\d{2})\d{4}）')
def scrub(s):
    if not isinstance(s, str): return s
    for a, b in SCRUB: s = s.replace(a, b)
    s = _PHOTO_CODE.sub(lambda m: f'（{int(m.group(1))}/{int(m.group(2))} 撮影）', s)
    s = _T_TRUNC.sub(r'\1…', s)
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

# 光の表示（2026-12-28、図鑑 seq 70 から）
E30 = d['E'].get('w', 30)
LX = {'g': 'no_lighting_log', 'c': 'under_winter_cover_not_measured', 'p': 'partial_day', 'o': 'other'}
LIGHT_NOTE = ('直近30日の積算光量（mol/m²）が主の値。値のない日は推定で埋めず、合計・平均・最小・最大に入れない（days_not_counted がその内訳: '
              'no_lighting_log＝点灯の記録が欠けた日、under_winter_cover_not_measured＝冬の不織布の中で未実測、partial_day＝一日の一部しか分からない日）。'
              '積算は届いた光の量で、植物が使えた量とは限らない。')
PPS = {'now': 'current_location', 'moved': 'before_move', 'old': 'before_lighting_change', 'place': 'location_value'}
PPS_NOTE = ('current_location＝今の場所でその鉢を測った値、before_move＝移動する前の場所の値（移動後はまだ測っていない）、'
            'before_lighting_change＝棚の LED や目盛を変える前の値、location_value＝その鉢が今いる升の値。')
PPM = {'水平': '水平（計器の受光面を水平にし、葉の平均の高さで測る）'}

# うまくいかなかったこと（失敗例も、よい話と同じように扱う。管理者 12/25 23:27）
LES_ABOUT = ('記録と育て主の話をもとに Claude がまとめた。facts＝記録と観察で言えること、guess＝育て主の推察（確かめた事実ではない）、'
             'unknown＝未確認のこと、did＝したこと・これからすること。原因が記録にないときは「分からない」とし、Claude の推測は足していない。')
# 上限で頭打ちにした30日積算（参考値。管理者 12/28 00:50 の決定、図鑑 seq71 の ev.l30 の cap・ov・lim）
LIM_BASIS = {'L': 'range_from_growing_guides_limit_set_by_claude', 'E': 'range_and_limit_estimated_by_claude',
             'S': 'outdoor_summer_leaf_burn_guide_set_by_claude', '-': 'no_category'}
LIM_BASIS_NOTE = ('range_from_growing_guides_limit_set_by_claude＝適した範囲は栽培資料（First Rays ほか）、上限は Claude の設定。'
                  'range_and_limit_estimated_by_claude＝範囲も上限も Claude の推定。'
                  'outdoor_summer_leaf_burn_guide_set_by_claude＝屋外の夏の葉焼けを避ける目安（Claude の設定。冬に合うかは未確認）。'
                  'no_category＝区分がない・休眠の種類で上限を置いていない。no_limit_set＝この種類にはまだ上限を決めていない。上限の数字を載せた文献は見つかっていない。')
CAP_NOTE = ('参考値。日ごとの DLI を上限で切ってから30日分を足した値（丸める前の値で計算）。値のない日と一部だけの日は入れない（日数は days_with_value）。'
            '上限と等しい日は超えた日に数えない。上限は葉の傷みを避けるための線で、光合成が頭打ちになる点ではないので、'
            '「実効値」ではない。主の値は total_mol_m2（届いた光の実測にもとづく積算）。上限のない鉢は limit_mol_m2_day・total_capped_mol_m2・days_over_limit を null にしている（0 ではない）。')


# 積算のもとにした PPFD（図鑑 seq72 の ev.l30 の bs・old・nx）。室内は一度測った値を次に測るまで使い続けるので、毎日の実測ではない
BS_SRC = {'o': 'this_pot', 'p': 'location_value', 'x': 'other_pot_same_position', 'm': 'shelf_average'}
BASIS_NOTE = ('室内の積算光量は、一度測った PPFD（PAR メーター、水平）を次に測るまで毎日使い続けた計算で、毎日の実測ではない。values は使った値・測った日・使った日数（新しい日に使った順）。'
              'source: this_pot＝この鉢の値、location_value＝置き場所の値、other_pot_same_position＝同じ位置の別の鉢の値、shelf_average＝棚の平均（測った日なし）。hanging＝吊りの位置の値。'
              'days_old_or_hanging＝測って14日以上たった値か、吊りの位置の1点の値を使った日の数。これが値のある日の半分を超える鉢は mostly_estimate_from_earlier_measurement を true にした（14日と半分は Claude が置いた線）。'
              'remeasured_later＝同じ場所で後から測り直した値。限界: 11/24 の照明の目盛は不明。吊りの鉢は照明との距離の記録がない。同じ場所で測り直した比（後÷前）は、棚置き36組で中央 1.05（0.51〜2.43）、吊り7組で中央 0.76（0.35〜1.14）。'
              '上限を超えた日数と頭打ちの積算も同じ PPFD から出ているので、同じ限界がある。')


def basis_of(l30):
    bs = l30.get('bs')
    if not bs:
        return None
    nd, old = l30.get('nd') or 0, l30.get('old') or 0
    nx = l30.get('nx')
    return {
        'origin': 'derived',
        'values': [{'umol_m2_s': b[0], 'measured_on': b[1] or None, 'days_used': b[2],
                    'source': BS_SRC.get(b[3], b[3]), 'hanging': bool(b[4])} for b in bs],
        'days_old_or_hanging': old,
        'mostly_estimate_from_earlier_measurement': old * 2 > nd,
        'remeasured_later': {'umol_m2_s': nx[0], 'measured_on': nx[1]} if nx else None,
        'note': BASIS_NOTE,
    }


MIST_NOTE = ('葉水（霧吹きで葉にかけた水）の鉢ごとの記録。灌水には数えず、events・count_30d・mean_interval_days_30d には入らない。'
             '記録は 2026-12-28 から（葉水を始めたのが最近のため、それより前は載せない）。記録がない日は、かけていないとは限らない（leaf_misting がない鉢も同じ）。'
             'その日の記録が途中の日（書き出しの日）は回数が後で増えることがある。')


# 葉水の記録は 2026-12-28 から（管理者 12/28 12:48「始めたのはここ2、3日、それ以前の記録は必要ない、今日からで大丈夫」）
MIST_FROM = '2026-12-28'


def misting_of(hm, n=None):
    if hm:
        r = [x for x in hm.get('r', []) if x[0] >= MIST_FROM]
        if len(r) != len(hm.get('r', [])):
            hm = {'r': r, 'n': sum(b for _, b in r), 'n30': sum(b for _, b in r), 'last': max((a for a, _ in r), default=None)}
    if not hm or not hm.get('r'):
        return None
    return {'origin': 'observed', 'counted_as_watering': False, 'records_since': MIST_FROM,
            'daily': [{'date': a, 'times': b} for a, b in hm.get('r', [])],
            'count_total': hm.get('n'), 'count_30d': hm.get('n30'), 'last': hm.get('last'), 'note': MIST_NOTE}


def capped_of(l30):
    lim = l30.get('lim')
    if not lim:
        return None
    rng = [lim['lo'], lim['hi']] if lim.get('lo') is not None and lim.get('hi') is not None else None
    return {
        'origin': 'derived', 'limit_origin': 'ai_set', 'reference_only': True,
        'plant_type': lim.get('k'),
        'limit_mol_m2_day': lim.get('up'),
        'suitable_range_mol_m2_day': rng,
        'limit_basis': LIM_BASIS.get(lim.get('s'), lim.get('s')) if lim.get('up') is not None else 'no_limit_set',
        'limit_basis_note': LIM_BASIS_NOTE,
        'total_capped_mol_m2': l30.get('cap'),
        'days_over_limit': l30.get('ov'),
        'note': CAP_NOTE,
    }


def lessons_of(les):
    if not les: return None
    out = {'origin': 'ai_written', 'about': LES_ABOUT, 'as_of': les.get('asof')}
    for k in ('facts', 'guess', 'unknown', 'did'):
        if les.get(k): out[k] = les[k]
    return out
END_GROUP = {'a': 'damage_recorded', 'b': 'grower_view_recorded', 'c': 'declined_cause_unknown', 'd': 'never_sprouted', 'e': 'no_record_before_death'}
END_GROUP_NOTE = ('damage_recorded＝傷んだ所が記録にある、grower_view_recorded＝育て主の見立てがある、declined_cause_unknown＝弱る様子はあるが原因は分からない、'
                  'never_sprouted＝一度も芽が出なかった、no_record_before_death＝枯れるまでの様子が記録にない')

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
            'method': 'PAR メーター（光量子計）DANOPLUS で測った光合成有効光量子束密度（PPFD）から、置き場ごとに日積算光量子量（DLI）を推定。rank A/B/C は根拠の確かさ',
            'unit': 'mol/m2/day',
            'daily': [{'date': (d0 + datetime.timedelta(days=k)).isoformat(), 'dli': v, 'rank': ev['r'][k]}
                      for k, v in enumerate(ev['v']) if v is not None],
            # 11/08 からの全部の値。値のある日数が鉢ごとに違うので、比べるときは last_30_days を使う
            'total': ev.get('sum'), 'mean': ev.get('mean'), 'days_with_value': ev.get('nd'),
        }
        l30 = ev.get('l30')
        if l30:
            # 主役は直近30日の積算（管理者 12/27 23:51）。足りない日は推定で埋めず、値のある日数を添える
            light['last_30_days'] = {
                'window_days': E30, 'from': (asof - datetime.timedelta(days=E30 - 1)).isoformat(), 'to': asof.isoformat(),
                'days_with_value': l30.get('nd'), 'total_mol_m2': l30.get('sum'), 'mean_mol_m2_day': l30.get('mean'),
                'min_mol_m2_day': l30.get('min'), 'max_mol_m2_day': l30.get('max'),
                'rank_days': {'A': l30.get('a', 0), 'B': l30.get('b', 0), 'C': l30.get('c', 0)},
                'includes_outdoor': bool(l30.get('out')),
                'days_not_counted': {LX.get(k, k): v for k, v in (ev.get('l30x') or {}).items()},
                'note': LIGHT_NOTE,
                'ppfd_basis': basis_of(l30),
                'capped_at_limit': capped_of(l30),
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
        # 育て主が解説を書き換えた鉢は、その文を出す（origin grower_written）。豆知識は Claude の文のまま
        'description': ({'origin': 'grower_written', 'license': LICENSE_TEXT, 'text': i['introOwn'], 'trivia': i.get('tri'),
                         'trivia_origin': 'ai_written' if i.get('tri') else None}
                        if i.get('introOwn') else
                        {'origin': 'ai_written', 'license': LICENSE_TEXT, 'text': i.get('intro'), 'trivia': i.get('tri')}),
        'grower_note': {'origin': 'grower_written', 'license': LICENSE_TEXT, 'text': i['own']} if i.get('own') else None,
        'lessons': lessons_of(i.get('les')),
        'current_status': {'origin': 'observed', 'date': (i.get('now') or [None, None])[0], 'text': (i.get('now') or [None, None])[1]},
        'flowering': flowering(i),
        'history': {'origin': 'observed', 'license_of_notes': LICENSE_TEXT, 'note': PESTICIDE_NOTE, 'events': [{'date': a, 'type': b, 'note': c} for a, b, c in i.get('tl', [])]},
        'watering': {'origin': 'observed', 'window_days': len(wd), 'events': watering,
                     'note': json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/watering_note.json', encoding='utf-8'))['note'],
                     'count_30d': i.get('w', {}).get('n30'), 'mean_interval_days_30d': i.get('w', {}).get('iv'),
                     'last': i.get('w', {}).get('last'),
                     # 葉水は灌水と分けて鉢ごとに出す（管理者 12/28、図鑑 seq73 の hm）。灌水の回数・間隔には入らない
                     'leaf_misting': misting_of(i.get('hm'), n)},
        'fertilizer': {'origin': 'observed', 'records': i.get('fz')},
        'pot_weight': {'origin': 'measured', 'unit': 'g', 'records': [{'date': a, 'grams': c, 'note': e} for a, b, c, e in i.get('wt', [])]} if i.get('wt') else None,
        'ppfd': ({'origin': 'measured', 'date': i['ppfd'][0], 'umol_m2_s': i['ppfd'][1],
                  'instrument': 'PAR メーター（光量子計）', 'method': PPM.get((i.get('pp') or {}).get('m'), (i.get('pp') or {}).get('m')),
                  'status': PPS.get((i.get('pp') or {}).get('s'), (i.get('pp') or {}).get('s')), 'status_note': PPS_NOTE}
                 if i.get('ppfd') else None),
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

# 枯れた・登録を外した鉢（図鑑の X）。各鉢のファイルも plants/{id}.json に置き、status＝ended で区別する
ended = []
live_ids = {i['n'] for i in d['I']}
for x in d.get('X', []):
    x = deep(x); n = x['n']
    if n in live_ids: continue
    ev_ = [{'date': a, 'type': b, 'note': c} for a, b, c in x.get('tl', [])]
    plant = {
        'id': n, 'status': 'ended', 'name': clean_name(x['nm']), 'kind': x.get('kl'),
        'acquired': x.get('buy'), 'ended_on': x.get('end'), 'substrate': x.get('soil'),
        'summary': {'origin': 'ai_written', 'license': LICENSE_TEXT, 'text': x.get('ln')},
        'description': {'origin': 'ai_written', 'license': LICENSE_TEXT, 'text': x.get('intro')},
        'end_group': END_GROUP.get(x.get('g'), x.get('g')), 'end_group_note': END_GROUP_NOTE,
        'lessons': lessons_of(x.get('les')),
        'history': {'origin': 'observed', 'license_of_notes': LICENSE_TEXT, 'note': PESTICIDE_NOTE, 'events': ev_},
        'purchase': {'origin': 'observed', 'source': SHOP.get(str(n)), 'note': PNOTE},
        'photos': photos_of(x),
        'credit': CREDIT,
    }
    plant = {k: v for k, v in plant.items() if v not in (None, [], {})}
    json.dump(plant, open(f'{OUT}/plants/{n}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ended.append({'id': n, 'name': clean_name(x['nm']), 'kind': x.get('kl') or '', 'acquired': x.get('buy') or '',
                  'ended_on': x.get('end') or '', 'end_group': END_GROUP.get(x.get('g'), x.get('g') or ''),
                  'summary': x.get('ln') or '', 'purchase_source': SHOP.get(str(n), '')})
ended.sort(key=lambda r: (r['ended_on'], r['id']))
if ended:
    with open(OUT + '/ended_plants.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, list(ended[0].keys())); w.writeheader(); w.writerows(ended)
    json.dump({'credit': CREDIT, 'as_of': ASOF, 'about': ('枯れた・登録を外した鉢。失敗例も、よい話と同じように扱う。' + END_GROUP_NOTE), 'plants': ended},
              open(OUT + '/ended_plants.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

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
] + ([
    {'name': 'ended-plants', 'path': 'ended_plants.csv', 'format': 'csv', 'origin': 'observed', 'licenses': [{'name': LICENSE_TEXT}],
     'description': '枯れた・登録を外した鉢の一覧（失敗例も公開する）。各鉢の詳細は plants/{id}.json（status ended） / plants that died or were removed; details in plants/{id}.json',
     'schema': {'fields': [field(c, 'string', c) for c in ended[0].keys()]}},
] if ended else []) + [
    {'name': 'reference-dli-weather', 'path': 'environment/reference_dli_weather.csv', 'format': 'csv', 'origin': 'derived',
     'description': '基準の日DLI（DANOPLUS の実測から推定）と東京の天気概況（出典：気象庁ホームページ（https://www.data.jma.go.jp/stats/etrn/index.php）をもとに加工して作成）', 'licenses': [{'name': LICENSE}]},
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
    # created は Data Package の決まりで日時が要るが、時刻は公開しない（本人 12/10）ので入れない。版の日付は version
    'citation': CITE,
    'provenance': {
        'origin_values': {'measured': '計器の実測', 'observed': '本人の観察・作業の記録', 'derived': '実測からの計算値', 'ai_written': 'Claude が書いた文', 'grower_written': '育て主（管理者）が自分で書いた文', 'ai_set': 'Claude が決めた設定値・推定値（実測ではない。上限の目安など）'},
        'instruments': ['SwitchBot 温湿度計（置き場ごと）', 'DANOPLUS PAR メーター（光量子計、PPFD を測る。DLI 推定の元）', '電子はかり（鉢の重さ）'],
        'weather': '出典：気象庁ホームページ（https://www.data.jma.go.jp/stats/etrn/index.php）。東京の天気概況をもとに加工して作成（英訳を付けた）',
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

open(OUT + '/robots.txt', 'w').write('User-agent: *\nAllow: /\n')
print(len(rows), 'plants;', len(sites), 'sites')

# 英訳（tools/i18n/en.json の保存済みの訳と定型文の規則で *_en を足す）と、入口のページ・llms.txt（英語を先にした日英併記）
import subprocess
_here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, '-I', _here + '/add_english.py', OUT], check=True)
subprocess.run([sys.executable, '-I', _here + '/site_pages.py', OUT], check=True)
