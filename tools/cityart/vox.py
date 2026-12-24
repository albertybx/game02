"""小方塊（voxel）街區產生器：先用小方塊蓋出立體模型，再用 2:1 斜角、同一個陽光方向拍成像素圖。
一格地圖 = 96×96 個方塊 = 圖上 192×96 像素。看得到的牆是 +x（右下）和 +y（左下）。"""
import numpy as np
from PIL import Image

T = 96


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Vox:
    def __init__(self, n=1, h=84, seed=1):
        self.n, self.S, self.H = n, int(T * n), h
        self.c = np.zeros((self.S, self.S, h, 3), np.uint8)
        self.o = np.zeros((self.S, self.S, h), bool)
        self.g = np.zeros((self.S, self.S, h), bool)  # 玻璃、燈：不太受陰影影響
        self.r = np.random.default_rng(seed)

    def box(self, x, y, z, w, d, h, col, glow=False):
        x0, y0, z0 = max(0, int(x)), max(0, int(y)), max(0, int(z))
        x1, y1, z1 = min(self.S, int(x + w)), min(self.S, int(y + d)), min(self.H, int(z + h))
        if x1 <= x0 or y1 <= y0 or z1 <= z0:
            return
        s = np.s_[x0:x1, y0:y1, z0:z1]
        self.o[s] = True
        self.c[s] = rgb(col) if isinstance(col, str) else col
        self.g[s] = glow

    def clear(self, x, y, z, w, d, h):
        self.o[int(x):int(x + w), int(y):int(y + d), int(z):int(z + h)] = False

    def mask(self, m, z, h, col):
        """m：S×S 的布林圖，長出 h 高"""
        for k in range(z, min(self.H, z + h)):
            self.o[:, :, k] |= m
            self.c[:, :, k][m] = rgb(col)

    def xy(self):
        return np.mgrid[0:self.S, 0:self.S]

    def disc(self, cx, cy, r, z, h, col, ry=None):
        X, Y = self.xy()
        self.mask(((X - cx) / r) ** 2 + ((Y - cy) / (ry or r)) ** 2 <= 1, z, h, col)

    def speck(self, x, y, w, d, z, cols, p):
        """地面灑一點雜色"""
        for i in range(int(x), int(min(self.S, x + w))):
            for j in range(int(y), int(min(self.S, y + d))):
                if self.o[i, j, z] and self.r.random() < p:
                    self.c[i, j, z] = rgb(cols[self.r.integers(len(cols))])

    def blob(self, cx, cy, cz, rx, rz, cols, p=1.0):
        """樹葉球：外圈隨機咬掉幾塊，亮暗用三種顏色"""
        R = int(rx + 2)
        for i in range(int(cx) - R, int(cx) + R + 1):
            for j in range(int(cy) - R, int(cy) + R + 1):
                if not (0 <= i < self.S and 0 <= j < self.S):
                    continue
                for k in range(int(cz - rz - 1), int(cz + rz + 2)):
                    if not 0 <= k < self.H:
                        continue
                    q = ((i - cx) / rx) ** 2 + ((j - cy) / rx) ** 2 + ((k - cz) / rz) ** 2
                    if q <= 1 - 0.28 * self.r.random():
                        self.o[i, j, k] = True
                        t = (k - cz) / rz * 0.55 + (i + j - cx - cy) / rx * -0.12 + self.r.random() * 0.7 - 0.35
                        self.c[i, j, k] = rgb(cols[0] if t > 0.3 else cols[1] if t > -0.25 else cols[2])

    def render(self, outline=True, shadow=False, ink=0):
        """ink：0＝柔和細線，1＝漫畫細黑線（背景），2＝漫畫粗黑線（地標）"""
        S, H = self.S, self.H
        W, HH = 2 * S, S + H
        # 每個像素一條視線：畫面 u=x-y、v=(x+y)/2-z；往前走 (-1,-1,-1)
        U, V = np.meshgrid(np.arange(W) - S + 0.5, np.arange(HH) - H + 0.5)
        U, V = U.ravel(), V.ravel()
        # 從 z=H 開始
        s0 = 2 * (V + H)
        px, py, pz = (s0 + U) / 2, (s0 - U) / 2, np.full(U.shape, float(H))
        N = len(U)
        hit = np.zeros(N, bool); face = np.zeros(N, int); dep = np.full(N, 1e9); vox = np.zeros((N, 3), int)
        ix, iy, iz = np.floor(px).astype(int), np.floor(py).astype(int), np.full(N, H)
        tx, ty, tz = px - ix, py - iy, np.zeros(N)  # 走到下一個平面的距離
        for _ in range(3 * (H + 1)):
            m = np.argmin(np.stack([tz, tx, ty]), 0)
            t = np.choose(m, [tz, tx, ty])
            iz = np.where(m == 0, iz - 1, iz); tz = np.where(m == 0, tz + 1, tz)
            ix = np.where(m == 1, ix - 1, ix); tx = np.where(m == 1, tx + 1, tx)
            iy = np.where(m == 2, iy - 1, iy); ty = np.where(m == 2, ty + 1, ty)
            ins = (~hit) & (ix >= 0) & (ix < S) & (iy >= 0) & (iy < S) & (iz >= 0) & (iz < H)
            q = np.where(ins)[0]
            q = q[self.o[ix[q], iy[q], iz[q]]]
            hit[q] = True; face[q] = m[q]; dep[q] = t[q]
            vox[q, 0], vox[q, 1], vox[q, 2] = ix[q], iy[q], iz[q]
        col = np.zeros((N, 3)); h = np.where(hit)[0]
        x, y, z = vox[h].T; f = face[h]
        base = self.c[x, y, z].astype(float); glow = self.g[x, y, z]
        nx, ny, nz = x + (f == 1), y + (f == 2), z + (f == 0)  # 面外側的那一格

        def occ(a, b, c):
            ok = (a >= 0) & (a < S) & (b >= 0) & (b < S) & (c >= 0) & (c < H)
            r = np.zeros(len(a), bool); r[ok] = self.o[a[ok], b[ok], c[ok]]
            return r
        # 陽光從左前上方（+y 那側偏 -x）照過來：左下的牆亮、右下的牆暗
        L = np.array([-0.42, 0.55, 0.95])
        sh = np.zeros(len(h), bool)
        for s in range(1, 100 if H < 110 else H):
            sh |= occ(np.floor(nx + .5 + L[0] * s).astype(int), np.floor(ny + .5 + L[1] * s).astype(int), np.floor(nz + .5 + L[2] * s).astype(int))
        # 角落變暗
        ao = np.zeros(len(h))
        for r in (1, 2, 4):
            for a, b, c in ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r)):
                ao += occ(nx + a, ny + b, nz + c)
        lit = np.choose(f, [1.08, 0.70, 0.95])
        light = np.where(sh | (f == 1), 1, 1) * lit
        light = np.where(sh & (f != 1), lit * 0.68, light)
        light *= 1 - 0.022 * ao
        light = np.where(glow, np.maximum(light, 0.92), light)
        warm = np.where(((sh) | (f == 1))[:, None], [0.94, 0.97, 1.10], [1.04, 1.0, 0.93])
        col[h] = base * light[:, None] * warm
        img = col.reshape(HH, W, 3); D = dep.reshape(HH, W); M = hit.reshape(HH, W); F = np.where(hit, face, -1).reshape(HH, W)
        Z = np.where(hit, vox[:, 2], -1).reshape(HH, W)
        if outline:
            dark = np.zeros((HH, W), bool); hi = np.zeros((HH, W), bool)
            P = np.pad(D, 1, constant_values=1e9)
            for a, b in ((0, 1), (2, 1), (1, 0), (1, 2)):
                nb = P[a:a + HH, b:b + W]
                dark |= M & (Z > 1) & (nb - D > 5) & (nb < 1e8)
                dark |= M & (Z > 1) & (nb >= 1e8)
            # 屋簷、牆角的亮邊：上面是頂面、下面是牆
            dn = np.vstack([F[1:], np.full((1, W), -1)])
            hi = (F == 0) & (dn > 0) & (Z > 1)
            img[hi] = img[hi] * 1.10 + 6
            if not ink:
                img[dark] = img[dark] * 0.46 + np.array([14, 8, 10])
            else:
                # 飽和、對比高一點，接近角色的漫畫上色
                g = img.mean(2, keepdims=True); k = 1.22 if ink == 1 else 1.3
                img = (g + (img - g) * k - 128) * 1.06 + 130
                # 牆角（左牆、右牆交界）和屋簷下面一條線
                rt = np.hstack([F[:, 1:], np.full((HH, 1), -1)]); up = np.vstack([np.full((1, W), -1), F[:-1]])
                near = np.abs(np.hstack([D[:, 1:], np.full((HH, 1), 1e9)]) - D) < 3
                corner = M & (Z > 1) & (F == 2) & (rt == 1) & near
                img[corner] *= 0.55
                img[dark] = np.array([34, 24, 34]) if ink == 2 else img[dark] * 0.18 + np.array([34, 24, 32])
                if ink == 2:  # 外輪廓再加粗一圈：畫在物件外側
                    solid = M & (Z > 2)
                    PD = np.pad(D, 1, constant_values=1e9); PS = np.pad(solid, 1)
                    fat = np.zeros((HH, W), bool)
                    for a, b in ((0, 1), (2, 1), (1, 0), (1, 2)):
                        nd = PD[a:a + HH, b:b + W]; ns = PS[a:a + HH, b:b + W]
                        fat |= ns & (D - nd > 14)
                    img[fat] = np.array([34, 24, 34]); M = M | fat
        out = np.zeros((HH, W, 4), np.uint8)
        out[..., :3] = np.clip(img, 0, 255); out[..., 3] = M * 255
        if shadow:  # 沒有地面的圖：把落在地上的影子畫成半透明
            v0 = V + 0.0; gx, gy = np.floor(v0 + U / 2).astype(int), np.floor(v0 - U / 2).astype(int); gs = np.zeros(N, bool)
            for s in range(1, 60):
                gs |= occ(np.floor(gx + .5 + L[0] * s).astype(int), np.floor(gy + .5 + L[1] * s).astype(int), np.full(N, int(L[2] * s)))
            gs = gs.reshape(HH, W) & ~M
            out[gs] = (30, 60, 30, 95)
        return Image.fromarray(out)
