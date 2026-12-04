#!/usr/bin/env python3
"""把 tools/mapgen/new_map.json 轉成遊戲讀的 src/newmap.js（改了 new_map.json 就重跑一次）。
用法：python3 tools/mapgen/export_js.py"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
d = json.load(open(os.path.join(ROOT, 'tools/mapgen/new_map.json'), encoding='utf-8'))
tiles = [{k: t[k] for k in ('col', 'row', 'type', 'district', 'loop', 'next', 'prev') if k in t} | ({'junction': t['junction']} if t.get('junction') else {}) | ({'quiz': True} if t.get('quizSlot') else {}) | ({'bridge': t['bridge']} if t.get('bridge') else {}) | ({'landmark': t['landmark']} if 'landmark' in t else {}) for t in d['tiles']]
out = {'junctions': d['junctions'], 'spawn': d['spawn'], 'tiles': tiles, 'land': d['land'], 'rivers': d['rivers'], 'outside': d.get('outside', [])}
with open(os.path.join(ROOT, 'src/newmap.js'), 'w', encoding='utf-8') as f:
    f.write('// 新台北岔路地圖（自動產生，不要手改）：python3 tools/mapgen/export_js.py\n')
    f.write('// tiles[i]：col/row 座標、type 種類、district 區、loop（outer 外圈／short1、short2 捷徑）、next 順向下一格、prev 逆向下一格（路口有兩個，第一個是預設）\n')
    f.write('const NEW_MAP = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('ok', len(tiles))
