# -*- coding: utf-8 -*-
"""鉢ごとの購入元を記号（店01, 店02 …）にする。実在の店名との対応表は公開しない（手元と栽培コックピットの db にだけ置く）。
使い方: python3 -I make_shop_codes.py <栽培コックピットの hist.json> <出力 shop_codes.json> [<いまの対応表 shop_codes.json>]
- 記号は固定（ご本人 12/12）。いまの対応表を渡すと、そこにある店は同じ記号のまま、新しい店だけに続きの番号を振る。
  いまの対応表の正本は栽培コックピットの db の meta/shopcodes（codes）
- 購入元は時系列の「新規」の行の出品者の欄、なければ購入先の欄。即売会では出品した店・生産者を購入元とする
- 店名は空白・（株）を除いて比べ、表記ゆれは ALIAS と PREFIX でまとめる
- 新しい店の記号は、その購入元から初めて買った日の順に、いまの最大の番号の続きから振る
出力: {"codes": {"店名": "店01", ...}, "plants": {"個体番号": "店01" または own_propagation／gift, ...}}"""
import json, re, sys
H = json.load(open(sys.argv[1], encoding='utf-8')); S = H['S']

def norm(s):
    s = re.sub(r'[（(]株[）)]|株式会社', '', str(s or ''))
    return re.sub(r'[\s　]+', '', s).strip()      # 空白はすべて除く（「嶋田　知樹」と「嶋田知樹」を同じにする）

# 同じ購入元の表記ゆれ（ご本人の指示 12/12 と、札の表記・Web で確かめたもの）。キーは空白を除いた形
ALIAS = {'kokkkok': 'kokkok', "Hero'sPitcherPlants": "Hiro'sPitcherPlants", 'HirosPitchersPlants': "Hiro'sPitcherPlants",
         'Satox': 'satox', 'グリーンノート': 'GreenNote', '松本洋らん園': '松本洋ラン園',
         '上野グリーンクラブ常設売店': '上野グリーンクラブ', '川口BONSAI村': '盆栽の川口bonsai村',
         'ジョイフル本田瑞穂店': 'ジョイフル本田', '岡田洋蘭園': '岡田蘭園', 'アルペンガーデンみちくさ': 'アルペンガーデンやまくさ',
         '植木盆栽共販センター': '安行共販センター',
         '063大野': '盆栽大野',          # 上野グリーンクラブ常設売店の生産者番号063＝盆栽大野（ご本人 12/12）
         '長野': '長野の店（店名不明）'}
# 先頭が一致すれば同じ購入元とみなすもの（後ろに出品者名・催事名・支店名が付いている書き方）
# 「小品盆栽」「富貴蘭」「日本瑞祥愛好会」は生産者名・イベント名で、買った場所は上野グリーンクラブ（ご本人 12/12）
PREFIX = [('上野グリーンクラブ', '上野グリーンクラブ'), ('小品盆栽', '上野グリーンクラブ'), ('富貴蘭', '上野グリーンクラブ'),
          ('日本瑞祥愛好会', '上野グリーンクラブ'), ('東洋蘭センター', '東洋蘭センター'), ('DCM', 'DCM'), ('JA花園', 'JA花園'),
          ('黒臼洋蘭園', '黒臼洋蘭園'), ('川口緑化センター', '川口緑化センター'), ('グラスラ', 'グラスラ～GrandSlam～')]
# 店からの購入ではないもの（記号を付けない）
NOT_SHOP = {'株分け': 'own_propagation', 'おばあちゃんから譲渡される': 'gift'}

first = {}; plant = {}
for x in sorted(H['R'], key=lambda x: S[x[0]] if x[0] is not None else ''):
    if x[1] is None or S[x[1]] != '新規' or not isinstance(x[2], int): continue
    d = S[x[0]] if x[0] is not None else ''
    ex = [S[i] if isinstance(i, int) and i >= 0 else None for i in (x[4] if len(x) > 4 and x[4] else [])]
    vendor = ex[4] if len(ex) > 4 and ex[4] else None
    if vendor and re.match(r'^PLU\d+$', str(vendor)): vendor = None   # レシートの番号は出品者ではない → 購入先を使う
    shop = norm(vendor or (ex[2] if len(ex) > 2 else None))
    if not shop or re.match(r'^[\d.]+$', shop): continue
    shop = ALIAS.get(shop, shop)
    for a, b in PREFIX:
        if shop.startswith(a): shop = b; break
    if shop in NOT_SHOP:
        plant.setdefault(x[2], NOT_SHOP[shop]); continue
    if x[2] not in plant: plant[x[2]] = shop
    if shop not in first or d < first[shop]: first[shop] = d
prior = {}
if len(sys.argv) > 3:
    P = json.load(open(sys.argv[3], encoding='utf-8')); prior = P.get('codes', P)
codes = dict(prior)
nxt = max([int(v[1:]) for v in prior.values()] or [0]) + 1
for s_ in sorted(first, key=lambda s: (first[s] or '9999', s)):
    if s_ not in codes:
        codes[s_] = '店%02d' % nxt; nxt += 1
gone = [s_ for s_ in prior if s_ not in first]
if gone: print('対応表にあるが今の記録に出てこない店（記号は残す）:', gone)
json.dump({'codes': codes, 'plants': {str(n): codes.get(s, s) for n, s in plant.items()}}, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(codes), 'shops', len(plant), 'plants')
