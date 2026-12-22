"""Kiểm thử tự động PLDC Learning Hub (sau khi sửa lỗi nút Tiếp tục).

Chạy:  python3 test/e2e_v2.py [đường_dẫn_thư_mục_site]
Phục vụ thư mục site/ ở cổng 8765. Supabase được giả lập (không chạm dữ liệu thật).
"""
import json, os, sys, threading, http.server, socketserver, functools, time, re
from playwright.sync_api import sync_playwright, expect

SITE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
PORT = 8765
BASE = f'http://127.0.0.1:{PORT}/'
BANK = json.load(open(os.path.join(SITE, 'bank.json'), encoding='utf-8'))
QM = {q['id']: q for q in BANK['questions']}

# Dữ liệu tài khoản dựng lại theo đúng trạng thái người dùng báo lỗi: Chương 2 – Ngẫu nhiên, câu 3/18
# (câu 3 = P14; từ 2026-12-22 P14 đã được chuyển từ tự luận sang trắc nghiệm, xem Test 1 bên dưới)
RESUME = {"i": 2, "ans": {"P01": 2, "P02": 0}, "ids": ["P01","P02","P14","P13","P10","P09","P05","P15","P12","P17","P16","P08","P03","P06","P11","P07","P04","P18"],
          "src": None, "back": "#chapter-2", "done": {"P01": True, "P02": True}, "exam": None, "mode": "practice", "self": {}, "time": 0,
          "label": "Chương 2 – Ngẫu nhiên", "notes": {}, "order": {}, "start": 1797565072471, "submitted": False}
Q2 = {"P01":{"c":1,"m":False,"n":2,"t":1797565086219,"wr":True,"last":0},"P02":{"c":2,"n":2,"t":1797565139456,"last":1},
      "P03":{"c":0,"m":False,"n":1,"t":1797556534622,"wr":True,"last":0},"P04":{"c":1,"n":1,"t":1797557617020,"last":1},
      "P05":{"c":0,"m":False,"n":1,"t":1797557633732,"wr":True,"last":0},"P06":{"c":1,"n":1,"t":1797557651468,"last":1},
      "P07":{"c":0,"m":False,"n":1,"t":1797557659076,"wr":True,"last":0},"P08":{"c":0,"m":False,"n":1,"t":1797557681364,"wr":True,"last":0},
      "P09":{"c":1,"n":1,"t":1797557693499,"last":1},"P10":{"c":1,"n":1,"t":1797564350729,"last":1},
      "P11":{"c":0,"m":False,"n":1,"t":1797564480054,"wr":True,"last":0},"P12":{"c":0,"m":False,"n":1,"t":1797564767207,"wr":True,"last":0},
      "P13":{"c":1,"n":1,"t":1797564858238,"last":1}}
USER_STATE = {"v": 1, "q": Q2, "hist": [], "days": {}, "resume": RESUME, "prefs": {"hideExp": False, "shuffle": False},
              "exams": {"hk211c3": {"c": 39, "n": 40, "t": 1797516182367, "score": 9.8}}}

MOCK_SB = """
window.__saved=[];window.__remote=%s;
window.supabase={createClient:function(){
  var b={select:function(){return b},eq:function(){return b},maybeSingle:async function(){return {data:window.__remote?{data:window.__remote}:null,error:null}},
         upsert:async function(row){window.__saved.push(JSON.parse(JSON.stringify(row.data)));window.__remote=JSON.parse(JSON.stringify(row.data));return {error:null}}};
  return {auth:{getSession:async function(){return {data:{session:{user:{id:'u1',email:'sv@example.com'}}}}},onAuthStateChange:function(){},signOut:async function(){}},
          from:function(){return b}};}};
"""

results = []
def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('  ✓ ' if cond else '  ✗ ') + name + (f' — {detail}' if detail and not cond else ''))
    return cond

def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)
    h.log_message = lambda *a: None
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

def new_page(browser, mode, local=None, remote=None, viewport=(1280, 900), clock=False):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]}, locale='vi-VN')
    page = ctx.new_page()
    page.errors = []
    page.on('pageerror', lambda e: page.errors.append(str(e)))
    page.on('console', lambda m: page.errors.append(m.text) if m.type == 'error' and 'favicon' not in m.text else None)
    if mode == 'guest':
        page.route('**/config.js', lambda r: r.fulfill(content_type='application/javascript', body='window.PLDC_CONFIG={supabaseUrl:"",supabaseAnonKey:""};'))
    else:
        page.route('**/cdn.jsdelivr.net/**', lambda r: r.fulfill(content_type='application/javascript', body=MOCK_SB % json.dumps(remote)))
    if local is not None:
        page.add_init_script(f"if(!sessionStorage.getItem('seeded')){{localStorage.setItem('pldc.v1',{json.dumps(json.dumps(local))});sessionStorage.setItem('seeded','1')}}")
    if clock:
        page.clock.install()
    return ctx, page

def S(page):
    return page.evaluate("JSON.parse(localStorage.getItem('pldc.v1')||'null')")

def ready(page, url=BASE):
    page.goto(url)
    page.wait_for_function("document.querySelector('#app .loading')===null")

def redo(page, qid):
    page.locator(f'details:has([data-redo="{qid}"]) summary').click()
    page.click(f'[data-redo="{qid}"]')
    page.wait_for_timeout(150)
    if page.locator('.dlg').count(): page.click('.dlg [data-yes]')
    page.wait_for_selector('.qtext')

def quiz_head(page):
    return page.locator('.qhead b').inner_text()

def no_err_view(page):
    return page.locator('text=Đã xảy ra lỗi khi hiển thị trang').count() == 0

def answer_current(page, correct=True):
    """Trả lời câu đang hiển thị (trắc nghiệm/nhận định/tự luận) theo đúng hoặc sai."""
    sess = page.evaluate("JSON.parse(localStorage.getItem('pldc.v1')).resume")
    qid = sess['ids'][sess['i']]
    q = QM[qid]
    if q['ty'] == 'essay':
        page.click('#showModel')
        page.click('[data-self="1"]' if correct else '[data-self="0"]')
    else:
        target = q['a'] if correct else (q['a'] + 1) % len(q['o'])
        page.click(f'button.op[data-o="{target}"]')
    return qid

def main():
    srv = serve()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])

        print('Test 1 – Tiếp tục học (tài khoản Supabase giả lập, dữ liệu như của người dùng)')
        ctx, page = new_page(browser, 'sb', local=None, remote=USER_STATE)
        ready(page)
        btn = page.locator('#resume')
        page.wait_for_function("document.querySelector('#who').textContent.includes('sv@example.com')")
        check('Trang chủ hiện nút “Tiếp tục: Chương 2 – Ngẫu nhiên (câu 3/18)”', btn.inner_text().strip() == 'Tiếp tục: Chương 2 – Ngẫu nhiên (câu 3/18)', btn.inner_text())
        btn.click()
        page.wait_for_selector('.qtext', timeout=3000)
        check('Chuyển đến trang làm bài, đúng câu 3/18', quiz_head(page) == 'Câu 3/18', quiz_head(page))
        check('Đúng Chương 2 và đúng câu P14 (trắc nghiệm)', page.locator('.qwrap .row .chip').first.inner_text().startswith('Chương 2.') and QM['P14']['q'][:40] in page.locator('.qtext').inner_text())
        check('Không có lỗi hiển thị', no_err_view(page))
        answer_current(page, True)
        check('Trắc nghiệm: chọn đáp án đúng, hiện phản hồi đúng và đánh dấu đúng trên bảng câu', page.locator('.fb.ok').count() == 1 and page.locator('.pal button.cur.ok').count() == 1)
        page.click('#next')
        check('Câu tiếp theo: 4/18 (P13)', quiz_head(page) == 'Câu 4/18')
        page.click(f'button.op[data-o="{QM["P13"]["a"]}"]')
        check('Chọn đáp án, hiện phản hồi đúng', page.locator('.fb.ok').count() == 1)
        page.wait_for_timeout(1600)
        saved = page.evaluate('window.__saved')
        check('Tiến độ được lưu lên máy chủ (câu 4/18, P14 đã làm)', saved and saved[-1]['resume']['i'] == 3 and saved[-1]['resume']['done'].get('P14') and saved[-1]['resume']['done'].get('P13'))
        check('Không có lỗi console', not page.errors, '; '.join(page.errors))
        ctx.close()

        print('Test 1b – Tiếp tục học ở chế độ khách (dữ liệu trên trình duyệt), bấm hai lần liên tiếp')
        ctx, page = new_page(browser, 'guest', local=USER_STATE)
        ready(page)
        page.click('#resume')
        page.wait_for_selector('.qtext')
        check('Khách: mở đúng câu 3/18', quiz_head(page) == 'Câu 3/18')
        page.click('nav.main a[href="#home"]'); page.click('#resume')
        check('Quay về trang chủ rồi Tiếp tục lại: vẫn đúng câu 3/18', quiz_head(page) == 'Câu 3/18')
        check('Không có lỗi console', not page.errors, '; '.join(page.errors))

        print('Test 2 – Refresh')
        page.click('#next'); page.click('#next')
        cur = page.evaluate("JSON.parse(localStorage.getItem('pldc.v1')).resume")
        qid = answer_current(page, True)
        page.reload(); page.wait_for_selector('.qtext')
        check('Tải lại trên #quiz: giữ nguyên câu 5/18 và đáp án đã chọn', quiz_head(page) == 'Câu 5/18' and page.locator('.fb.ok').count() == 1, quiz_head(page))
        ready(page, BASE + '#home')
        check('Trang chủ sau khi tải lại: “câu 5/18”', '(câu 5/18)' in page.locator('#resume').inner_text())
        ctx.close()

        print('Test 3 – Chuyển chương')
        ctx, page = new_page(browser, 'guest', local=None)
        ready(page, BASE + '#chapter-1')
        page.click('#chf button.btn.pri')
        page.wait_for_selector('.qtext')
        a1 = answer_current(page, True); page.click('#next'); a2 = answer_current(page, False)
        ready(page, BASE + '#chapter-2')
        page.click('label.opt:has(input[value=rand])'); page.click('#chf button.btn.pri')
        dlg = page.locator('.dlg')
        check('Xác nhận trước khi thay lượt đang làm dở', dlg.count() == 1 and 'lượt làm dở' in dlg.inner_text())
        page.click('.dlg [data-yes]')
        page.wait_for_selector('.qtext')
        ids = page.evaluate("JSON.parse(localStorage.getItem('pldc.v1')).resume.ids")
        check('Chương 2 ngẫu nhiên: 18 câu, không trùng', len(ids) == 18 and len(set(ids)) == 18 and all(i.startswith('P') for i in ids))
        answer_current(page, True)
        ready(page, BASE + '#chapter-1')
        kpi = page.locator('.card .kpi').first.inner_text()
        check('Quay lại Chương 1: vẫn còn 2/17 câu đã làm', kpi == '2/17', kpi)
        st = S(page)
        check('Kết quả Chương 1 còn nguyên trong dữ liệu', st['q'][a1]['c'] == 1 and st['q'][a2]['wr'] is True)
        check('Không có lỗi console', not page.errors, '; '.join(page.errors))
        ctx.close()

        print('Test 4 – Câu sai')
        ctx, page = new_page(browser, 'guest', local=None)
        ready(page, BASE + '#chapter-4')
        page.click('#chf button.btn.pri'); page.wait_for_selector('.qtext')
        wid = answer_current(page, False)
        check('Trả lời sai hiện phản hồi đỏ', page.locator('.fb.bad').count() == 1)
        ready(page, BASE + '#mistakes')
        check('Câu sai xuất hiện trong sổ tay', page.locator(f'[data-redo="{wid}"]').count() == 1)
        ready(page, BASE + '#home')
        check('Trang chủ: 1 câu trong sổ tay', '1 câu trong sổ tay' in page.locator('.hero').inner_text())
        # trả lời sai thêm lần nữa: không lưu trùng
        ready(page, BASE + '#mistakes'); redo(page, wid)
        answer_current(page, False)
        ready(page, BASE + '#mistakes')
        check('Sai lần 2: sổ tay vẫn chỉ 1 mục, ghi “Sai 2/2 lần”', page.locator('details.card').count() == 1 and 'Sai 2/2 lần' in page.locator('details.card').inner_text())
        redo(page, wid); answer_current(page, True)
        ready(page, BASE + '#mistakes')
        check('Đúng lần 1: vẫn trong sổ tay, “đúng liên tiếp 1/2”', 'đúng liên tiếp 1/2' in page.locator('details.card').inner_text())
        redo(page, wid); answer_current(page, True)
        ready(page, BASE + '#mistakes')
        check('Đúng 2 lần liên tiếp: rời sổ tay, tính là đã nắm vững', page.locator('details.card').count() == 0 and 'Đã nắm vững: 1 câu' in page.locator('#app').inner_text())
        ready(page, BASE + '#stats')
        txt = page.locator('#app').inner_text()
        check('Thống kê cập nhật: 1 câu đã làm, 50% (2/4 lượt), 1 nắm vững, 0 câu sai', '1/195' in txt and '50%' in txt and '2/4 lượt' in txt, txt[:200])
        check('Không có lỗi console', not page.errors, '; '.join(page.errors))
        ctx.close()

        print('Test 5 – Luyện đề (HK211 Ca 3, 50 phút)')
        ctx, page = new_page(browser, 'guest', local=None, clock=True)
        ready(page, BASE + '#exams')
        page.click('[data-exam="hk211c3"]'); page.wait_for_selector('.qtext')
        ex = next(e for e in BANK['exams'] if e['id'] == 'hk211c3')
        order_ok = True
        for k in range(3):
            if QM[ex['items'][k]['id']]['q'][:30] not in page.locator('.qtext').inner_text(): order_ok = False
            page.click(f'button.op >> nth=0'); page.click('#next')
        check('Thứ tự câu giữ nguyên theo đề gốc (3 câu đầu)', order_ok)
        check('Không hiện đáp án/giải thích trước khi nộp', page.locator('.fb, .exp').count() == 0)
        page.click('.pal button[data-go="1"]')
        check('Điều hướng bằng bảng câu: về câu 2, đáp án đã chọn còn nguyên', quiz_head(page) == 'Câu 2/40' and page.locator('button.op.sel').count() == 1)
        page.click('.pal button[data-go="39"]'); check('Nhảy tới câu 40', quiz_head(page) == 'Câu 40/40')
        t0 = page.locator('#timer').inner_text()
        page.clock.run_for(65_000)
        t1 = page.locator('#timer').inner_text()
        check('Đồng hồ đếm ngược chạy (50:00 → 48:55)', t0 in ('50:00', '49:59') and t1 in ('48:55', '48:54'), f'{t0} → {t1}')
        page.click('#submit2'); page.click('.dlg [data-yes]'); page.wait_for_selector('text=Kết quả:')
        res = page.locator('#app').inner_text()
        check('Nộp bài: 3 đúng, 0 sai, 37 bỏ trống, 0.8/10', '0.8/10' in res and re.search(r'3\s*câu đúng', res) and re.search(r'37\s*câu chưa trả lời', res), res[:160])
        page.click('#review'); page.wait_for_selector('.qtext')
        check('Xem lại: hiện đáp án + giải thích, phương án bị khóa', page.locator('.fb').count() == 1 and page.locator('.exp').count() == 1 and page.locator('button.op[disabled]').count() == len(QM[ex['items'][0]['id']]['o']))
        before = S(page)['q']
        page.keyboard.press('b')
        check('Sau khi nộp không đổi được đáp án', S(page)['q'] == before and page.evaluate("document.querySelector('.op.sel')")is None)
        ready(page, BASE + '#exams')
        check('Trang đề lưu điểm lần gần nhất 0.8/10', 'Lần gần nhất: 0.8/10' in page.locator('#app').inner_text())
        # hết giờ: tự nộp
        page.click('[data-exam="hk211c2"]'); page.wait_for_selector('.qtext'); page.click('button.op >> nth=0')
        page.clock.run_for(50 * 60_000 + 2000)
        page.wait_for_selector('text=Kết quả:', timeout=5000)
        check('Hết giờ: bài được nộp tự động, có kết quả', 'Đề thi cuối kỳ HK211 – Ca 2' in page.locator('h1').inner_text())
        check('Không có lỗi console', not page.errors, '; '.join(page.errors))
        ctx.close()

        print('Test 6 – Đồng bộ số liệu giữa trang chủ, thống kê, sổ tay')
        ctx, page = new_page(browser, 'guest', local=USER_STATE)
        ready(page)
        page.click('#resume'); page.wait_for_selector('.qtext')
        for k in range(5):
            answer_current(page, k % 2 == 0)
            if page.locator('#next').count(): page.click('#next')
        st = S(page)
        done = sum(1 for v in st['q'].values() if v.get('n'))
        nn = sum(v.get('n', 0) for v in st['q'].values()); cc = sum(v.get('c', 0) for v in st['q'].values())
        wr = sum(1 for v in st['q'].values() if v.get('wr') and not v.get('m'))
        acc = round(cc * 100 / nn)
        ready(page, BASE + '#home'); home = page.locator('.hero').inner_text()
        ready(page, BASE + '#stats'); stats = page.locator('#app').inner_text()
        ready(page, BASE + '#mistakes'); mist = page.locator('details.card').count()
        check(f'Trang chủ khớp dữ liệu ({done}/195, đúng {acc}%, {wr} câu sổ tay)', f'{done}/195' in home and f'Tỷ lệ đúng {acc}%' in home and f'{wr} câu trong sổ tay' in home, home)
        check('Thống kê khớp dữ liệu', f'{done}/195' in stats and f'{acc}%' in stats and f'({cc}/{nn} lượt)' in stats)
        check('Sổ tay khớp dữ liệu', mist == wr, f'{mist} vs {wr}')
        ctx.close()

        print('Test 7 – Hiển thị và trả lời toàn bộ 195 câu (mọi loại câu) trong một lượt')
        ctx, page = new_page(browser, 'guest', local=None)
        ready(page, BASE + '#search')
        page.click('#sf button.btn.pri'); page.click('#practiceFound'); page.wait_for_selector('.qtext')
        bad = []
        for k in range(195):
            if not no_err_view(page) or page.locator('.qtext').count() != 1: bad.append(k); break
            answer_current(page, k % 3 != 0)
            if page.locator('.exp, .model').count() == 0: bad.append(('noexp', k))
            if k < 194: page.keyboard.press('ArrowRight')
        check('Cả 195 câu hiển thị, trả lời và hiện giải thích không lỗi', not bad, str(bad))
        page.click('#finish'); page.wait_for_selector('text=Kết quả:')
        check('Hoàn thành lượt: hiện trang kết quả ôn tập', page.locator('table.stack tbody tr').count() == 195)
        st = S(page)
        check('195/195 câu đã làm; phiên đang làm dở được xóa', sum(1 for v in st['q'].values() if v.get('n')) == 195 and st['resume'] is None)
        check('Không có lỗi console', not page.errors, '; '.join(page.errors))
        ctx.close()

        print('Test 8 – Phiên lưu bị hỏng / ID không tồn tại')
        broken = json.loads(json.dumps(USER_STATE)); broken['resume']['ids'] = ['XX1', 'P14', 'P13']; broken['resume']['i'] = 1
        del broken['resume']['order']; del broken['resume']['self']
        ctx, page = new_page(browser, 'guest', local=broken)
        ready(page)
        page.click('#resume'); page.wait_for_selector('.qtext')
        check('Bỏ ID lạ, bổ sung trường thiếu, mở đúng câu P14', quiz_head(page) == 'Câu 1/2' and QM['P14']['q'][:30] in page.locator('.qtext').inner_text(), quiz_head(page))
        gone = json.loads(json.dumps(USER_STATE)); gone['resume']['ids'] = ['XX1']
        ctx2, page2 = new_page(browser, 'guest', local=gone)
        ready(page2)
        check('Phiên toàn ID lạ: trang chủ hiện “Bắt đầu ôn tập”, không treo', page2.locator('#resume').count() == 0 and page2.locator('text=Bắt đầu ôn tập').count() == 1)
        check('Không có lỗi console', not page.errors and not page2.errors, '; '.join(page.errors + page2.errors))
        ctx.close(); ctx2.close()

        print('Test 9 – Không kết nối được máy chủ / không tải được ngân hàng câu hỏi')
        ctx, page = new_page(browser, 'sb', local=USER_STATE, remote=None)
        page.unroute('**/cdn.jsdelivr.net/**'); page.route('**/cdn.jsdelivr.net/**', lambda r: r.abort())
        ready(page)
        page.wait_for_function("document.querySelector('#who').textContent.includes('chưa kết nối')")
        check('Mất kết nối máy chủ: vẫn dùng được ở chế độ khách', page.locator('#resume').count() == 1)
        page.click('#resume'); page.wait_for_selector('.qtext'); check('…và vẫn tiếp tục được câu 3/18', quiz_head(page) == 'Câu 3/18')
        ctx.close()
        ctx, page = new_page(browser, 'guest')
        page.route('**/bank.json', lambda r: r.fulfill(status=503, body='x'))
        page.goto(BASE)
        page.wait_for_selector('text=Không tải được ngân hàng câu hỏi')
        check('Lỗi tải ngân hàng câu hỏi: có thông báo và nút Thử lại', page.locator('text=Thử lại').count() == 1)
        ctx.close()

        print('Test 10 – Di động 390px: không tràn ngang ở trang làm bài')
        ctx, page = new_page(browser, 'guest', local=USER_STATE, viewport=(390, 844))
        ready(page); page.click('#resume'); page.wait_for_selector('.qtext')
        w1 = page.evaluate('document.documentElement.scrollWidth')
        page.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mobile_quiz.png'))
        check('Không tràn ngang (scrollWidth = 390)', w1 <= 390, str(w1))
        ctx.close()

        browser.close()
    srv.shutdown()
    ok = sum(1 for r in results if r[1]); print(f'\nKẾT QUẢ: {ok}/{len(results)} kiểm tra đạt')
    sys.exit(0 if ok == len(results) else 1)

if __name__ == '__main__':
    main()
