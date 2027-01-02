"""Optional review of projected regions. No writes to input or result pixels."""
import html
import math
import re
import numpy as np
from PIL import Image


def regions(cfg):
    items = cfg.get('review_regions', [])
    if not isinstance(items, list) or len(items) > 64:
        raise ValueError('复核区域需为数组，最多 64 项')
    keys = set()
    for r in items:
        if not isinstance(r, dict) or set(r) != {'id', 'name', 'kind', 'box'}:
            raise ValueError('复核区域字段不完整')
        key, name, box = r['id'], r['name'], r['box']
        if not isinstance(key, str) or not re.fullmatch('[A-Za-z0-9_-]{1,48}', key) or key.lower() in keys:
            raise ValueError('复核区域编号无效或重复')
        keys.add(key.lower())
        if not isinstance(name, str) or not name.strip() or len(name) > 72:
            raise ValueError('复核区域名称无效')
        if r['kind'] not in ('sill', 'warm', 'manual'):
            raise ValueError('未知复核类型')
        if not isinstance(box, list) or len(box) != 4 or not all(
                type(t) in (int, float) and 0 <= t <= 1 and math.isfinite(t) for t in box):
            raise ValueError('区域坐标应在 0 与 1 之间')
        x, y, u, v = box
        if not (x < u and y < v):
            raise ValueError('复核框为空或坐标顺序错误')
    return items


def verdict(items, form):
    records = form.get('regions', {})
    if not isinstance(records, dict) or set(records) != {r['id'] for r in items}:
        raise ValueError('请逐处复核本版全部标记')
    for value in records.values():
        if value not in ('符合', '存疑', '异常'):
            raise ValueError('区域结论不完整')
    return all(x == '符合' for x in records.values())


def feature(rgb, box, kind):
    h, w = rgb.shape[:2]
    x, y, u, v = [round(a*b) for a, b in zip(box, [w,h,w,h])]
    if u-x < 8 or v-y < 8:
        return None
    if kind == 'warm':
        # Region follows the expected diagonal from upper left to lower right.
        col = np.arange(x, u)
        q = max(3, round(w/320))
        d = max(2, round(w/240))
        row = np.rint(np.linspace(y,v-1,len(col))).astype(int) + np.arange(-d,d+1)[:,None]
        if row.min() < q or row.max()+q >= h:
            return None
        sample = rgb[row,col].astype(float)
        R,G,B = sample.transpose(2,0,1)
        weights = [.299,.587,.114]
        bright = sample @ weights - np.maximum(rgb[row-q,col] @ weights, rgb[row+q,col] @ weights)
        return round(float(((R>220)&(R-B>35)&(G>140)&(bright>18)).any(0).mean()),4)
    # Sill box spans the window and ends on the bottom edge.
    q = max(2,round(w/480))
    if v+3*q >= h or u+2*q >= w or v-y < 3*q:
        return None
    area = rgb[y:v+3*q,x:u+2*q] @ [.299,.587,.114]
    j = u-x
    edge = np.median(area[q:v-y-q,j:j+2*q])-np.median(area[q:v-y-q,j-2*q:j])
    if edge < 10:
        return None
    return round(float(max(np.median(area[t+1:t+q+1,j-q:j+q].mean(0)
                                -area[t-q:t,j-q:j+q].mean(0))
                           for t in range(v-y-q,v-y+q+1))),2)


def locate(items, source, raw):
    if not items:
        return []
    def get(path):
        with Image.open(path) as image:
            return np.asarray(image.convert('RGB'))
    a, b = get(source), get(raw)
    if abs((a.shape[1]/a.shape[0])/(b.shape[1]/b.shape[0])-1) > .01:
        raise ValueError('局部检查要求同画幅')
    rows = []
    for item in items:
        k = item['kind']
        before = after = None
        reason = '人工定位'
        if k != 'manual':
            before, after = (feature(p,item['box'],k) for p in (a,b))
            if before is None or after is None:
                reason = '取样不足，需复核'
            elif k == 'warm':
                reason = '疑似新增暖光' if before < .45 and after >= .6 else '未触发暖光提示'
            else:
                reason = ('窗台基准不清' if before < 16 else
                          '窗台边缘减弱' if after < 16 else '未触发窗台提示')
        rows.append(dict(**item, reference=before, raw=after, reason=reason))
    return rows


def render(rows, aspect=1):
    if not rows:
        return ''
    parts = ['<h2>构件复核</h2><small>提示依据彩底与 L3 原片，框线不改变图片。未触发也请核对。'
             '逐项填完后，连同下方八项判断一起下载。</small>']
    for r in rows:
        x,y,u,v = r['box']
        w,h = u-x,v-y
        # Use a common viewBox on each image, with context on all sides.
        W,H = min(1, max(.08,w*2,h*1.3)),min(1,max(.08,h*2,w*1.3))
        X,Y = max(0,min(1-W,x+(w-W)/2)),max(0,min(1-H,y+(h-H)/2))
        key = r['id']
        parts.append('<details><summary>'+html.escape(key+' · '+r['name']+'　'+r['reason'])+'</summary>')
        parts.append('<section>')
        for title,path in [('彩底','../input/on.png'),('L3 原片','L3.png')]:
            parts.append(f'<div>{title}<svg style="width:100%;display:block;aspect-ratio:{W*aspect/H}" viewBox="{X} {Y} {W} {H}" '
                         'preserveAspectRatio="none"><image href="'+path+'" width="1" height="1" preserveAspectRatio="none"/>'
                         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#ffc354" '
                         'stroke-width="2" vector-effect="non-scaling-stroke"/></svg></div>')
        parts.append('</section></details>')
        parts.append(f'<label>{key} <select form="form" required data-region="{key}">'
                     '<option value="">待复核</option><option>符合</option><option>存疑</option>'
                     '<option>异常</option></select></label>')
    parts.append('<button type="button" onclick="toggleBoxes()">显示或隐藏标记</button>')
    return ''.join(parts)
