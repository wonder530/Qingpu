# 街景巡查紀錄

2026-11-28～29 用 Google 街景目測的實景觀察。所有尺寸、樓層數都是目測估計（約 ±20%）；每筆的 `date` 是全景照拍攝日期，2017–2022 年或使用者上傳的全景照可能已過時。**這裡只有文字描述，不含任何街景影像。**

座標 `xz` 是本地公尺座標（原點＝機捷 A18，+x 東、+z 南），可直接對到 `index.html` 裡的位置。

| 檔案 | 筆數 | 內容 | 巡查點清單 |
|---|---|---|---|
| `round1_main_roads_A.json` | 55 | 主要道路：領航北路一、二、四段、領航南路一～四段、高鐵北路一～三段、高鐵南路一段 | `points/pts.tsv` 第 6–60 行 |
| `round1_main_roads_B.json` | 55 | 主要道路：高鐵南路二段、青埔路一二段、高鐵站前路、站前東西路、青昇路、中正東路三段、洽溪路、華泰名品城大道、新生路三段 | `points/pts.tsv` 第 61–115 行 |
| `round1_main_roads_C.json` | 55 | 主要道路：民權路四段、中山南路二段、文發路、致善路、青商路、青心路、公園路二段、青峰路二段、春德路、青溪路、永園路一段 | `points/pts.tsv` 第 116–170 行 |
| `round2_side_streets_A.json` | 99 | 巷弄與次要道路（每條 3 點） | `points/lanesA.tsv` |
| `round2_side_streets_B.json` | 98 | 巷弄與次要道路（每條 3 點） | `points/lanesB.tsv` |
| `round2_signs_A.json` | 90 | 店家招牌核對 S1–S90：OSM 店家是否還在、招牌樣式、額外看到的招牌（`others`） | `points/signsA.tsv` |
| `round2_signs_B.json` | 89 | 店家招牌核對 S91–S179 | `points/signsB.tsv` |
| `lh4_buildings.json` | 50 | 領航北路四段每 60 m 一站、左右各一個視角的建築量測（面寬、進深、樓層、外觀） | `points/lh4.tsv` |

`points/pts.tsv` 第 1–5 行（領航北路三段）是主工作階段自己看的，沒有存成 JSON。

## 欄位

- 道路紀錄：`median`（中央分隔島）、`slow_sep`（快慢車道分隔島）、`lanes`、`sidewalk`、`left`／`right`（兩側建築：類型、樓層、牆色材質、立面特徵）、`signs`、`other`。
- 招牌紀錄：`expected`（每個 OSM 店名的 `seen`：true／false／not visible，以及招牌文字、位置、掛法、顏色）、`others`（額外看到的招牌）、`building`、`note`。
- 領航北路四段：`things` 陣列，每項含 `kind`、`bearing`、`distance`、`frontage`、`depth`、`storeys`、`wall`、`facade`、`podium`、`signs`。

## 重新產生巡查點

```
python tools/survey/svpts.py . "道路名1,道路名2" > docs/survey/points/pts.tsv   # 每條路取 5 點，附街景網址
python tools/survey/round2.py . docs/survey/points                              # 招牌群組（signsA/B）與未巡巷弄（lanesA/B）；需要先有 pts.tsv
python tools/survey/lh4.py . docs/survey/points                                 # 領航北路四段逐站視角
python tools/survey/gaps.py .                                                   # 量同名對向車道的間距（分隔島寬度用）
python tools/survey/roads.py .                                                  # 列出所有有名字的道路與長度
```

每行 TSV 的最後一欄是可以直接打開的 Google 街景網址。
