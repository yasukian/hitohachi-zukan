# -*- coding: utf-8 -*-
"""公開データの入口のページ（index.html）と AI 向けの案内（llms.txt）を、英語を先にした日英併記で書く。
Writes the landing page (index.html, with schema.org Dataset JSON-LD) and llms.txt, English first, Japanese alongside.
使い方 / usage: python3 -I tools/site_pages.py <data dir>   （add_english.py の後に実行 / run after add_english.py）
"""
import glob, html, json, os, sys

OUT = sys.argv[1]
dp = json.load(open(os.path.join(OUT, 'datapackage.json'), encoding='utf-8'))
pl = json.load(open(os.path.join(OUT, 'plants.json'), encoding='utf-8'))
one = json.load(open(sorted(glob.glob(os.path.join(OUT, 'plants', '*.json')))[0], encoding='utf-8'))
cr = pl['credit']
ASOF = pl['as_of']
N = len(pl['plants'])
BASE_URL = 'https://yasukian.github.io/hitohachi-zukan/'
DOI_URL = dp['id']
CITE_JA, CITE_EN = cr['source'], cr.get('source_en', cr['source'])
DISC_EN = 'We take great care to keep the data accurate, but the records and computed values may contain errors.'
DISC_JA = 'データの正確さには細心の注意を払っていますが、記録や集計に誤りが含まれている可能性があります。'
PEST = one['history']['note']
PEST_JA, _, _rest = PEST.partition(' Records')
PEST_EN = 'Records' + _rest if _rest else PEST
PHOTO = one.get('photos_note', '')
PHOTO_JA, _, _rest = PHOTO.partition(' The grey')
PHOTO_EN = 'The grey' + _rest if _rest else PHOTO
TR = dp.get('translation', {})
TITLE = dp['title']

open(os.path.join(OUT, 'llms.txt'), 'w', encoding='utf-8').write(f"""# {dp.get('title_en', TITLE)} / ひと鉢図鑑

> Real-world, hand-recorded and instrument-measured data (not AI-generated) on ~{N} potted orchids and bonsai grown at a home in Tokyo, Japan. Free to use with attribution (numeric data CC BY 4.0, texts and photos CC BY-SA 4.0).
> 東京の個人宅で育てているラン・盆栽の実測・実記録データ。出典を示せば自由に使えます（数値 CC BY 4.0、文章・写真 CC BY-SA 4.0）。

Cite as: {CITE_EN}
出典: {CITE_JA}

Note: {DISC_EN} / {DISC_JA}

Note: {PEST_EN}
Photos: {PHOTO_EN}

Every value carries an `origin`: measured (instrument), observed (grower's own record), derived (computed from measurements), ai_written (texts written by Claude: introductions, trivia and summaries), grower_written (texts the grower wrote), ai_translated (English translations by Claude). Notes in the care history are the grower's own records (observed). Do not present ai_written texts as measurements.
Tokyo weather summaries: source: Japan Meteorological Agency website (https://www.data.jma.go.jp/stats/etrn/index.php); processed (English translation added). / 東京の天気概況の出典：気象庁ホームページ（https://www.data.jma.go.jp/stats/etrn/index.php）をもとに加工して作成。

## Languages / 言語
The grower's records are in Japanese, and the Japanese text is authoritative. Every Japanese text field `k` has an English translation in `k_en` (origin: ai_translated, translated by Claude and stored with the data). Numbers, dates and measured values are not translated. Specialist terms: [glossary.json](glossary.json) / [glossary.csv](glossary.csv).
記録の原文は日本語で、原文が正。日本語の欄 `k` の英訳は `k_en`（AI による翻訳、origin: ai_translated）。

## MCP server
https://hitohachi-zukan.yasukian-gardener.workers.dev/mcp (Streamable HTTP, read-only; tools take `lang`: "en" or "ja"). Registry name: io.github.yasukian/hitohachi-zukan

## Data
- [plants.csv / plants.json](plants.csv): one row per pot (English columns `*_en`)
- plants/{{id}}.json: full record of one pot (history, watering, fertilizer, light, photos)
- [ended_plants.csv / ended_plants.json](ended_plants.csv): pots that died or were removed (failures are published like successes; details in plants/{{id}}.json with status "ended")
- environment/site_*.csv: daily temperature & humidity per location (SwitchBot)
- environment/reference_dli_weather.csv: reference DLI and Tokyo weather
- [glossary.csv](glossary.csv): Japanese–English glossary of specialist terms
- [datapackage.json](datapackage.json): schema, units, license, provenance (Frictionless Data Package)
""")

ld = {
    '@context': 'https://schema.org', '@type': 'Dataset', 'name': dp.get('title_en', TITLE), 'alternateName': TITLE,
    'description': dp.get('description_en', dp['description']), 'inLanguage': ['ja', 'en'],
    'url': BASE_URL, 'identifier': DOI_URL, 'sameAs': DOI_URL, 'version': ASOF, 'license': 'https://creativecommons.org/licenses/by/4.0/',
    'creator': {'@type': 'Person', 'name': cr['author']}, 'keywords': dp.get('keywords_en', dp['keywords']),
    'isAccessibleForFree': True, 'spatialCoverage': 'Tokyo, Japan',
    'measurementTechnique': ['Air temperature and humidity logged with SwitchBot thermo-hygrometers',
                             'DLI estimated from PPFD measured with a DANOPLUS PAR (quantum) meter',
                             "Grower's records of watering, work and observations"],
    'variableMeasured': ['air temperature (°C)', 'relative humidity (%)', 'daily light integral (mol/m2/day)', 'watering events', 'pot weight (g)'],
    'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': BASE_URL + 'plants.csv'},
                     {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': BASE_URL + 'datapackage.json'}],
    'citation': CITE_EN,
}
e = html.escape
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(TITLE)}</title>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>body{{font-family:system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;line-height:1.7;color:#222}}code{{background:#f3f3f3;padding:0 .3em}}.ja{{color:#444}}</style></head>
<body><h1>Hitohachi Zukan — data <span class="ja" lang="ja">ひと鉢図鑑 データ</span></h1>
<p><strong>Real-world records</strong> (not AI-generated) of about {N} potted orchids and bonsai grown at a home in Tokyo. Every value carries an <code>origin</code>: measured / observed / derived / ai_written. Texts written by Claude (introductions, trivia and summaries) are marked <code>ai_written</code> and English translations <code>ai_translated</code>; texts the grower wrote are marked <code>grower_written</code>, and notes in the care history are the grower's own records (<code>observed</code>).</p>
<p class="ja" lang="ja">東京の個人宅で育てているラン・盆栽 約{N}鉢の<strong>実測・実記録データ</strong>です（AIの自動生成ではありません。Claude が書いた文（紹介文・豆知識・まとめ）には <code>ai_written</code>、英訳には <code>ai_translated</code>、育て主が書いた文には <code>grower_written</code> の印を付けています。生育記録の文は育て主の記録（<code>observed</code>）です）。</p>
<p><strong>Languages.</strong> The records are in Japanese and the Japanese is authoritative. English translations sit next to them in fields ending in <code>_en</code> (<code>origin: ai_translated</code>, translated by Claude). Specialist terms: <a href="glossary.csv">glossary</a>.<br><span class="ja" lang="ja">原文は日本語で、原文が正。英訳は <code>_en</code> の欄（AI による翻訳）。専門用語は<a href="glossary.csv">対訳表</a>。</span></p>
<p>{e(DISC_EN)}<br><span class="ja" lang="ja">{e(DISC_JA)}</span></p>
<p>{e(PEST_EN)}<br><span class="ja" lang="ja">{e(PEST_JA)}</span></p>
<p>{e(PHOTO_EN)}<br><span class="ja" lang="ja">{e(PHOTO_JA)}</span></p>
<h2>Use <span class="ja" lang="ja">使い方</span></h2><ul>
<li><a href="plants.csv">plants.csv</a> · <a href="plants.json">plants.json</a> — all pots <span class="ja" lang="ja">個体の一覧</span></li>
<li><code>plants/&lt;id&gt;.json</code> — one pot, full record (e.g. <a href="plants/259.json">259</a>) <span class="ja" lang="ja">1鉢の記録</span></li>
<li><a href="ended_plants.csv">ended_plants.csv</a> · <a href="ended_plants.json">ended_plants.json</a> — pots that died or were removed (failures too) <span class="ja" lang="ja">枯れた・登録を外した鉢（失敗例も）</span></li>
<li><code>environment/</code> — daily temperature and humidity per location, reference DLI and Tokyo weather <span class="ja" lang="ja">置き場ごとの気温・湿度、基準DLIと東京の天気</span></li>
<li><a href="glossary.csv">glossary.csv</a> — Japanese–English glossary <span class="ja" lang="ja">専門用語の対訳表</span></li>
<li><a href="datapackage.json">datapackage.json</a> — columns, units, licenses, provenance <span class="ja" lang="ja">列の意味・単位・ライセンス・来歴</span></li>
<li><a href="llms.txt">llms.txt</a> — guide for AI agents <span class="ja" lang="ja">AI 向けの案内</span></li>
<li>MCP server: <code>https://hitohachi-zukan.yasukian-gardener.workers.dev/mcp</code> (tools take <code>lang</code>: en / ja)</li></ul>
<h2>Cite <span class="ja" lang="ja">出典</span></h2><p>{e(CITE_EN)}</p><p class="ja" lang="ja">{e(CITE_JA)}</p>
<p>License: numeric data <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; texts (introductions and growth notes, including their translations) and photos <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a> (edition {ASOF}). Tokyo weather summaries: source: <a href="https://www.data.jma.go.jp/stats/etrn/index.php">Japan Meteorological Agency website</a>; processed (English translation added).<br>
<span class="ja" lang="ja">ライセンス: 数値データは CC BY 4.0、文章（紹介文・生育記録の文とその英訳）と写真は CC BY-SA 4.0（版 {ASOF}）。東京の天気概況の出典：<a href="https://www.data.jma.go.jp/stats/etrn/index.php">気象庁ホームページ</a>をもとに加工して作成</span></p>
</body></html>
""")
print('llms.txt, index.html:', N, 'plants, as of', ASOF)
