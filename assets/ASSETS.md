# 素材來源紀錄

每張素材記一行：誰做的、哪天、授權或使用條款。上架（例如 Steam）前整份對一次。
流程和規則看 `.claude/skills/taipei-art-pipeline/SKILL.md`。

| 檔案 | 來源 | 日期 | 授權／條款 | 備註 |
|---|---|---|---|---|
| `buildings/taipei101.png` | Codex 生成（AI） | 2026-11-20 | 依 OpenAI 使用條款 | 第一張 AI 建築圖 |
| `buildings/*.png`（其餘地標） | Codex 生成（AI），以台北 101 為範本 | 2026-11-20 | 依 OpenAI 使用條款 | |
| `characters/char*.png` | Codex 生成（AI） | 2026-11-20 | 依 OpenAI 使用條款 | 4 位候選人 |
| `generals/gen*.png` | AI 生成 | 2026-11-20 | 依該 AI 服務條款 | 12 位戰將，確切工具待補 |
| `cards/`、`ground/`、`icons/` | AI 生成 | 2026-11 | 依該 AI 服務條款 | 確切工具待補 |
| `style2/ground/*.png`（草地、道路、人行磚、河水、3 種樹） | Codex image_gen 生成，Pillow 轉成菱形和無縫 | 2026-11-26 | 依 OpenAI 使用條款 | 風格 2（測試中），風格參考是使用者用 GPT 重畫的地圖 |
| `style3/ground/*.png`（草地、道路、人行磚、河水、秋天的樹、街燈、矮樹叢） | Codex image_gen 生成（以原版地圖為底的概念圖拆成素材），Pillow 轉成菱形和無縫 | 2026-11-26 | 依 OpenAI 使用條款 | 風格 3：秋天的像素城市風（測試中）。使用者給的參考插畫是別人的作品，只學畫風，沒有放進遊戲、沒有照抄內容 |
| `style3/map_concept.jpg` | Codex image_gen 畫的風格 3 整張地圖概念圖，縮成 1708×1992、邊緣淡成水色 | 2026-11-26 | 依 OpenAI 使用條款 | 風格 5 直接當整張地面 |
| `style6/ground/*.png` | 原版 `ground/` 素材用 Pillow 降低飽和度和對比 | 2026-11-26 | 同原版 | 風格 6 |
| `style7/trees/*.png`（8 種樹） | Codex image_gen 畫在同一張圖再切開、去背、統一縮放；外框用 Pillow 加深 | 2026-11-27 | 依 OpenAI 使用條款 | 風格 7 |
| `style8/buildings/*.png`（8 個地標） | 使用者提供（用 GPT 畫），Pillow 去背、縮放 | 2026-11-29 | 依 OpenAI 使用條款 | 風格 8；原圖在使用者的 Google Drive（2026-11-29 加上 chief 地方勢力、office 服務處、site 平面停車場）；redhouse 紅樓改用 Codex image_gen 照使用者原圖、以 2:1 菱形底圖重畫的版本 |
| `fonts/Cubic_11.woff2` | 俐方體 11 號（Cubic 11） | | SIL OFL，見 `fonts/Cubic_11-OFL.txt` | 可商用 |
| `assets/mountains/*.png`（9 張：陽明山 4（文化大學、擎天崗的牛、有溫泉煙霧、沒有煙霧）、丘陵 3、貓空茶園 2（一張有貓空纜車）） | Codex image_gen 繪製（層次版風格；文化大學照真實的黃屋頂教學大樓＋淺藍玻璃橢圓體育館（大孝館），畫成遠景簡單色塊），去洋紅背景、縮成 384 寬、山腳淡出 | 2026-12-01 | AI 生成，上架前再確認使用條款 |
| 所有樹（`assets/ground/tree*.png`、`assets/style3,6/ground/tree*.png`、`assets/style7/trees/*.png`） | 2026-12-04 使用者覺得黑邊不自然：用程式拿掉外圍黑邊，裡面的黑線換成旁邊顏色稍暗（原圖備份在雲端暫存，git 歷史也有） | 2026-12-04 | 同原本來源 |
| `assets/style8/buildings/palace.png`（故宮）、`ferriswheel.png`（美麗華摩天輪） | 使用者用 GPT 畫（Google Drive「選戰大富翁/建築」），去白底、縮成 256 寬，量底座角位置（anchor）和 2:1 壓扁比例 | 2026-12-05 | 使用者提供 |
| `assets/style8/buildings/airport.png`（松山機場） | Codex image_gen 新流程：建築和地面分開畫、iso_fix 校正斜度、iso_ground_fit 貼到 2:1 菱形；2026-12-05 再請 Codex 改成粗像素（跟總統府同像素大小） | 2026-12-05 | AI 生成，上架前再確認使用條款 |
| 故宮、美麗華摩天輪粗像素版 | 使用者 GPT 原圖，請 Codex image_gen 改成跟總統府一樣的粗像素（底座約 190 格），去白底縮 256 寬 | 2026-12-05 | 使用者提供＋AI 修改 |
| 故宮、美麗華摩天輪、松山機場（最終版） | Codex image_gen 以 2:1 菱形底圖重畫（粗像素、建築不壓扁），飽和度用程式整張調到跟總統府、中正紀念堂平均一樣 | 2026-12-05 | 使用者原圖＋AI 修改 |
| `assets/style8/buildings/airport.png`、`ferriswheel.png`、`chief.png`、`nangangexpo.png`（松山機場、美麗華、里長格頭人厝、南港展覽館，2026-12-09 替換） | 使用者用 Nano Banana 畫（Google Drive「選戰大富翁/建築」），去白底、裁到底座左右角、縮成 512 寬；底座斜度量過都接近 2:1，只微壓 0.978 | 2026-12-09 | 使用者提供 |
| `assets/style8/buildings/` 16 張（大稻埕碼頭、台大、北投圖書館、政大、龍山寺、美麗華、北投溫泉博物館、士林夜市、總統府、市政府、故宮、行天宮、小巨蛋、關渡宮、迪化街、北美館，2026-12-10） | 使用者用 Nano Banana 畫（Google Drive「選戰大富翁/建築」），去白底、裁到底座左右角、縮成 512 寬，量底座角位置和 2:1 壓扁比例（迪化街底座 31°，壓 0.834） | 2026-12-10 | 使用者提供 |
| `assets/style8/buildings/` 12 張（圓山大飯店、士林官邸、饒河街夜市換新；新光三越、自來水博物館、大巨蛋、南港 LaLaport、北投溫泉、士林慈諴宮、台北表演藝術中心、指南宮、貓空茶坊是新地標，2026-12-10） | 使用者用 Nano Banana 畫（Google Drive「選戰大富翁/建築」），去白底、裁到底座左右角、縮成 512 寬，量底座角位置和 2:1 壓扁比例 | 2026-12-10 | 使用者提供 |
| `assets/style8/buildings/zoo.png`、`sunyatsen.png`、`bishan.png`（動物園、國父紀念館、碧山巖，2026-12-10）；`cityhall.png` 邊線加深 | 使用者用 Nano Banana 畫（Google Drive「選戰大富翁/建築」），處理方式同上；市政府用程式把原圖的線條（比周圍暗的像素）拉成深咖啡黑再縮小 | 2026-12-10 | 使用者提供 |
| `assets/bgblocks/block_a.png`、`block_b.png`、`block_c.png`（背景街區：老公寓、透天厝、公寓＋小公園，2026-12-24，測試用，遊戲還沒用到） | Codex 用 `image_gen` 畫，去白底；480×320，2×2 格菱形地面寬 400、中心在 (240, 194) |
