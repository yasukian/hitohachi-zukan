# ひと鉢図鑑 データ / Hitohachi Zukan dataset

東京の個人宅で育てているラン・盆栽 約500鉢の**実測・実記録データ**と、それを AI から読むための MCP サーバーです。
AI の自動生成ではありません。値にはすべて出どころ（`origin`）を付けています。

Real-world records (not AI-generated) of ~500 potted orchids and bonsai grown at a home in Tokyo, Japan,
and a read-only MCP server for AI agents.

| origin | 意味 / meaning |
| --- | --- |
| `measured` | 計器の実測（SwitchBot 温湿度計、はかり、PPFD） / instrument measurement |
| `observed` | 栽培者の観察・作業の記録（灌水、植替え、開花） / grower's own record |
| `derived` | 実測からの計算値（DANOPLUS PAR メーター（光量子計）の PPFD からの DLI 推定など） / computed from measurements |
| `ai_written` | Claude が書いた紹介文・豆知識 / text written by Claude |
| `ai_translated` | Claude による英訳（`*_en` の欄。原文の日本語が正） / English translation by Claude (fields ending in `_en`; the Japanese original is authoritative) |
| `grower_written` | 育て主が自分で書いた文 / text written by the grower |
| `ai_set` | Claude が決めた設定値・推定値（実測ではない） / a setting or estimate chosen by Claude (not measured) |

生育記録の文（`observed`）は育て主の記録です。Claude が書いた文は `ai_written`、英訳は `ai_translated` で区別しています。
Notes in the care history (`observed`) are the grower's own records; texts by Claude are marked `ai_written`, translations `ai_translated`.

## 言語 / Languages
記録の原文は日本語です。日本語の欄 `k` には英訳 `k_en` を並べています（Claude が訳して保存したもの。原文が正）。専門用語の対訳表は `data/glossary.csv`。
The records are in Japanese, and the Japanese is authoritative. Every Japanese text field `k` has an English translation `k_en` next to it, made once by Claude and stored with the data (`origin: ai_translated`). Specialist terms: `data/glossary.csv`. Translations live in `tools/i18n/en.json`; corrections are welcome.

## ご注意 / Note
データの正確さには細心の注意を払っていますが、記録や集計に誤りが含まれている可能性があります。
We take great care to keep the data accurate, but the records and computed values may contain errors.

写真について: 写真は撮影情報（EXIF。撮影の時刻や位置を含む）を付けずに保存しています。人の顔・住所・個人の名前・鉢の置き場の棚の番号は写真に出さず、室内で家の中がはっきり写る写真は原則として外しています。迎えた日の写真には、値札や店の札が、店の名前や連絡先とともに写っていることがあります（文字のデータには店名・値段を入れていません）。
Photos are saved without EXIF metadata (including the time and place of shooting). Faces, addresses, personal names and the shelf numbers of pot locations are not shown, and indoor photos that clearly show the inside of the house are, as a rule, left out. Photos taken when a plant arrived may show price tags or shop labels with the shop's name and contact details (shop names and prices are not in the text data).

農薬・資材の記録について: 農薬・資材の名前が出てくる記録は、栽培者が使った事実の記録で、使い方を勧めるものではない。使うときは製品のラベルの適用と使用方法に従うこと。 Records mentioning pesticides or other products only document what the grower did; they are not recommendations. Follow the product label when using any of them.

## データ / Data
- Web: https://yasukian.github.io/hitohachi-zukan/
- `data/plants.csv`, `data/plants.json` — 個体の一覧 / one row per pot
- `data/plants/<id>.json` — 1鉢の記録 / full record of one pot
- `data/environment/` — 置き場ごとの日別の気温・湿度、基準DLI、東京の天気 / daily climate per location
- `data/glossary.csv` — 専門用語の対訳表 / Japanese–English glossary
- `data/datapackage.json` — [Frictionless Data Package](https://datapackage.org/)：列の意味・単位・ライセンス・来歴

## MCP サーバー / MCP server
Claude などの MCP 対応アプリに、次の URL をリモート MCP サーバー（Streamable HTTP）として登録してください。
Add as a remote MCP server (Streamable HTTP):

```
https://hitohachi-zukan.yasukian-gardener.workers.dev/mcp
```

Tools: `search_plants`, `get_plant`, `get_watering`, `get_environment`, `get_photos`（読むだけ・認証なし / read-only, no auth）, `send_feedback`

言語: データのツールは `lang` を受け付けます。`"en"` で英訳（原文は `<欄>_ja`）、`"ja"` で日本語だけ、省くと両方。
Language: the data tools take `lang`. `"en"` returns English in the usual fields with the Japanese original in `<field>_ja`; `"ja"` returns Japanese only; omit it to get both (`<field>` and `<field>_en`).

## 出典とライセンス / Citation & license
寧樹庵『ひと鉢図鑑』(You and the Plants and the CPS), https://doi.org/10.5281/zenodo.24967475 — 使うときは出典を示してください。 Please cite when you use it.

クレジットの例: 「ひと鉢図鑑（寧樹庵）、CC BY-SA 4.0」（数値だけを使うときは「ひと鉢図鑑（寧樹庵）、CC BY 4.0」）。 Short credit example: "Hitohachi Zukan (Yasukian), CC BY-SA 4.0" ("…, CC BY 4.0" for numeric data only).

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24967475.svg)](https://doi.org/10.5281/zenodo.24967475)

| 対象 / Scope | ライセンス / License |
| --- | --- |
| 数値データ（温湿度・DLI・灌水日・重さなどの値、表の項目） / numeric data | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| 文章（紹介文・生育記録の文とその英訳、対訳表）と写真 / texts (incl. translations and glossary) and photos | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| コード（`mcp/`） / code | MIT |

東京の天気概況（`data/environment/reference_dli_weather.csv`）の出典：[気象庁ホームページ](https://www.data.jma.go.jp/stats/etrn/index.php)をもとに加工して作成（英訳を付けた）。
Tokyo weather summaries: source: [Japan Meteorological Agency website](https://www.data.jma.go.jp/stats/etrn/index.php); processed (English translation added).

## フィードバック / Feedback
- AI から: MCP の `send_feedback` で、データの誤り・質問・使い道を栽培者に送れます（非公開で保存、1日の上限あり）。
- 人から: このリポジトリの [Discussions](https://github.com/yasukian/hitohachi-zukan/discussions) へ。
- From AI agents: use the `send_feedback` tool. From people: GitHub Discussions.

栽培者がときどき読みます。返事はお約束できません。 The grower reads feedback from time to time; replies are not guaranteed.
