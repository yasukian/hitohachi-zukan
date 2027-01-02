---
license: cc-by-4.0
language:
- ja
- en
pretty_name: Hitohachi Zukan (ひと鉢図鑑) — real-world orchid & bonsai growing records
tags:
- agriculture
- horticulture
- plants
- orchid
- bonsai
- time-series
- cyber-physical-systems
size_categories:
- n<1K
configs:
- config_name: plants
  data_files: plants.csv
---

# ひと鉢図鑑 / Hitohachi Zukan

東京の個人宅で育てているラン・盆栽 約500鉢の**実測・実記録データ**（AI の自動生成ではありません）。
Real-world, grower-recorded and instrument-measured data (not AI-generated) on ~500 potted orchids and bonsai in Tokyo, Japan.

- Every value carries an `origin`: `measured` (instrument), `observed` (grower's record), `derived` (computed), `ai_written` (texts written by Claude), `grower_written` (texts written by the grower), `ai_translated` (English translations by Claude). Notes in the care history are the grower's own records (`observed`).
- `plants.csv` / `plants/<id>.json`: per-pot records (care history, watering, fertilizer, flowering, light, photos)
- `environment/`: daily temperature/humidity per location (SwitchBot), reference DLI, Tokyo weather (source: [Japan Meteorological Agency website](https://www.data.jma.go.jp/stats/etrn/index.php); processed, English translation added)
- Photos: saved without EXIF (no shooting time or place). Faces, addresses, personal names and the shelf numbers of pot locations are not shown; indoor photos that clearly show the inside of the house are, as a rule, left out. Photos taken when a plant arrived may show price tags or shop labels with the shop's name and contact details.
- `datapackage.json`: schema, units, provenance (Frictionless Data Package)
- Languages: the records are in Japanese (authoritative). Every Japanese text field `k` has an English translation `k_en` (`origin: ai_translated`, made by Claude and stored with the data). `glossary.csv`: Japanese–English glossary of specialist terms.

Source of truth: https://github.com/yasukian/hitohachi-zukan · Web: https://yasukian.github.io/hitohachi-zukan/ · MCP server: `io.github.yasukian/hitohachi-zukan`

## License / Citation
Numeric data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Texts and photos: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
寧樹庵『ひと鉢図鑑』(You and the Plants and the CPS), https://yasukian.github.io/hitohachi-zukan/
