// =====================================================================
// 啟動：先等像素字型載入，再開遊戲
// =====================================================================
function startGame() {
  if (window.__game) return;
  window.__game = new Phaser.Game({
    type: Phaser.AUTO,
    parent: 'game',
    width: Math.round(W * RS), // 高解析度測試（?hd=1）時畫布比較大，見 common.js 的 RS
    height: Math.round(H * RS),
    backgroundColor: '#1d2b53',
    // 縮放用「混色」的平滑模式（2026-12-07 起預設；縮放、移動時像素格點不會跳）
    // 網址加 ?smooth=0：改回「挑最近的像素」的像素模式（邊緣銳利，但縮放時格點會跳）
    ...(new URLSearchParams(window.location.search).get('smooth') === '0' ? { pixelArt: true } : { pixelArt: false, antialias: true }),
    audio: { noAudio: true }, // 遊戲聲音都是自己合成的（common.js、music.js），不用 Phaser 的聲音，免得搶走手機的音樂
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
    scene: [TitleScene, GameScene, HudScene],
  });
}

if (document.fonts && document.fonts.load) {
  Promise.race([
    document.fonts.load('24px Cubic11', '台北大富翁$0123'),
    new Promise((r) => setTimeout(r, 3000)),
  ]).then(startGame, startGame);
} else {
  startGame();
}

// 聲音解鎖：瀏覽器只在使用者「點完」（手指放開、滑鼠放開、按鍵）的當下允許開始發聲。
// 在整個網頁上監聽，點畫面任何地方都能開啟音樂和音效。
['pointerup', 'touchend', 'mouseup', 'click', 'keydown'].forEach((ev) => {
  document.addEventListener(ev, () => Sfx.unlock(), { capture: true, passive: true });
});
// 切到別的 App 再回來時，iPhone 會暫停聲音；回來後點一下就會恢復

// 在標題畫面轉螢幕（直↔橫）時，重新整理換成對應的版面；遊戲進行中不打斷
window.addEventListener('resize', () => {
  const nowLandscape = window.innerWidth > window.innerHeight * 1.05;
  if (nowLandscape === LANDSCAPE || !window.__game) return;
  if (window.__game.scene.isActive('title')) location.reload();
});
