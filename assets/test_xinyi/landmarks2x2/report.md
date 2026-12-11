# 台北地標重畫

三張皆以內建 image_gen 繪製，輸出為寬 1024 px 的白底 PNG。匯出時將外圍底色統一為純白，以最近鄰縮放保留像素邊緣，並分段調整市政府與大巨蛋的垂直比例，讓地基貼近 2:1。

以地基左右外框尖角的水平距離為 W，由兩角平均高度量至建築最高點。後角被建築遮住，表中的菱形寬高比以左右角至前角的垂直距離乘二估算。左右角高差約 0–1 px。成圖目視檢查無文字、標誌、浮水印、樹、人或車。

| 圖檔 | 地基 W | 建築高度 | 高度 ÷ W | 菱形寬高比 | 造型與取捨 |
| --- | ---: | ---: | ---: | ---: | --- |
| [台北 101](taipei101.png) | 998 px | 約 2064 px | **2.07** | 1.99:1 | 八節藍綠竹節、尖塔和右側裙樓構成全圖最高的輪廓，裙樓轉角仍有少量深色接地描邊。 |
| [台北市政府](cityhall.png) | 975 px | 約 569 px | **0.58** | 2.00:1 | 米白雙十量體和中央凹入入口約為街屋的兩倍高，前緣的鋪面留得較寬，樓層以窗列概括。 |
| [台北大巨蛋](dome.png) | 983 px | 約 352 px | **0.36** | 1.98:1 | 用高度區間低端保留銀白扁圓屋頂與環狀藍玻璃的寬闊輪廓，入口雨棚仍偏正視。 |

像素顆粒以參考圖的視覺效果為準，各圖的局部像素階梯大小略有差異。

<details>
<summary>採用版本的 image_gen 提示詞</summary>

### 台北 101

Generate one new standalone game sprite, true 2:1 dimetric pixel art, pure white (#FFFFFF) backdrop. Use the local reference pictures for the architecture, pixel treatment and (red drawing) exact diamond geometry. Omit the red guides from output. Crisp hard square pixels, about 390 logical pixels per diamond width, bold near-black stepped outlines, bright daylight, left faces lighter than right. Ground is a single flat pale gray paved 2×2 map tile, a true diamond: its left/right tips are at the same y, its front tip is precisely W/4 lower, its rear tip W/4 higher, axes ±26.565°; no platform thickness. No trees, landscaping, furniture, people, cars, cast shadows, labels, letters, logos or watermark. Keep all tips and silhouette fully in frame. Taipei 101, slender blue-green tower with exactly eight stacked flared bamboo sections above its wider tapering lower shaft, fine gold trim, spire, and an attached low glass podium. Extremely tall narrow composition 1024×2560; diamond W about 940 display px, midpoint y about 2260, spire tip y about 240 for a rise of 2.15 W. Most of the diamond stays open and paved.

### 台北市政府

Standalone game asset, bright crisp squared pixel art with chunky stepped black outlines, pure white background, directional upper left lighting, flat light gray paving only, no cast shadows, vegetation, cars, people, text, signage or logos. Redraw Taipei City Hall, preserving the old reference's unmistakable diagonal viewing angle, ivory long rectangular approximately 12-story wings and recessed central courtyard entrance. Mandatory camera alignment: ALL wing exterior wall and roof edges recede diagonally at either +26.565 or -26.565 degrees, with vertical columns. No front-on facade, no horizontal roof edges, no front-facing symmetry. Two familiar perpendicular wings in a Double Ten plan. Put centered on exact diamond paved ground with canvas 1024×960. Geometric screen coordinates left (42,620), right (982,620), front (512,855), back (512,385, occluded). Tallest roof corner near y=38 so (620−38)/940 = 0.62. Its roof is markedly higher than the ground tile is deep. Building covers much of the land with a clearly visible uninterrupted paving border. The reference iso guide is for projection only, omit red.

### 台北大巨蛋

Edit this existing game sprite of Taipei Dome. Preserve the silver ribbed stadium, the cyan glass, white background, pixel art and BLACK TILE OUTLINE. Flatten the pointed roof crown into a gently rounded shallow ellipse WITHOUT LOWERING THE ROOF'S HIGHEST PIXEL: raise its left and right shoulders to near the level of the center. Bring the pavement's front (bottom) diamond tip UP around 40 pixels on the original 1463px wide image to make a perfect 2:1 diamond while retaining left and right tips at the same y. Preserve the ratio of roof height to ground width, 0.36. Fix paving seams to run along the diagonal tile edges. Pure white background and flat neutral light gray paving only. No trees, cars, furniture, people, cast shadows, logos, symbols or text.

</details>

