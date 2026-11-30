# 新地圖草圖（真實台北形狀）

- 台北市 12 區邊界：npm 套件 `taiwan-atlas`（towns-10t.json，內政部資料），用 `topojson-client` 轉成多邊形。
- `raster.py`：把真實邊界換算到遊戲的斜 45 度格子（先在「螢幕座標」畫出台北，再換算成 col/row），市中心小區稍微放大。
- `route3.py`：自動找一條剛好 78 格、依序經過 12 區（中正→萬華→…→大安）的路線，空地都找得到位置。
- `draft_route.json`：目前選定的草圖（W=1400、放大 0.8）。`preview.py` 畫預覽。
- 只是草圖，還沒放進遊戲；格子數、順序和現在一樣，不影響規則。

## 正式格子資料（2026-11-30）
- `build_map.py`：讀 `net.py`（路線 `b2_1.json`），排好每格的種類、基隆河和橋，輸出 `new_map.json`
- `preview_map.py`：`python3 preview_map.py 輸出.png 字型.ttf` 畫預覽圖（字型用 Cubic 11 轉成的 ttf）
- 規則依據和資料格式說明：`docs/新地圖-規則決定.md`
