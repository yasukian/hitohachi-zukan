# -*- coding: utf-8 -*-
"""鉢ごとの購入元を記号（店01, 店02 …）にする。実在の店名との対応表は公開しない（手元と栽培コックピットの db にだけ置く）。
使い方: python3 -I make_shop_codes.py <栽培コックピットの hist.json> <出力 shop_codes.json>
- 購入元は時系列の「新規」の行の I 列（出品業者）、なければ G 列（購入先）。即売会では出品した店を購入元とする
- 店名は全角空白の前まで・（株）を除いて同じ店とみなす
- 記号は、その店から初めて買った日の順に振る
出力: {"codes": {"店名": "店01", ...}, "plants": {"個体番号": "店01", ...}}"""
import json, re, sys, collections
H = json.load(open(sys.argv[1], encoding='utf-8')); S = H['S']
def norm(s):
    s = re.sub(r'[（(]株[）)]|株式会社', '', str(s or '')).strip()
    return re.split(r'[　]', s)[0].strip()
# 同じ店の表記ゆれ（ご本人の指示 12/12 と、札の表記・Web で確かめたもの）
ALIAS = {'kokkkok': 'kokkok', "Hero's Pitcher Plants": "Hiro's Pitcher Plants", 'Hiros Pitchers Plants': "Hiro's Pitcher Plants",
         'Satox': 'satox', 'グリーンノート': 'Green Note', '松本洋らん園': '松本洋ラン園',
         '上野グリーンクラブ常設売店': '上野グリーンクラブ', '川口BONSAI村': '盆栽の川口bonsai村'}
# 店からの購入ではないもの（記号を付けない）
NOT_SHOP = {'株分け': 'own_propagation', 'おばあちゃんから譲渡される': 'gift'}
UNKNOWN = {'世田谷', '東川口', '長野', 'PLU423', 'PLU425', 'PLU432', '小品盆栽', '富貴蘭'}   # 地名・レシートの番号など。購入元不明として扱う
first = {}; plant = {}
for x in sorted(H['R'], key=lambda x: S[x[0]] if x[0] is not None else ''):
    if x[1] is None or S[x[1]] != '新規' or not isinstance(x[2], int): continue
    d = S[x[0]] if x[0] is not None else ''
    ex = [S[i] if isinstance(i, int) and i >= 0 else None for i in (x[4] if len(x) > 4 and x[4] else [])]
    vendor = ex[4] if len(ex) > 4 and ex[4] else None
    shop = norm(vendor or (ex[2] if len(ex) > 2 else None))
    if not shop or re.match(r'^[\d.]+$', shop): continue
    shop = ALIAS.get(shop, shop)
    if shop in NOT_SHOP:
        plant.setdefault(x[2], NOT_SHOP[shop]); continue
    if shop in UNKNOWN:
        plant.setdefault(x[2], 'unknown'); continue
    if x[2] not in plant: plant[x[2]] = shop
    if shop not in first or d < first[shop]: first[shop] = d
codes = {s: '店%02d' % (k + 1) for k, s in enumerate(sorted(first, key=lambda s: (first[s] or '9999', s)))}
json.dump({'codes': codes, 'plants': {str(n): codes.get(s, s) for n, s in plant.items()}}, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(codes), 'shops', len(plant), 'plants')
