# 青埔特區 3D 城市場景

桃園青埔高鐵站特區的瀏覽器 3D 開放世界場景：用 OpenStreetMap 的真實道路與建築輪廓建成，可以開車、切換飛行模式、下車步行。內容不含暴力，適合一般人遊玩。

**線上試玩：** <https://wonder530.github.io/Qingpu/>（手機、電腦瀏覽器皆可）

## 操作

| 動作 | 電腦 | 手機 |
|---|---|---|
| 前進／後退 | W／S 或 ↑／↓ | 油門／煞車按鈕 |
| 轉向 | A／D 或 ←／→ | 左右按鈕 |
| 飛行模式 | F | ✈ 飛行 |
| 上升／下降（飛行） | 空白鍵、E／Q、Shift | 上升／下降按鈕 |
| 下車／上車 | G | 🚶 下車 |
| 換車 | C | 車款選單 |
| 喇叭 | H | 📣 |

## 在本機執行

```
python -m http.server 8765
```

然後用瀏覽器開 <http://localhost:8765/>。也可以直接雙擊 `index.html`。

## 重新產生地圖資料

```
python tools/build_data.py --fetch
```

會從 Overpass API 重新下載 OSM 資料並輸出 `data/qingpu.geojson` 與 `data/qingpu_local.js`。建築高度的手動校正寫在 `data/height_overrides.json`。

## 授權

本專案分兩部分授權，使用時請都標示出處：

| 內容 | 授權 | 你可以 | 你必須 |
|---|---|---|---|
| 程式碼與手工模型（`index.html`、`index_v1.html`、`tools/`） | [MIT](LICENSE) | 自由使用、修改、散布，包含商業用途 | 保留著作權聲明與授權文字 |
| 地圖資料（`data/`） | [ODbL 1.0](data/LICENSE.md) | 自由使用、修改、散布 | 標示「© OpenStreetMap contributors」；公開散布修改後的資料庫時也要用 ODbL |

**建議的出處標示寫法：**

> 青埔特區 3D 城市場景 by wonder530（MIT）— <https://github.com/wonder530/Qingpu>
> 地圖資料 © OpenStreetMap contributors（ODbL）

### 第三方內容說明

- **three.js**（r128）由 cdnjs 載入，MIT 授權，不包含在本儲存庫中。
- 場景中的**店家與品牌名稱**只用文字和代表色呈現，沒有使用商標圖形；這些名稱的商標權屬於各自的權利人，不在上述授權範圍內。
- 建築外觀參考 Google 街景目測，但**沒有使用任何街景影像**。`tools/aerial.html` 只在瀏覽時向 Esri 載入衛星圖磚，本儲存庫不含任何空拍影像；使用該工具時須遵守 Esri 的使用條款。
- `textures/` 資料夾預留給你自己拍攝的照片貼皮，請只放你有權使用的照片。
