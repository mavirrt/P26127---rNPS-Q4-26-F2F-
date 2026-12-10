"""Google Sheet (Data_Label + Data_Code từ stg_sync.gs) -> data.json cho dashboard tabulation.
Chạy: python3 build_data.py label.csv code.csv data.json config.json
config.json: titles, banner, prev, default_status, default_question, drop_regex (xem references/config.md).
- Bỏ cột hệ thống STG và mọi cột thông tin cá nhân (Infor, tên PVV, MaBCH, CustomData...).
- Câu đóng (single/multi), thang 0-10, câu số -> đưa vào; câu mở -> chỉ liệt kê tên, không đưa dữ liệu.
"""
import sys, re, json, datetime as dt
import pandas as pd

lab_f, code_f, out_f = sys.argv[1:4]
cfg = json.load(open(sys.argv[4], encoding='utf-8')) if len(sys.argv) > 4 else {}
titles = cfg.get('titles', cfg if 'banner' not in cfg and 'project' not in cfg else {})
notes = {k: v.get('note', '') for k, v in titles.items() if isinstance(v, dict)}
titles = {k: (v.get('t', '') if isinstance(v, dict) else v) for k, v in titles.items() if not k.startswith('_')}
titles = {k: v for k, v in titles.items() if isinstance(v, str) and v.strip()}
L = pd.read_csv(lab_f, dtype=str, keep_default_na=False)
C = pd.read_csv(code_f, dtype=str, keep_default_na=False)
assert list(L.SubjectNum) == list(C.SubjectNum), 'Data_Label và Data_Code lệch dòng'

# bỏ phiếu test
test = (L.get('Test', '') == 'True') | L.SbjNam.str.strip().str.upper().isin(['STGTESTER', 'RMIT'])
L, C = L[~test].reset_index(drop=True), C[~test].reset_index(drop=True)

cols = list(L.columns)
last_sys = max(i for i, c in enumerate(cols) if c in (
    'SecondsFromLastInterview', 'MetersFromLastInterview', 'FlaggedByGPSAccuracyComment', 'DeviceType', 'LastUsedLanguage'))
qcols = cols[last_sys + 1:]
PII = re.compile(cfg.get('drop_regex') or r'^(Infor\b|S0 \||MaBCH$|CustomData|SbjNam$)', re.I)

def base_of(c): return c.split(' | ')[0].split(' [')[0].replace(' (khác)', '')
def nat(s): return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]
NUM = re.compile(r'^-?\d+(\.\d+)?$')
CODE = re.compile(r'^-?\d+(; -?\d+)*$')
lead = lambda s: (m := re.match(r'^\s*(\d{1,2})(?!\d)', s)) and int(m.group(1))

info = {}
for c in qcols:
    if PII.search(c): continue
    lv, cv = L[c].str.strip(), C[c].str.strip()
    ans = cv != ''
    if not ans.any(): continue
    if c.endswith('(khác)'):
        info[c] = dict(kind='oe'); continue
    if cv[ans].str.match(CODE).all() and (lv[ans] != cv[ans]).any():
        info[c] = dict(kind='cat')
    elif cv[ans].str.match(NUM).all():
        info[c] = dict(kind='num')
    else:
        info[c] = dict(kind='oe')

# thống nhất loại trong cùng nhóm topic (vd Q4 | T_Q4_x)
groups = {}
for c, d in info.items(): groups.setdefault(base_of(c), []).append(c)
for g, cs in groups.items():
    ks = {info[c]['kind'] for c in cs if not c.endswith('(khác)')}
    if 'cat' in ks and 'num' in ks:
        for c in cs:
            if info[c]['kind'] == 'num': info[c]['kind'] = 'cat'

questions, oe_list, warn = [], [], []
def order_key(c):
    b = base_of(c); pre = 0 if b[:1].upper() == 'S' else 1 if b[:1].upper() == 'Q' else 2
    return (pre, nat(b), nat(c))

for c in sorted(info, key=order_key):
    d, g = info[c], base_of(c)
    topic = c.split(' | ')[1] if ' | ' in c else ''
    q = dict(id=c, group=g, topic=topic, title=titles.get(g, ''), topic_title=titles.get(c, '') if topic else '',
             note=notes.get(c) or notes.get(g, ''), kind=d['kind'])
    if d['kind'] == 'oe':
        oe_list.append(dict(id=c, title=titles.get(c, ''), n=int((C[c].str.strip() != '').sum()))); continue
    lv, cv = L[c].str.strip(), C[c].str.strip()
    if d['kind'] == 'num':
        q['data'] = [float(v) if v else None for v in cv]
        q['data'] = [int(v) if v is not None and v.is_integer() else v for v in q['data']]
        questions.append(q); continue
    labels, multi, data = {}, False, []
    for l, v in zip(lv, cv):
        if not v: data.append(None); continue
        cs_ = [int(x) for x in v.split('; ')]
        ls_ = l.split('; ')
        if len(ls_) == len(cs_):
            for k, t in zip(cs_, ls_): labels.setdefault(k, t)
        else:
            warn.append(c)
            if len(cs_) == 1: labels.setdefault(cs_[0], l)
        if len(cs_) > 1: multi = True
        data.append(cs_[0] if len(cs_) == 1 else cs_)
    q['multi'] = multi
    q['codes'] = sorted([[k, labels[k]] for k in labels], key=lambda x: x[0])
    q['data'] = data
    questions.append(q)

# thang điểm 0/1-10: nhận theo nhóm; mã như 98-Không biết không tính vào Mean/Net
for g in {q['group'] for q in questions if q['kind'] == 'cat'}:
    qs = [q for q in questions if q['group'] == g and q['kind'] == 'cat']
    labs = [t for q in qs for _, t in q['codes']]
    pts = [lead(t) for t in labs]
    ok = [v for v in pts if isinstance(v, int) and 0 <= v <= 10]
    if len(set(ok)) >= 5 and len(ok) >= 0.7 * len(pts):
        nps = any('giới thiệu' in t.lower() for t in labs)
        lo = 0 if nps else min(1, min(ok))
        for q in qs:
            q['scale'] = {str(k): lead(t) for k, t in q['codes'] if isinstance(lead(t), int) and 0 <= lead(t) <= 10}
            q['scale_min'], q['nps'] = lo, nps

# multi trong nhóm -> cả nhóm là multi (vd S8 | T_S8_x)
gm = {q['group'] for q in questions if q.get('multi')}
for q in questions:
    if q['kind'] == 'cat' and q['group'] in gm: q['multi'] = True

ST_VI = {'Approved': 'Đã duyệt', 'Requires Approval': 'Chờ duyệt', 'Returned To Surveyor': 'Trả lại PVV', 'Canceled': 'Đã hủy'}
out = dict(
    updated=(dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=7)).strftime('%H:%M %d/%m/%Y'),
    n=len(L), status=[ST_VI.get(s, s) for s in L.Status],
    questions=questions, open_ended=oe_list,
    cfg={k: v for k, v in cfg.items() if k not in ('titles', 'drop_regex', '_ghi_chu')})
json.dump(out, open(out_f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'{len(L)} phiếu, {len(questions)} câu chạy bảng, {len(oe_list)} câu mở bỏ qua'
      + (f'; cảnh báo lệch label/code: {sorted(set(warn))}' if warn else ''))
