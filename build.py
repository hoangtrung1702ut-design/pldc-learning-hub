"""Build bank.json + inventory report from bank/*.json and exam definitions.
Validates structure, answer indices, option permutations and lecture page references."""
import json, glob, re, sys, collections, os

ROOT = os.path.dirname(os.path.abspath(__file__))
Q = []
for f in sorted(glob.glob(os.path.join(ROOT, 'bank', '*.json'))):
    Q += json.load(open(f))
byid = {q['id']: q for q in Q}
assert len(byid) == len(Q), 'duplicate ids'

DOCS = {
 'SL1': {'name': 'Chương_1_Nhà_nước_và_pháp_luật.pptx', 'unit': 'slide', 'key': 'C1S:s'},
 'PL':  {'name': 'Chương_1_p2.pdf – Những vấn đề cơ bản về pháp luật', 'unit': 'tr.', 'key': 'C1P2:p'},
 'DS1': {'name': 'Chương_3_P1.pdf – Pháp luật dân sự', 'unit': 'tr.', 'key': 'C3P1:p'},
 'TK':  {'name': 'Chương_3_P2.pdf – Thừa kế', 'unit': 'tr.', 'key': 'C3P2:p'},
 'DL':  {'name': '252_Chương_3_Quyền_đòi_lại_tài_sản_1.pptx', 'unit': 'slide', 'key': 'C3DL:s'},
 'LD':  {'name': 'Chương_4_-_LAO_ĐỘNG_-_252.pdf', 'unit': 'tr.', 'key': 'C4:p'},
 'HS':  {'name': 'Chương_2.pdf – nội dung: Chương VI Luật hình sự và tố tụng hình sự', 'unit': 'tr.', 'key': 'C2:p'},
 'SL5': {'name': 'Chương_5_Luật_hình_sự.pptx', 'unit': 'slide', 'key': 'C5S:s'},
}
CHAPTERS = [
 {'n': 1, 'name': 'Nhà nước', 'full': 'Những vấn đề cơ bản về Nhà nước', 'docs': ['SL1']},
 {'n': 2, 'name': 'Pháp luật', 'full': 'Những vấn đề cơ bản về pháp luật (quy phạm, văn bản quy phạm pháp luật)', 'docs': ['PL']},
 {'n': 3, 'name': 'Dân sự', 'full': 'Pháp luật dân sự và tố tụng dân sự (năng lực chủ thể, tài sản, thừa kế)', 'docs': ['DS1', 'TK', 'DL']},
 {'n': 4, 'name': 'Lao động', 'full': 'Pháp luật lao động', 'docs': ['LD']},
 {'n': 5, 'name': 'Hình sự', 'full': 'Pháp luật hình sự và tố tụng hình sự', 'docs': ['HS', 'SL5']},
]

# ---------- exams: (qid, page, perm or None, overrides) ----------
I = None
def items(spec):
    out = []
    for no, s in enumerate(spec, 1):
        qid, page = s[0], s[1]
        perm = s[2] if len(s) > 2 else None
        ov = s[3] if len(s) > 3 else {}
        out.append({'no': no, 'id': qid, 'page': page, 'perm': perm, **ov})
    return out

c3_ids = ['P01','N02','N03','H01','L01','P02','N01','H02','H03','H04','H05','H06','H07','H08','H09','D01','D02','D03','D04','D05',
          'D06','D07','D08','D09','D10','D11','D12','D13','D14','D15','D16','D17','D18','D20','D21','D22','D23','D24','D25','D26']
c3_pages = [2]*5 + [3]*7 + [4]*6 + [5]*8 + [6]*6 + [7]*5 + [8]*3
hk211c3 = items([(q, p) for q, p in zip(c3_ids, c3_pages)])

hk211c2 = items([
 ('D06',1,[0,1,3,2]), ('D19',1), ('D03',1,[3,0,2,1],{'ot':{0:'Năng lực pháp luật dân sự bị hạn chế bởi văn bản pháp luật.'}}),
 ('D27',2), ('H09',2,[2,3,1,0]), ('N01',2,[1,3,2,0]),
 ('D02',3,[2,0,1,3]), ('H05',3,[3,1,0,2]), ('D10',3,[1,3,2,0]),
 ('H04',4,[2,3,1,0]), ('D12',4,[3,2,0,1],{'q':'Vợ chồng ông Vinh và bà Mỹ có con là Thành, tài sản chung của hai người là 810 triệu. Năm 2019, ông Vinh sống cùng bà Dậu và sinh ra Nguyệt. Ngày 20/1/2021, ông Vinh bị tai nạn qua đời, 8 tháng sau bà Mỹ có kết hôn với ông Văn. Tháng 8/2021, các bên tiến hành chia di sản của ông Vinh và xảy ra tranh chấp. Nếu có tranh chấp, xác định phần di sản mà Thành được hưởng.'}),
 ('D14',4,[1,2,3,0]), ('L01',4,[1,2,3,0]),
 ('H01',5,[0,2,3,1]), ('N02',5,[2,0,1,3]), ('D04',5,[1,0,3,2]),
 ('D13',5,[2,0,3,1],{'q':'Vợ chồng ông Nam và bà Linh có ba người con là Bình, Chi, Mai. Anh Bình có vợ là Hoa, có con là Duy và Duyên. Tháng 01/2021, Nam mất không để lại di chúc, đến tháng 03/2021 thì anh Bình mất. Di sản của ông Nam là 900 triệu. Nếu có tranh chấp, phân chia di sản của những người quá cố và xác định phần di sản mà Hoa được hưởng.'}),
 ('H03',6,[1,2,0,3],{'ot':{1:'Phạt tiền, phạt tù',2:'Trục xuất, phạt tù',0:'Phạt tiền, trục xuất',3:'Trục xuất, quản chế'}}),
 ('D23',6,[2,1,0,3]), ('H07',6,[0,3,1,2],{'ot':{0:'Tội phạm ít nghiêm trọng.',3:'Tội phạm đặc biệt nghiêm trọng.',1:'Tội phạm nghiêm trọng.',2:'Tội phạm rất nghiêm trọng.'}}),
 ('D28',7), ('D29',7), ('D25',7,[2,0,3,1]),
 ('D01',8,[2,3,1,0]), ('D30',8), ('H02',8,[0,3,2,1]),
 ('D11',9,[2,3,1,0]), ('P02',9,[1,3,2,0]), ('H08',9,[3,0,1,2]),
 ('N03',10,[2,0,1,3]), ('D17',10,[3,0,1,2]), ('P01',10,[2,3,1,0],{'ot':{0:'Công văn của Ủy ban Nhân dân cấp'}}), ('D09',10,[0,3,1,2]),
 ('D16',11,[0,3,1,2]), ('D05',11,[0,3,2,1]), ('H06',11,[3,1,2,0]),
 ('D07',12,[1,3,0,2],{'ot':{0:'Bộ, cơ quan ngang bộ',2:'Các văn phòng luật sư'}}), ('D26',12,[1,2,0,3]),
])

hk243_ids = ['H10','N04','D31','D32','L02','L03','H11','L04','P03','L05','L06','D33','D34','P04','H12','D35','L07','P05','P06','H13',
             'L08','N05','D36','N06','D21','P07','D37','P08','N07','D38','N08','D39','H14','N09','H15','H16','L09','D40','N10','H17']
hk243_pages = [2]*5 + [3]*5 + [4]*4 + [5]*6 + [6]*5 + [7]*7 + [8]*5 + [9]*3
hk243 = items([(q, p) if q != 'D21' else (q, p, [3,2,1,0], {'q': 'Vợ chồng ông Xuân bà Hằng có ba người con là: Minh, Tuấn, Việt (đều đã thành niên), biết rằng di sản của ông Xuân là 450 triệu đồng. Ông Xuân có lập di chúc hợp pháp với nội dung cho Minh hưởng 360 triệu đồng và cho Tuấn hưởng 90 triệu đồng. Tháng 2/2021, ông Xuân qua đời. Sau khi công bố di chúc, Việt không đồng ý nên đã tiêu hủy di chúc. Nếu xảy ra tranh chấp, hãy xác định phần di sản mà Tuấn được hưởng?'})
                for q, p in zip(hk243_ids, hk243_pages)])

ref_ids = ['H18','H19','D41','H20','D42','H21','H22','D43','D44','L10','H23','H24','D45','D46','H25','D47','H26','L11','L12','H27',
           'H28','H29','H30','D48','D49','D50','L13','D51','H31','H32','H33','H34','H35','H36','H37','H38','H39','H40','H41','L14',
           'L15','D52','D53','D54','D55','D56','D57','D58','D59','D60']
ref_pages = [1]*20 + [2]*4 + [3]*5 + [4]*4 + [5]*4 + [6]*4 + [7]*4 + [8]*4 + [9]*1
ref_pages = ref_pages[:50] + [9]*(50-len(ref_pages))
thamkhao = items([(q, p) for q, p in zip(ref_ids, ref_pages)])

hk253 = items([('H42',6),('H43',4),('H44',9),('H45',11),('H46',3),('H47',2),('H48',8),('H49',10),('H50',5),('H51',1),
               ('H52',12),('H53',16),('H54',7),('H55',13),('H56',14)])

q252 = items([('N11',1),('N12',1),('N13',1),('N14',2),('N15',3),('N16',4),('P09',6),('P11',7),('P12',8),('P13',9),('P10',10),
              ('P14',11),('P15',11),('P16',12),('P17',12),('P18',13),('H57',15),('H58',16),('H59',17),('H42',18),('H44',19),('H45',20),
              ('H46',21),('H43',22),('H47',23),('H60',24),('H49',25),('H50',26),('H51',27),('D61',28),('D62',29),('D63',29),('D64',30),
              ('D65',31),('D66',31),('D67',33),('D06',33),('D68',34),('D69',34),('D70',35),('D71',35),('D72',36),('D73',36),
              ('D74',37),('D75',37),('D76',37),('D77',37),('D78',38),('D79',39),('D80',41),('N17',43),('D81',44),('D82',45),('D83',46),
              ('D84',47),('D85',49)])

# ---------- 4 bộ quiz ôn thi tự biên soạn (160 câu, 100% lý thuyết, theo slide bài giảng) ----------
# page=0 (không gắn trang đề thi cụ thể): mỗi câu tự có 'ref' riêng (DOCS code + trang/slide) để truy vết.
quiz_ch1_ids = ['N%d' % i for i in range(18, 58)]
quiz_ch3_ids = ['D%d' % i for i in range(86, 126)]
quiz_ch4_ids = ['L%d' % i for i in range(16, 56)]
quiz_ch5_ids = ['H%d' % i for i in range(61, 101)]
quiz_ch1 = items([(q, 0) for q in quiz_ch1_ids])
quiz_ch3 = items([(q, 0) for q in quiz_ch3_ids])
quiz_ch4 = items([(q, 0) for q in quiz_ch4_ids])
quiz_ch5 = items([(q, 0) for q in quiz_ch5_ids])

EXAMS = [
 {'id':'hk211c3','name':'Đề thi cuối kỳ HK211 – Ca 3','term':'HK1 2021–2022','date':'08/12/2021','shift':'Ca 3 (14h00)','time':50,'kind':'exam',
  'file':'ĐỀ_PLDC_HK211_Ca_3.pdf','note':'Đề chính thức (bản đã che phần đầu). Phương án A trong file trùng đáp án của người ra đề ở 39/40 câu; câu 28 lệch – xem ghi chú trong câu.','items':hk211c3},
 {'id':'hk211c2','name':'Đề thi cuối kỳ HK211 – Ca 2','term':'HK1 2021–2022','date':'08/12/2021','shift':'Ca 2 (14h00, BKeL)','time':50,'kind':'exam',
  'file':'ĐỀ_PLDC_HK211_Ca_2.pdf','note':'Ảnh chụp màn hình đề trên BKeL lúc chưa làm bài – không kèm đáp án. 33/38 câu trùng Ca 3 (đã đối chiếu), 5 câu riêng được giải theo điều luật.','items':hk211c2},
 {'id':'hk243','name':'Đề thi HK243 – Ca 2 (bản nhớ lại)','term':'HK3 2024–2025','date':'','shift':'Ca 2','time':0,'kind':'exam',
  'file':'ĐỀ_PLDC_HK243_Ca_2.pdf','note':'Đề do sinh viên nhớ lại sau khi thi, có chỗ ghi “không nhớ”, không có đáp án và không ghi thời gian làm bài. Đáp án được xác định theo điều luật và bài giảng.','items':hk243},
 {'id':'thamkhao','name':'Đề tham khảo','term':'Không ghi học kỳ','date':'','shift':'','time':0,'kind':'exam',
  'file':'ĐỀ_PLDC_tham_khảo.pdf','note':'Đề cũ soạn theo BLHS 1999, BLDS 2005, BLLĐ cũ; không có đáp án. Các câu phụ thuộc luật cũ được gắn nhãn “Theo luật cũ”.','items':thamkhao},
 {'id':'hk253','name':'Câu hỏi ôn tập HK253 (bài kiểm tra số 2)','term':'HK253','date':'','shift':'','time':0,'kind':'set',
  'file':'Câu_hỏi_ôn_tập_PLDC_HK253.pdf','note':'Ảnh chụp slide bài kiểm tra trên lớp, không kèm đáp án; một số slide trùng nhau.','items':hk253},
 {'id':'q252','name':'Câu hỏi PLDC 252 (slide trên lớp)','term':'HK252','date':'','shift':'','time':0,'kind':'set',
  'file':'Câu hỏi PLDC 252.pdf','note':'50 ảnh chụp slide trên lớp gồm câu nhận định, trắc nghiệm, bài tập và một số slide lý thuyết. Câu có lời giải trên slide được ghi chú riêng.','items':q252},
 {'id':'quiz_ch1','name':'Bộ quiz ôn tập – Chương 1: Nhà nước','term':'Bộ câu hỏi tự biên soạn','date':'','shift':'','time':0,'kind':'quiz',
  'file':'Chương_1_Nhà_nước_và_pháp_luật.pptx (toàn bộ slide)','note':'40 câu lý thuyết do AI biên soạn trực tiếp từ slide bài giảng Chương 1, nhằm mở rộng phạm vi ôn tập ngoài các đề thi/bộ câu hỏi thực tế; không trích từ một đề thi cụ thể nào. Mỗi câu có trích dẫn slide riêng trong phần giải thích.','items':quiz_ch1},
 {'id':'quiz_ch3','name':'Bộ quiz ôn tập – Chương 3: Dân sự','term':'Bộ câu hỏi tự biên soạn','date':'','shift':'','time':0,'kind':'quiz',
  'file':'Chương_3_P1.pdf, Chương_3_P2.pdf (toàn bộ nội dung)','note':'40 câu lý thuyết do AI biên soạn trực tiếp từ slide bài giảng Chương 3 (giao dịch dân sự, tài sản, quyền sở hữu, nghĩa vụ, hợp đồng, bồi thường thiệt hại, thừa kế...), không bao gồm bài tập tính toán; không trích từ một đề thi cụ thể nào.','items':quiz_ch3},
 {'id':'quiz_ch4','name':'Bộ quiz ôn tập – Chương 4: Lao động','term':'Bộ câu hỏi tự biên soạn','date':'','shift':'','time':0,'kind':'quiz',
  'file':'Chương_4_-_LAO_ĐỘNG_-_252.pdf (toàn bộ nội dung)','note':'40 câu lý thuyết do AI biên soạn trực tiếp từ slide bài giảng Chương 4, không trích từ một đề thi cụ thể nào.','items':quiz_ch4},
 {'id':'quiz_ch5','name':'Bộ quiz ôn tập – Chương 5: Hình sự','term':'Bộ câu hỏi tự biên soạn','date':'','shift':'','time':0,'kind':'quiz',
  'file':'Chương_5_Luật_hình_sự.pptx (toàn bộ slide)','note':'40 câu lý thuyết do AI biên soạn trực tiếp từ slide bài giảng Chương 5, không bao gồm bài tập tính toán (tổng hợp hình phạt, án treo...); không trích từ một đề thi cụ thể nào.','items':quiz_ch5},
]

# ---------- validation ----------
errs, warns = [], []
PAGES_PATH = os.path.join(ROOT, 'pages.json')  # văn bản bài giảng (không đưa lên kho công khai)
pages = json.load(open(PAGES_PATH)) if os.path.exists(PAGES_PATH) else None
if pages is None: print('Lưu ý: không có pages.json → bỏ qua bước kiểm tra trang tham chiếu.')
VISUAL_OK = {'C1S:s3', 'C1S:s4'}  # slide dạng ảnh, đã đọc trực quan
for q in Q:
    k = q['id']
    for f in ['ch','tp','ty','q','st','e','k','law','ref','d']:
        if f not in q: errs.append(f'{k}: thiếu {f}')
    if q['ty'] in ('mcq','tf'):
        if not (0 <= q['a'] < len(q['o'])): errs.append(f'{k}: a ngoài phạm vi')
        if len(q.get('w', [])) != len(q['o']): errs.append(f'{k}: w {len(q.get("w",[]))} != o {len(q["o"])}')
    else:
        if 'model' not in q: errs.append(f'{k}: essay thiếu model')
    if q['st'] not in ('v','r','old'): errs.append(f'{k}: st lạ')
    for d, p in (q['ref'] if pages is not None else []):
        key = DOCS[d]['key'] + str(p)
        if key not in pages or (len(pages[key].strip()) < 5 and key not in VISUAL_OK):
            errs.append(f'{k}: tham chiếu {d} {p} không tồn tại/trống')
used = collections.defaultdict(list)
for ex in EXAMS:
    for it in ex['items']:
        if it['id'] not in byid: errs.append(f'{ex["id"]}#{it["no"]}: id {it["id"]} không có'); continue
        q = byid[it['id']]
        used[it['id']].append({'exam': ex['id'], 'no': it['no'], 'page': it['page']})
        if it['perm'] is not None:
            if sorted(it['perm']) != list(range(len(q['o']))): errs.append(f'{ex["id"]}#{it["no"]}: perm sai')
for q in Q:
    if q['id'] not in used: errs.append(f'{q["id"]}: không thuộc đề/bộ nào')
if errs:
    print('\n'.join(errs)); sys.exit(1)

# ---------- output ----------
ex_names = {e['id']: e['name'] for e in EXAMS}
for q in Q:
    q['src'] = used[q['id']]
out = {'version': '2026-12-17', 'chapters': CHAPTERS, 'docs': {k: {'name': v['name'], 'unit': v['unit']} for k, v in DOCS.items()},
       'exams': [{k: v for k, v in e.items()} for e in EXAMS], 'questions': Q}
os.makedirs(os.path.join(ROOT, 'site'), exist_ok=True)
json.dump(out, open(os.path.join(ROOT, 'site', 'bank.json'), 'w'), ensure_ascii=False, separators=(',', ':'))

# inventory
n_items = sum(len(e['items']) for e in EXAMS)
per_ch = collections.Counter(q['ch'] for q in Q)
per_ty = collections.Counter(q['ty'] for q in Q)
per_st = collections.Counter(q['st'] for q in Q)
multi = [q for q in Q if len(used[q['id']]) > 1]
stats = {'files': 15, 'exams': len(EXAMS), 'extracted': n_items, 'unique': len(Q), 'dupes': n_items - len(Q),
         'per_ch': dict(sorted(per_ch.items())), 'per_ty': dict(per_ty), 'per_st': dict(per_st),
         'per_exam': {e['id']: len(e['items']) for e in EXAMS}, 'multi': len(multi)}
json.dump(stats, open(os.path.join(ROOT, 'stats.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False, indent=1))
review = [q for q in Q if q['st'] in ('r', 'old')]
with open(os.path.join(ROOT, 'review_list.txt'), 'w') as f:
    for q in review:
        src = '; '.join(f'{ex_names[s["exam"]]} câu {s["no"]}' for s in used[q['id']])
        f.write(f'{q["id"]} [{q["st"]}] {src}\n   {q.get("nt","")}\n')
print('review:', len(review))
