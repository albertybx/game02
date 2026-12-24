# 專案說明（給 Claude）

## 這個 repo 是什麼

這是使用者的遊戲專案範本（或從範本 `game-starter` 建立的遊戲專案）。`.claude/skills/` 裡有來自
[gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)
的 82 個遊戲開發 skill（3.0.1 版，2026-12-20 更新），加上一個 `router`。做遊戲相關的工作時，先用 `router` skill 挑出要讀的 skill，讀完再動手。

## 使用者

- 第一次用 AI 做遊戲，是程式新手。請用**繁體中文**、白話回覆，少用術語；非用不可時順便解釋一句。
- 常用手機在雲端 session 上操作，不一定有電腦在手邊。
- **能直接幫使用者做的事就直接做，不要叫使用者自己操作。**例如開新的雲端對話（用 `create_session`）、開 PR。只有真的做不到時（例如工具權限不允許建立新 repo、按 Merge 這類要本人決定的事），才說明原因並給最短的步驟或直接連結。
- 如果還沒決定引擎，用下面的方式建議：
  - 想快點看到成果、用手機或瀏覽器就能玩 → **Phaser**（網頁遊戲）。雲端可以直接測試，也能分享網址給別人玩。
  - 想認真做、以後上 Steam → **Godot**。要在電腦上裝 Godot 編輯器才能打開來玩、調整。
- 一開始先做很小、能玩的版本（例如 1 到 2 關），再慢慢加功能。

## Git 與分支

- 雲端 session 會把改動推到 `claude/` 開頭的工作分支。新的 session 讀的是 `main`。
- **使用者已經同意：改完、測試過之後，直接開 PR 並合併到 `main`，不用再詢問。**合併後等 GitHub Pages
  更新完成，再告訴使用者新版已上線、版本號是多少。
- 跟使用者解釋分支時，可以用「影印一份設計圖來改，改好再謄回正式圖」的比喻，使用者之前聽得懂。

## 更新 skill

`.claude/skills/` 是建立 repo 當下從範本複製過來的，不會自動更新。使用者想更新時，從上面的上游 repo
取最新版，覆蓋 `.claude/skills/`，並保留 `.claude/skills-license/` 裡的授權檔，以及我們自己寫的
`.claude/skills/taipei-art-pipeline/`（上游沒有，覆蓋時不要刪掉）。
另外 `.claude/skills/nano-banana-parallax/` 來自 Google 的 [google-gemini/demolab](https://github.com/google-gemini/demolab)（Apache-2.0，授權檔在 `.claude/skills-license/nano-banana-parallax-LICENSE`），覆蓋時也要保留。
它用 Nano Banana 3 直接生透明背景的圖（`scripts/layer_pipeline.mjs generate`，要先在 scripts 裡 `npm ci`）。
**目前不能用**：雲端環境的 Gemini 金鑰是免費版（Nano Banana 3 免費額度 0），而且只開放 OpenAI 相容的連線；要使用者給一把有開付費、沒限制用途的金鑰才行（2026-12-10 測試）。

## 發佈新版（這個遊戲專案）

- 遊戲網址：https://albertybx.github.io/game02/ （GitHub Pages，合併到 `main` 後一兩分鐘自動更新）
- **每次改遊戲都要把 `index.html` 裡的 `window.GAME_VERSION` 改成新的版本號**（例如 `2026.11.20-3`），
  不然手機瀏覽器會沿用舊的暫存檔，看不到新版。標題畫面左上角會顯示版本號，方便使用者確認。

## 遊戲現況（給接手的對話串）

「台北政壇大富翁」：Phaser 4 像素風、斜 45 度地圖的台灣政治大富翁，手機直版、電腦橫版都能玩。規則、玩法說明看 `README.md`，遊戲裡的「選戰指南」（`src/guide.js`）也有完整規則。

| 檔案 | 內容 |
|---|---|
| `src/newmap.js` | 新台北岔路地圖資料（由 `tools/mapgen/new_map.json` 用 `python3 tools/mapgen/export_js.py` 產生，不要手改） |
| `src/data.js` | 所有數字和資料：`GAME_RULES`、`GENERAL_RULES`、地圖 `MAP_LAND`／`MAP_ROUTE`／`TILES`（78 格）、地標、戰將、任務、卡片 |
| `src/game.js` | 遊戲流程（`playTurn`、`walk`、`resolveTile`、擲骰前行動 `preRoll`）、地圖繪製、電腦判斷（`cpu*`） |
| `src/generals.js` | 戰將：招募、登門拜訪、任務、駐守、拔樁戰、辯論、神秘的金援 |
| `src/hud.js` | 畫面上的介面：玩家卡、骰子、訊息、事件框、即時民調、紀錄 |
| `src/title.js` | 首頁：選角色、人數、玩法、回合數、設定 |
| `src/common.js`／`src/music.js` | 共用工具、音效、背景音樂（自己合成，不用 Phaser 的聲音） |
| `docs/` | 之前的分析報告（金錢流量、任務平衡、難度設計意見） |
| `tools/balance.js` | 平衡測試：用真正的遊戲讓 4 位電腦對打，記錄錢和支持者從哪來 |
| `assets/ASSETS.md` | 每張素材的來源和授權紀錄，換圖或加圖時要補一行 |
| `tools/ask_gemini.py` | 請 Gemini 讀遊戲程式回答問題：`python3 tools/ask_gemini.py "問題" 輸出.md`（金鑰在雲端環境的網路密鑰裡，代理自動加上） |

**測試方式**：在 repo 根目錄 `python3 -m http.server 8123`，用 Playwright 開 `http://localhost:8123/index.html`，
分別用 iPhone 13 模擬和 1440×860 桌機各測一次並看截圖。平衡測試：`node tools/balance.js 名稱 8 30 all 0 8`
（8 場、30 回合，會用到上面的本機伺服器），再 `python3 tools/balance_report.py tools/res_名稱.json`。

**畫圖、換圖**：先讀 `.claude/skills/taipei-art-pipeline/SKILL.md`。重點：請 Codex 用 `image_gen` 畫（不要寫程式一格一格畫，試過效果很差），
建築要對齊 2:1 菱形地磚，一定要縮到遊戲實際大小給使用者看。
**新建築一律「建築和地面分開畫」**（SKILL.md 三之二）：AI 同一張圖裡地面和建築的斜度會不一樣，所以建築單獨畫→`iso_fix.py` 校正斜度→地面也請 Codex 單獨畫→`iso_ground_fit.py` 貼到 2:1 菱形再疊建築。不要用程式排地磚和物件（使用者覺得呆板），也不要局部變形圖片（會扭曲）。

**風格切換（測試中）**：網址加 `?style=2`～`?style=8` 就換成新風格（`src/style.js`）。新圖放 `assets/style2/`、`assets/style3/`，
檔名和原本一樣，並登記在 `STYLE_FILES`；沒登記的照用原本的圖。地圖顏色、邊線、樹的多寡在 `MAP_STYLES`。改程式時每種風格都要測，原本的風格不能變。
- **預設（沒加 ?style）＝風格 8**（使用者 2026-12-05 決定）。`?style=1`＝原版地面＋風格 8 的樹和地標，`?style=0`＝完全原版。
- **預設地圖＝新台北地圖**，開局時照真實位置的地標全部蓋好、沒有主人（`GAME_RULES.newMapAllBuilt`）；每區 2 塊「未定」維持空地。
- 風格 2：灰綠柔和（使用者用 GPT 重畫的地圖當參考），深色細邊線。目前先放在旁邊。
- 風格 3：秋天的像素城市風（使用者給了一張斜角像素城市插畫當參考；Codex 以原版地圖畫概念圖再拆成素材，只學畫風）。
  之前的「粉嫩＋漫畫粗邊線」版本使用者不要，已經換掉。
- 風格 4：和風格 3 同一套素材（`STYLE_DIR` 指到 `assets/style3/`），改成深色邊線、各區之間不畫線。使用者比較喜歡深色邊線，風格 3 淺色版先保留。
- 風格 5：直接把 Codex 的風格 3 概念圖（`assets/style3/map_concept.jpg`）當整張地面，不再用程式拼格子、畫邊線和樹。
  使用者覺得程式加的邊線不自然、樹和路燈比例怪。概念圖和遊戲格子對齊過（道路、空地位置都對得上）；
  圖的邊緣淡成水的顏色，外面的水用純色（`MAP_STYLE.ground`、`waterColor`）。缺點：改地圖形狀就要重畫整張圖。拉近會糊（原圖解析度不夠，Codex 試過放大重畫也救不回來）。
- 風格 6：使用者覺得原版拉近最清楚，只是太鮮豔、樹的比例不一致。原版素材降飽和度放在 `assets/style6/`，
  各區顏色往灰綠拉（`SOFT_TINTS`），三種樹用同一個縮放比例（`treeScale`）、隨機大小變化縮小（`treeJitter`）。
- 風格 7：風格 6＋Codex 新畫的 8 種樹（`assets/style7/trees/`：圓樹、柏樹、灌木、椰子樹、開花樹、櫻花、油桐花、落羽松），
  照總統府參考圖加深色外框（#09090a，飽和度提高 35%），8 棵畫在同一張圖再切開，像素大小一致。
  邊緣整理過：先把 AI 原圖縮成「1 格＝1 像素」、整理色盤，再重新描 1 格連續外框、補洞、去刺，最後整數倍放大 3 倍（AI 圖直接縮放會讓外框破碎）。樹的種類和出現機率在 `MAP_STYLES[7].trees`。
- 風格 8：風格 7＋使用者自己（用 GPT）畫的 8 個地標（`assets/style8/buildings/`：台北車站、總統府、中正紀念堂、龍山寺、紅樓、剝皮寮、霞海城隍廟、101）。
  原圖在使用者的 Google Drive 資料夾，去白底後用底座菱形的寬度縮到 256 寬；其他地標還是原本的圖（`STYLE8_BUILDINGS`）。
  另外換了：里長格＝地方勢力豪宅（chief）、空地第 1 階段＝平面停車場（site，原本是工地）、第 2 階段＝服務處（office）；
  這三張有整塊地基，風格 8 用 `fullTileBuildings` 讓它們跟地標一樣鋪滿一格。
  對齊方式：每張量出底座左右兩角在圖片高度的位置（`STYLE8_ANCHORS`）對準地磚左右兩角，並把底座壓成剛好 2:1（`STYLE8_SQUASH`）。
  西門紅樓的原圖底座太高（1.49:1），改用 Codex 照 2:1 菱形底圖重畫的版本（不用壓）。以後請 GPT 畫新建築時，給它 2:1 菱形底圖。
  像素粗細：每張 GPT 圖的像素格大小不同（底座約 170～350 格寬）。試過用程式統一成 192／128 格，會變糊變暗，使用者決定先維持原樣；
  以後新畫的建築請 GPT 畫成「底座約 192 格寬」的規格，差太多的再請 Codex 照規格重畫。
  **建築圖存成 512 寬**（2026-12-07 起）：電腦放大到最大時 256 寬會糊。舊的 256 寬建築等畫風全部定案後再一起補成 512（原圖在使用者的 Google Drive）。
**縮放畫法**：預設用混色的平滑模式（`src/boot.js`，`pixelArt: false`），縮放、移動時格點不會跳；`?smooth=0` 改回像素模式。試過「縮放固定幾段」，使用者覺得沒差，已撤回。
**高解析度（2026-12-07 起預設，`?hd=0` 關掉）**：照每支手機螢幕實際點數畫（`RS` 在 `src/common.js`，最多 2.5 倍，畫布最多約 240 萬點（電腦橫版 130 萬點，200 萬點以上使用者覺得延遲）`MAX_CANVAS_PIXELS`；`?px=` 可測試上限）；畫布放大 RS 倍、各場景鏡頭 zoom 乘 RS、文字 setResolution(RS)，版面座標還是 W×H。用到 `cam.zoom` 的地方要記得除以 RS。
**新台北地圖的山**（`drawMountains`，只在新地圖）：Codex 畫的山一座一張（`assets/mountains/`、`MOUNTAIN_IMAGES`／`MOUNTAIN_ANCHORS` 在 `src/style.js`），去洋紅背景、山腳淡出、疊上該區顏色。
陽明山是圓潤的火山（文化大學、擎天崗的牛各只放一次；北投最左邊用沒有溫泉煙的 yangming_4），內湖北邊、南港、信義東邊、文山的丘陵只放在跟新北交界 3 格內（基隆河兩岸是平原不放），
貓空纜車（tea_2）由北往南上山，文山放不下就放在文山旁邊的新北。台北市外面是新北陸地（`NEW_MAP.outside`），用白色市界線分開。
兩種都只換了地面（草地、道路、人行磚、河水、樹、各區顏色、海岸），建築、角色還是原本的。

**背景測試頁（2026-12-24，`ground-test.html`）**：使用者要的是「熱鬧但有留白」。試過的結果：淡色灰色＝像褪色，不要；一格塞 8 棟小房子鋪滿＝太密、太亂，不要；
現在是一格一棟大房子、房子上下左右不相鄰、剩下的空格約 4 成完全留白、地面素色沒有格線，種類要多（學校、公園等），地標放大 1.4 倍（`LANDMARK_ZOOM`）。
圖由 `python3 tools/cityart/tiles.py assets/cityblocks [名稱…]` 產生（`vox.py`＝小方塊蓋模型再拍成像素圖，斜度一定是 2:1；1 格＝96×96 個方塊；深色細邊線配合角色），擺放規則、各區偏好在 `src/citytest.js`。
圖存原始大小（1 格 192 寬），遊戲裡拉近時自動換成 3 倍放大的清楚版；不要用 `keepStatic`（併進大圖會糊）。
也試過用同一方法重畫地標（分支 `claude/landmark-trial`），比現有地標粗糙，建議保留現有地標。只有 `window.GROUND_TEST` 才會啟用，使用者滿意後才搬進正式遊戲。

**還沒決定的事**：
- 新地圖（真實台北＋岔路）：已做成可選的第二張地圖（設定裡「地圖」），規則見 `docs/新地圖-規則決定.md`。程式用路網：`ROUTE.next/prev`（data.js）、`exits/aheadPath/junctionOptions/chooseExit`（game.js）；經典地圖也走同一套（next＝下一格）。2026-12-05 起預設改成新地圖（`title.js` 的 `newMapDefault` 讓舊玩家也換一次）。
- 使用者自己的點子筆記（台灣元素、地標戰、大車掃、電視辯論單挑、歷史卡牌、19 張政策牛肉名稱）：`docs/使用者點子-選戰遊戲.md`。
- 轉蛋／政策牛肉／道具：三方意見在 `docs/轉蛋道具-Codex.md`、`docs/轉蛋道具-Gemini.md`，Claude 的意見在對話裡，使用者還在決定。
- 神明：Claude 和 Codex 各提過方案（王船、城隍爺、關帝廟擲筊、媽祖…），使用者還在決定。
- 難度：使用者還在考慮。A＝照 Codex 只改電腦判斷（`docs/難度設計-Codex意見.md`）；B＝A 再加上困難模式公開的小優勢（例如電腦多 300 位支持者）；C＝先不做。難度要放在首頁「設定」視窗。
- 電腦玩家目前不會選「政府標案」任務。

## 請其他 AI 一起給意見

- 使用者用代號點名：**#C = Claude（你）**、**#X = Codex**、**#G = Gemini**。例如「#C #X 給意見」就是你和 Codex 各給一份；只寫 #C 就是只要你做。
- 使用者常說「你和 Codex（或 Gemini）各自給意見」：自己想一份，也請它們各想一份，再整理比較。
- **Codex**：雲端環境開機時會裝好 `codex`（已登入）。把要讀的檔案複製到暫存資料夾，寫好 `TASK.md`，執行 `codex exec --skip-git-repo-check -s workspace-write "請讀 TASK.md 並完成裡面的任務。"`，請它寫 `codex_report.md`。
- **Gemini**：用 `tools/ask_gemini.py`（預設 gemini-3-flash-preview，免費版可用；忙線會自動換模型）。

## 多個對話串一起做

- 每個對話串開始工作前先拉最新的 `main`，用**自己的分支**（例如 `claude/難度`、`claude/新地圖`），不要共用分支。
- 一次只做一件事，做完、測試完就開 PR 合併，盡量不要讓分支放很久，減少互相衝突。
- 合併前如果 `main` 已經被別的對話串更新，先把 `main` 合併進自己的分支再測一次。
  最常衝突的是 `index.html` 的 `GAME_VERSION`：用當天日期、比 `main` 上的號碼再多 1。
- 兩個對話串不要同時大改同一個檔案的同一塊（例如都在改 `src/game.js` 的 `playTurn`），使用者分派工作時可以提醒。
