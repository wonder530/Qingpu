# 給 Claude 的專案說明

使用者以**繁體中文**溝通，回覆請用繁體中文。開始工作前請先讀 [docs/PROJECT_NOTES.md](docs/PROJECT_NOTES.md)（使用者的決定與偏好、已完成與未完成項目），需要實景資料時看 [docs/survey/README.md](docs/survey/README.md)。

## 專案結構

- `index.html`：整個 3D 場景，three.js r128（cdnjs 載入）單檔，沒有建置步驟。程式是一個大 IIFE，以 `/* ---------- 區段名稱 ---------- */` 分段。
- `data/qingpu_local.js`：由 `tools/build_data.py` 從 OpenStreetMap 產生，掛在 `window.QINGPU`。用 `<script>` 載入，所以直接雙擊 `index.html`（file://）也能跑。
- `data/height_overrides.json`：以 OSM way id 為鍵的建築高度手動校正。
- `index_v1.html`：最早的手排版，**保留不動**。
- `tools/survey/`：產生街景巡查點的腳本；`tools/aerial.html`：Esri 衛星圖磚拼圖頁（查空拍用）。
- `textures/`：使用者自己拍的正面照，檔名對上就會自動貼到手工模型上（見 PROJECT_NOTES）。

## 座標

原點＝機捷 A18 高鐵桃園站 OSM 節點（25.0137163N, 121.2141381E）。+x＝東、+z＝南（−z 是正北），單位公尺。換算：緯度 1° ≈ 110760 m、經度 1° ≈ 100900 m。

## 執行與驗證

- 本機：`python -m http.server 8765`，開 http://localhost:8765/ 。`.claude/launch.json` 已設定好 `qingpu3d` 預覽伺服器。
- 除錯掛勾：`window.__qp`（`setMode('orbit'|'drive'|'walk')`、`car`、`orb`、`setFly`、`setNight`、`stats()` 等）。改完要重新載入確認主控台沒有錯誤，並截圖看實際畫面。
- 線上版：推到 `main` 後 GitHub Pages 約 1–2 分鐘自動更新 https://wonder530.github.io/Qingpu/ 。主控台出現 `textures/*.jpg` 404 是正常的（照片還沒放）。

## 規則

- 內容必須**非暴力、適合一般人**：不能有血腥或暴力。
- 招牌只用**文字＋品牌代表色**，不複製商標圖形。
- **Google 街景與空拍影像有版權，不能當貼圖或放進儲存庫**；只能目測參考。
- 修改 `index.html` 時，多行替換請用 Python 腳本或編輯工具，不要用 bash heredoc 塞 JS（引號容易壞）。
- Overpass 主站常回 502，`https://maps.mail.ru/osm/tools/overpass/api/interpreter` 鏡像可用。
- 授權：程式 MIT（`LICENSE`），`data/` 是 ODbL（`data/LICENSE.md`）；頁面右下角的 OSM 出處不可移除。
