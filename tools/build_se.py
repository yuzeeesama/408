# -*- coding: utf-8 -*-
"""从《软件工程练习题》Markdown 生成 data/软件工程.json 与 data/se-summary.json。

源文件: sources/软件工程练习题.md   用法: python tools/build_se.py
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'sources', '软件工程练习题.md')
OUT = os.path.join(ROOT, 'data', '软件工程.json')
SUMOUT = os.path.join(ROOT, 'data', 'se-summary.json')

TICK = chr(96) * 3
raw = open(SRC, 'rb').read().decode('utf-8-sig').replace('\r\n', '\n')
QPART, APART = raw.split('# 参考答案（请先独立完成）', 1)

# ---------------- 工具 ----------------
def seg(text, a, b):
    i = text.index(a)
    j = text.index(b, i + len(a))
    k = text.index('\n', i + len(a)) + 1   # 跳过标记所在行的剩余部分
    if k > j:
        k = j
    return text[k:j]

DIAG = re.compile(r'^(flowchart|graph|classDiagram|sequenceDiagram|stateDiagram|stateDiagram-v2|erDiagram|gantt|journey|pie|mindmap|plantuml|@startuml)\b', re.I)

def clean(text):
    out, inside, just_opened = [], False, False
    for ln in text.split('\n'):
        s = ln.rstrip()
        t = s.strip()
        if t.startswith(TICK):
            inside = not inside
            just_opened = inside
            out.append('')
            continue
        if inside and just_opened and t:
            just_opened = False
            if DIAG.match(t):        # 只丢掉 mermaid 图类型声明行
                continue
        if re.match(r'^-{3,}$', t):
            out.append('')
            continue
        s = re.sub(r'\*\*(.+?)\*\*', r'\1', s)
        s = re.sub(r'^\s*#{1,6}\s*', '', s) if False else s
        out.append(s)
    res = []
    for s in out:
        if s == '' and res and res[-1] == '':
            continue
        res.append(s)
    return '\n'.join(res).strip()

def normc(x):
    return re.sub(r'[\s，,。.．、；;：:（）()【】\[\]"“‘”’]', '', x)

def squeeze(lines):
    res = []
    for ln in lines:
        s = ln.rstrip()
        if s == '' and res and res[-1] == '':
            continue
        res.append(s)
    return '\n'.join(res).strip()

# ---------------- 客观题答案 ----------------
objtxt = seg(APART, '## 三、', '## 四、')
ans_tbl, fill_ans = {}, {}
for ln in objtxt.split('\n'):
    s = ln.strip()
    if s.startswith('|') and s.count('|') >= 4:
        cells = [c.strip() for c in s.strip('|').split('|')]
        if cells[0] in ('A', 'B', 'C') and len(cells) >= 3:
            ans_tbl[cells[0]] = {'ch': cells[1].split(), 'tf': cells[2].split()}
            continue
    m = re.match(r'^-\s*([ABC])：(.*)$', s)
    if m:
        fill_ans[m.group(1)] = [x.strip() for x in m.group(2).split('；') if x.strip()]

for k, v in ans_tbl.items():
    assert len(v['ch']) == 15, (k, 'choice', len(v['ch']))
    assert len(v['tf']) == 10, (k, 'tf', len(v['tf']))
for k, v in fill_ans.items():
    assert len(v) == 10, (k, 'fill', len(v))

def rowkey(i):
    return 'A' if i < 15 else ('B' if i < 30 else 'C')

# ---------------- 3.1 单项选择 ----------------
ch, cur = [], None
for ln in seg(QPART, '## 3.1 ', '## 3.2 ').split('\n'):
    s = ln.strip()
    if not s: continue
    mo = re.match(r'^([A-D])[.．、]\s*(.*)$', s)
    if mo and cur is not None:
        cur[3].append(mo.group(1) + '. ' + mo.group(2).strip())
        continue
    m = re.match(r'^(\d+)[.．、]\s*(.*)$', s)
    if m:
        cur = [int(m.group(1)), '', m.group(2).strip(), []]
        ch.append(cur)
        continue
    if cur is None: raise SystemExit('选择题无法解析: ' + s)
    if cur[3]: cur[3][-1] += s
    else: cur[2] += s
assert len(ch) == 45, len(ch)
for i, q in enumerate(ch):
    assert len(q[3]) == 4, (q[0], len(q[3]))
    q[1] = ans_tbl[rowkey(i)]['ch'][i % 15]

# ---------------- 3.2 判断 ----------------
tf = []
for ln in seg(QPART, '## 3.2 ', '## 3.3 ').split('\n'):
    s = ln.strip()
    if not s: continue
    m = re.match(r'^(\d+)[.．、]\s*(.*)$', s)
    if not m: raise SystemExit('判断题无法解析: ' + s)
    stem = re.sub(r'[\s\u3000]*[（(][\s\u3000]*[）)]\s*$', '', m.group(2)).strip()
    tf.append([int(m.group(1)), '', stem])
assert len(tf) == 30, len(tf)
for i, q in enumerate(tf):
    mark = ans_tbl[rowkey(i)]['tf'][i % 10]
    assert mark in ('√', '×', '✓', '✗', '对', '错'), mark
    q[1] = 'A' if mark in ('√', '✓', '对') else 'B'

# ---------------- 3.3 填空 ----------------
fill = []
for ln in seg(QPART, '## 3.3 ', '## 3.4 ').split('\n'):
    s = ln.strip()
    if not s: continue
    m = re.match(r'^(\d+)[.．、]\s*(.*)$', s)
    if not m: raise SystemExit('填空题无法解析: ' + s)
    fill.append([int(m.group(1)), '', m.group(2).strip(), ''])
assert len(fill) == 30, len(fill)
for i, q in enumerate(fill):
    alts = [x.strip() for x in fill_ans[rowkey(i)][i % 10].split('/') if x.strip()]
    q[1] = alts[0]
    if len(alts) > 1:
        q[3] = '也可写作：' + '、'.join(alts[1:])

# ---------------- 3.4 名词解释 / 3.5 简答 ----------------
terms = []
for ln in seg(QPART, '## 3.4 ', '## 3.5 ').split('\n'):
    m = re.match(r'^(\d+)[.．、]\s*(.*)$', ln.strip())
    if m: terms.append((int(m.group(1)), m.group(2).strip()))
assert len(terms) == 12, len(terms)

sa_q = []
for ln in seg(QPART, '## 3.5 ', '# 第四部分').split('\n'):
    s = ln.strip()
    if s.startswith('- '): sa_q.append(s[2:].strip())
assert len(sa_q) == 9, len(sa_q)

# ---------------- 第一部分 C 简答 40 题 ----------------
part1 = seg(QPART, '# 第一部分', '# 第二部分')
c_groups, c_q, topic = [], {}, None
for ln in part1.split('\n'):
    s = ln.strip()
    mh = re.match(r'^##\s*(.+)$', s)
    if mh:
        topic = mh.group(1).strip()
        c_groups.append(topic)
        c_q[topic] = []
        continue
    m = re.match(r'^(\d+)[.．、]\s*(.*)$', s)
    if m and topic:
        full = re.sub(r'\s*【[^】]*】\s*$', '', m.group(2)).strip()
        c_q[topic].append((int(m.group(1)), full))
assert len(c_groups) == 7, c_groups
assert sum(len(v) for v in c_q.values()) == 40, sum(len(v) for v in c_q.values())

c_ans, cur = {}, None
for ln in seg(APART, '## 一、', '## 二、').split('\n'):
    m = re.match(r'^###\s*C(\d+)[.．、]', ln.strip())
    if m:
        cur = int(m.group(1))
        c_ans[cur] = []
        continue
    if cur is not None: c_ans[cur].append(ln)
assert len(c_ans) == 40, len(c_ans)

# ---------------- 第二部分 设计题 ----------------
des, cur = [], None
for ln in seg(QPART, '# 第二部分', '# 第三部分').split('\n'):
    s = ln.strip()
    mh = re.match(r'^##\s*D(\d+)\s*(.+)$', s)
    if mh:
        cur = {'num': int(mh.group(1)), 'title': mh.group(2).strip(), 'body': []}
        des.append(cur)
        continue
    if cur is not None: cur['body'].append(s)
assert len(des) == 5, len(des)

d_ans, cur = {}, None
for ln in seg(APART, '## 二、', '## 三、').split('\n'):
    m = re.match(r'^###\s*D(\d+)', ln.strip())
    if m:
        cur = int(m.group(1))
        d_ans[cur] = []
        continue
    if cur is not None: d_ans[cur].append(ln)
assert len(d_ans) == 5, len(d_ans)

# ---------------- 第四部分 综合应用 ----------------
comp, cur = [], None
for ln in seg(QPART, '# 第四部分', '# 第五部分').split('\n'):
    s = ln.strip()
    mh = re.match(r'^##\s*(.+)$', s)
    if mh:
        cur = {'title': mh.group(1).strip(), 'body': []}
        comp.append(cur)
        continue
    if cur is not None: cur['body'].append(ln)
assert len(comp) == 4, [c['title'] for c in comp]

# ---------------- 第五部分 ----------------
arch = []
for ln in seg(QPART, '# 第五部分', '---').split('\n'):
    m = re.match(r'^(\d+)[.．、]\s*(.*)$', ln.strip())
    if m: arch.append((int(m.group(1)), m.group(2).strip()))
assert len(arch) == 8, len(arch)

# ---------------- 名词解释答案 ----------------
term_defs, buf = {}, []
for ln in seg(APART, '## 四、', '（1）简述瀑布模型').split('\n'):
    s = ln.strip()
    if not s: continue
    m = re.match(r'^（(\d+)）\s*(.+)$', s)
    if m and not re.search(r'\d\s*分', m.group(2)):
        term_defs[int(m.group(1))] = ' '.join(buf)
        buf = []
        continue
    if re.match(r'^（[^）]*分[^）]*）$', s): continue
    buf.append(s)
assert sorted(term_defs) == list(range(1, 13)), sorted(term_defs)

# ---------------- 简答答案（按题干匹配分块） ----------------
sa_body = seg(APART, '（12）完善性维护', '## 五、')

def lcp(a, b):
    n = 0
    while n < len(a) and n < len(b) and a[n] == b[n]:
        n += 1
    return n

sa_ans, k, cur = {}, 0, None
for ln in sa_body.split('\n'):
    s = ln.strip()
    m = re.match(r'^（\d+）\s*(.+)$', s)
    if m and k < len(sa_q) and len(m.group(1)) > 12 and lcp(normc(m.group(1)), normc(sa_q[k])) >= 8:
        cur = k
        sa_ans[cur] = []
        k += 1
        continue
    if cur is not None:
        if re.match(r'^（[^）]*(分|给)[^）]*）$', s): continue
        sa_ans[cur].append(ln)
assert k == 9, ('matched', k)
assert sorted(sa_ans) == list(range(9)), sorted(sa_ans)

# ---------------- 综合应用答案 ----------------
comp_ans = [
    seg(APART, '**老师案例（PPT 87', '**老师案例（PPT 91'),
    seg(APART, '**老师案例（PPT 91', '**老师原题：**'),
    seg(APART, '**老师原题：**', 'C 卷案例：'),
    seg(APART, 'C 卷案例：', '## 六、'),
]

# ---------------- 体系结构答案 ----------------
arch_txt = seg(APART, '## 六、', '# 附：')
arch_ans = {}
for b in re.split(r'^### ', arch_txt, flags=re.M)[1:]:
    head = b.split('\n', 1)[0].strip()
    body = b.split('\n', 1)[1] if '\n' in b else ''
    m = re.match(r'^(\d+)\s*[.．、]', head)
    if m:
        arch_ans[int(m.group(1))] = [body]
    elif re.match(r'^5[–\-~—]7', head):
        for ln in body.split('\n'):
            mm = re.match(r'^(\d)[.．、]\s*(.+)$', ln.strip())
            if mm:
                arch_ans.setdefault(int(mm.group(1)), []).append(mm.group(2))
for n in range(1, 9):
    assert n in arch_ans, ('missing arch', n)

# ---------------- 附 2023 旧卷 ----------------
old_spec = [
    ('状态图（旧卷一-4）', '### 5.4 ', '以下旧卷泳道题'),
    ('泳道图 / 系统流程图（旧卷一-5）', '以下旧卷泳道题', '### 7.4 '),
    ('教学管理系统体系结构辨析（旧卷二-1）', '### 7.4 ', '### 7.6 '),
    ('教学管理用例图与类图（旧卷二-2）', '### 7.6 ', None),
]
old_items = []
for name, a, b in old_spec:
    body = seg(APART, a, b) if b else APART[APART.index(a) + len(a):]
    old_items.append((name, clean(body)))

# ---------------- 组装 ----------------
HINT_C = '先默写要点，再对照参考答案核对关键词；答案按老师课堂口径整理。'
HINT_S = '先列要点再各写一句解释，评分按点给分。'

def bigq(num, stem, ans, hint='', img=None, ansimg=None):
    return [num, stem, clean(ans), ([['', hint]] if hint else []), img, ansimg]

sections = {}
sections['3.1'] = {'title': '单选（45题）',
                   'qs': [[n, a, stem, '', opts, None] for n, a, stem, opts in ch], 'bigq': []}
sections['3.2'] = {'title': '判断（30题）',
                   'qs': [[n, a, stem, '', ['A. 正确', 'B. 错误'], None] for n, a, stem in tf], 'bigq': []}
sections['3.3'] = {'title': '填空（30题）',
                   'qs': [[n, a, q, expl, [], None] for n, a, q, expl in fill], 'bigq': []}

for i, t in enumerate(c_groups):
    items = [bigq(num, full, '\n'.join(c_ans[num]), HINT_C) for num, full in c_q[t]]
    sections['C%d' % (i + 1)] = {'title': '%s（%d题）' % (t, len(items)), 'qs': [], 'bigq': items}

d_items = []
for d in des:
    body = list(d['body'])
    while body and not body[0]: body.pop(0)
    stem = 'D%d %s\n%s' % (d['num'], d['title'], '\n'.join(body))
    d_items.append(bigq(d['num'], stem, '\n'.join(d_ans[d['num']]),
                        '按小问顺序作答：先定参与者与用例，再画流程（判断用菱形并标条件），最后写用例规约。'))
sections['D'] = {'title': '设计题（5个案例）', 'qs': [], 'bigq': d_items}

sections['4.1'] = {'title': '名词解释（12题）', 'qs': [],
                   'bigq': [bigq(n, t, term_defs[n], '先给一句定义，再补要素/公式/例子，按评分点作答。') for n, t in terms]}
sections['4.2'] = {'title': '简答（9题）', 'qs': [],
                   'bigq': [bigq(i + 1, sa_q[i], squeeze(sa_ans[i]), HINT_S) for i in range(9)]}

comp_items = []
for i, body in enumerate(comp_ans):
    stem = '\n'.join(x.strip() for x in comp[i]['body'] if x.strip())
    comp_items.append(bigq(i + 1, stem, body, '先写结论或模型，再补计算与表格；画图题写清节点、边与条件标注。'))
sections['5'] = {'title': '综合应用（4题）', 'qs': [], 'bigq': comp_items}

sections['6'] = {'title': '体系结构与B卷迁移（8题）', 'qs': [],
                 'bigq': [bigq(n, t, clean('\n'.join(arch_ans[n])), '先答风格/结构名称，再给图与理由。') for n, t in arch]}

sections['7'] = {'title': '2023旧卷迁移（4题 · 低优先）', 'qs': [],
                 'bigq': [bigq(i + 1, '2023 旧卷迁移：' + name, body, '旧卷仅作迁移练习，按本届口径作答。') for i, (name, body) in enumerate(old_items)]}

obj_total = sum(len(s['qs']) for s in sections.values())
subj_total = sum(len(s['bigq']) for s in sections.values())
order = ['3.1', '3.2', '3.3'] + ['C%d' % (i + 1) for i in range(7)] + ['D', '4.1', '4.2', '5', '6', '7']
assert sorted(order) == sorted(sections), (sorted(order), sorted(sections))
data = {'name': '软件工程', 'title': '软件工程 · 期末复习题', 'order': order, 'sections': sections}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
with open(SUMOUT, 'w', encoding='utf-8') as f:
    json.dump({'软件工程': {'name': '软件工程', 'obj': obj_total, 'subj': subj_total}},
              f, ensure_ascii=False, separators=(',', ':'))

print('objective:', obj_total, 'subjective:', subj_total, 'total:', obj_total + subj_total)
print('size KB:', round(os.path.getsize(OUT) / 1024, 1))
for k, s in sections.items():
    print(' ', k, s['title'], 'qs=%d bigq=%d' % (len(s['qs']), len(s['bigq'])))
