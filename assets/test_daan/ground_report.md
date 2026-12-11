# 大安區城市地面製作與檢查

| 檔案 | 構圖 | 道路出口檢查 |
| --- | --- | --- |
| [ground_1.png](ground_1.png) | 公園有涼亭和彎曲步道，前景是三間黑瓦木造宿舍。道路有淺色路緣。 | 雙黃線通到兩端。右下出口附近的路緣略收窄，雙黃線偏向下角。 |
| [ground_2.png](ground_2.png) | 公園留出較大的草地，老樹立在三間木造宿舍之間。街屋集中成幾組。 | 兩端路面與標線皆到達接縫。右下雙黃線比第一版更接近底圖出口中央。 |

## 對位與驗收

- 兩版都是 1024 × 1024 PNG，地面沿用 `daan_guide.png` 的 2:1 菱形，四角約在 (14, 512)、(512, 263)、(1010, 512)、(512, 761)。以原底圖為遮罩，逐像素確認外側為純白。
- 道路依底圖走過五段直路及四個轉角。兩版皆有雙黃線、兩條白虛線和兩側人行空間。畫面對位使用左上出口約 (162, 438) 至 (236, 401)，右下出口約 (678, 678) 至 (752, 641)。對位後路緣仍有局部寬度差異；尚未做信義區並排拼接驗證。
- 三塊淺冷灰廣場按底圖頂點對位，中心約在 (198, 512)、(696, 447)、(733, 576)。已目視確認三塊廣場內部留空，鋪面接到周圍人行區。
- 以內建 image_gen 編輯大安區底圖，並參照信義區地面原圖、定案冷灰版本和總統府像素圖。初稿出口偏移，重畫後以整張圖的座標對位輸出，再以 image_gen 修復貼邊時被裁到的屋頂和街道物件。程式只用於整張圖的對位、裁邊和輸出檢查。

## 兩版最後一輪 image_gen 提示詞

**第一版**

> Edit the first picture, an isometric pixel art city ground tile already registered to the exact layout. Apply ONLY the following local corrections. Restore the tops of the houses and trees clipped by the two far diagonal edges by making those edge buildings and trees slightly smaller and shifting them inward just enough to fit completely inside the existing diamond. Keep bus shelter entirely inside the lower right diagonal. Keep all terrain and pixels inside original diamond and use pure white outside. Keep the exact road geometry, the exact roadway mouths where they meet tile edges, the three empty plazas exactly in position, the four vertices exactly in place, all on the same framing. Keep the cool-gray tile pavement and chunky pixel aesthetic, no text. The second picture is the exact ground alignment reference, preserve it.

**第二版**

> Repaint the attached cool-gray Daan city tile with the same exact layout and camera. Fix clipped shops and trees by restoring their tops and making these sprites a bit smaller or setting them slightly farther inside the ground diamond, so that they are all fully intact. Keep the dark asphalt where it is and round the four sharp corners very slightly. Preserve the entire pavement, five road legs, width, edge openings all the way to both diagonal edges with an open cut, and the three bare plaza footprints exactly. Preserve the cool gray sidewalk, green park, and front enclosed cluster of dark timber Japanese houses. Keep the outer four corners in place, all objects fit inside, pure white everywhere outside the diamond. Crisp chunky pixels, no text. Second image is geometry reference only.
