# PLDC Learning Hub – Mã nguồn và hướng dẫn triển khai

Website ôn tập môn Pháp luật Việt Nam đại cương (SP1007) – HCMUT.
**Website đang chạy:** https://hoangtrung1702ut-design.github.io/pldc-learning-hub/

Triển khai hiện tại:
- **Hosting:** GitHub Pages (miễn phí). Mỗi lần đẩy thay đổi lên nhánh `main`, workflow `.github/workflows/pages.yml` tự đưa thư mục `site/` lên lại trong khoảng 1 phút.
- **Tài khoản & tiến độ:** Supabase dự án `pldc-learning-hub` (gói Free, vùng Singapore). Bảng `public.progress` bật Row Level Security – mỗi người chỉ đọc/ghi được dữ liệu của chính mình. Đăng ký không cần xác nhận email; Site URL đã đặt về địa chỉ trên.
- `site/config.js` chỉ chứa URL và khóa **anon (công khai)**. Không có khóa service_role nào trong kho mã.
- `pages.json` (văn bản bài giảng dùng để kiểm tra trích dẫn) **không** được đưa lên kho công khai; `build.py` tự bỏ qua bước kiểm tra trang khi thiếu tệp này.
- Nếu một lần triển khai báo lỗi tạm thời, vào tab **Actions** của kho → chọn lần chạy → **Re-run all jobs**.

## Kiểm thử tự động

```bash
pip install playwright && playwright install chromium   # một lần
python3 test/e2e.py                                      # chạy 52 kiểm tra (Supabase được giả lập, không chạm dữ liệu thật)
```

Bộ kiểm thử bao gồm: tiếp tục lượt đang làm dở, tải lại trang, chuyển chương, sổ tay câu sai, luyện đề (đồng hồ, nộp bài, hết giờ tự nộp), đồng bộ số liệu giữa các trang, hiển thị cả 195 câu, dữ liệu phiên hỏng, mất kết nối máy chủ, giao diện di động. Nếu máy dùng Chrome cài sẵn, sửa `executable_path` trong `test/e2e.py`.

## Cập nhật 22/12/2026 – Bỏ câu tự luận

Đề thi cuối kỳ thật của môn không có câu tự luận, nên 15 câu trước đây ở dạng tự luận (P14–P18, D79, D84, D85, H47–H51, H58, H60) đã được chuyển thành trắc nghiệm 4 phương án, có đáp án và giải thích từng phương án, để luyện thi sát với đề thi thật. Ngân hàng câu hỏi hiện có 195 câu, gồm 168 trắc nghiệm và 27 nhận định Đúng/Sai, không còn câu tự luận nào. Mã nguồn vẫn hỗ trợ loại `essay` (phòng khi cần dùng lại sau này) nhưng hiện không có câu nào thuộc loại đó.

## Cập nhật 23/12/2026 – Thêm 4 bộ quiz ôn tập tự biên soạn (160 câu)

Bổ sung 4 bộ "quiz ôn tập" mới – `bank/ch1_quiz.json` (N18–N57, Chương 1), `bank/ch3_quiz.json` (D86–D125, Chương 3), `bank/ch4_quiz.json` (L16–L55, Chương 4), `bank/ch5_quiz.json` (H61–H100, Chương 5) – 40 câu lý thuyết/chương, 160 câu tổng cộng, do AI biên soạn trực tiếp từ toàn bộ nội dung slide bài giảng gốc (đọc đầy đủ, không chỉ mục lục), **không** trích từ một đề thi thực tế cụ thể nào. Mỗi câu có đáp án, giải thích từng phương án sai/đúng và trích dẫn điều luật/slide riêng (trường `ref`). Không bao gồm bài tập tính toán (chia thừa kế, tổng hợp hình phạt…) – chỉ câu hỏi khái niệm, đặc điểm, nguyên tắc, phân loại, nhận định đúng/sai, tình huống áp dụng lý thuyết ngắn.

Các bộ này được khai báo trong `build.py` (`EXAMS`) với `kind:'quiz'` (giao diện hiển thị nhãn "Bộ quiz ôn tập", màu riêng, khác với "Đề thi" và "Bộ câu hỏi trên lớp") và dùng chung toàn bộ tính năng luyện đề đã có sẵn (chế độ luyện/thi, điều hướng, đánh dấu, chấm điểm, xáo câu/phương án, làm lại). Ngân hàng câu hỏi hiện có 355 câu duy nhất trong 10 đề thi/bộ câu hỏi (xem `INVENTORY.md` và `stats.json`).

## Quy tắc dữ liệu tiến độ

- Mọi trang (trang chủ, thống kê, sổ tay, ôn chương) đọc cùng một nguồn: đối tượng tiến độ `S` (lưu ở `localStorage` khóa `pldc.v1`, và bảng `public.progress` khi đăng nhập).
- Một câu sai rời sổ tay khi trả lời đúng **2 lần liên tiếp**, khi bấm “Đã nắm vững”, hoặc khi xóa khỏi danh sách.
- Lượt đang làm dở được lưu kèm thời điểm thay đổi (`rt`); khi gộp dữ liệu giữa máy và tài khoản, lượt mới hơn được giữ.

## 1. Cấu trúc thư mục

```
site/                 ← toàn bộ website (đưa thư mục này lên Vercel)
  index.html          giao diện + logic (HTML/CSS/JS thuần, không cần build)
  bank.json           ngân hàng câu hỏi đã dựng (sinh ra từ bank/ bằng build.py)
  config.js           cấu hình Supabase (để trống = chế độ khách)
bank/                 ngân hàng câu hỏi gốc, tách theo chương (sửa ở đây)
  ch1.json ch2.json ch3a.json ch3b.json ch4.json ch5a.json ch5b.json   (đề thi/bộ câu hỏi thực tế)
  ch1_quiz.json ch3_quiz.json ch4_quiz.json ch5_quiz.json              (4 bộ quiz ôn tập tự biên soạn, xem cập nhật 23/12/2026)
build.py              kiểm tra dữ liệu + dựng site/bank.json + báo cáo
supabase_schema.sql   bảng lưu tiến độ + chính sách bảo mật (RLS)
INVENTORY.md          báo cáo kiểm kê ngân hàng câu hỏi
review_list.txt       danh sách câu cần kiểm tra thủ công
```

## 2. Ba cách lưu tiến độ (tự động chọn)

| Cách | Khi nào | Dữ liệu |
|---|---|---|
| Chế độ khách | Luôn có, không cần đăng ký | Lưu trong trình duyệt đang dùng |
| Tài khoản Claude | Mở qua link Claude Artifact khi đã đăng nhập Claude | Lưu riêng tư theo tài khoản, đồng bộ nhiều thiết bị |
| Supabase | Bản tự triển khai trên Vercel, đã điền `config.js` | Đăng ký/đăng nhập email, lưu trên máy chủ, RLS chặn truy cập chéo |

Khi đăng nhập, dữ liệu khách đang có được gộp vào tài khoản.

## 3. Thiết lập cơ sở dữ liệu Supabase (miễn phí)

1. Vào https://supabase.com → **New project** (chọn region Singapore cho nhanh).
2. **SQL Editor → New query**, dán toàn bộ `supabase_schema.sql` → **Run**.
3. **Authentication → Sign In / Providers → Email**: bật Email. Muốn bạn bè đăng ký xong dùng ngay thì tắt *Confirm email*; nếu bật, họ phải bấm link xác nhận trong email.
4. **Authentication → URL Configuration**: đặt *Site URL* là địa chỉ Vercel của bạn (sau bước 4).
5. **Project Settings → API**: sao chép *Project URL* và khóa *anon public* (hoặc *publishable*).

## 4. Cấu hình môi trường

Mở `site/config.js` và điền:

```js
window.PLDC_CONFIG = {
  supabaseUrl: "https://xxxx.supabase.co",
  supabaseAnonKey: "eyJhbGciOi..."   // khóa anon/publishable – được phép để công khai
};
```

Khóa anon được thiết kế để nằm ở phía trình duyệt; an toàn là nhờ RLS trong `supabase_schema.sql`. **Không bao giờ** dán khóa `service_role` vào đây.

## 5. Đưa website lên Internet (Vercel)

Cách nhanh nhất (không cần cài gì):
1. Tạo kho GitHub mới, tải toàn bộ thư mục dự án lên.
2. Vào https://vercel.com → **Add New → Project** → chọn kho vừa tạo.
3. *Framework Preset*: **Other**; *Root Directory*: `site`; không có lệnh build.
4. **Deploy** → nhận đường dẫn dạng `https://pldc-learning-hub.vercel.app`.
5. Quay lại Supabase bước 3.4 để điền Site URL.

Mỗi lần bạn đẩy thay đổi lên GitHub, Vercel tự triển khai lại. Có thể dùng Netlify, Cloudflare Pages hoặc GitHub Pages tương tự (chỉ là website tĩnh).

Chạy thử trên máy: `cd site && python -m http.server 8000` rồi mở http://localhost:8000 (không mở trực tiếp file index.html vì trình duyệt chặn tải bank.json).

## 6. Bổ sung hoặc sửa câu hỏi

1. Mở file chương tương ứng trong `bank/` và thêm một đối tượng:

```json
{"id":"D86","ch":3,"tp":"Thừa kế theo pháp luật","ty":"mcq","d":2,
 "q":"Nội dung câu hỏi (giữ nguyên văn đề gốc)",
 "o":["Phương án A","Phương án B","Phương án C","Phương án D"],
 "a":1,
 "st":"v",
 "nt":"Ghi chú kiểm chứng (nếu có)",
 "srcAns":"Đáp án theo tài liệu đề thi (nếu đề có đáp án)",
 "e":"Giải thích bản chất kiến thức và vì sao đáp án đúng",
 "s":["Bước 1…","Bước 2…"],
 "w":["Lý do phương án A sai/đúng","…","…","…"],
 "k":"Kiến thức trọng tâm cần nhớ",
 "law":"Điều … BLDS 2015",
 "ref":[["TK",29],["TK",40]],
 "cur":"Ghi chú quy định hiện hành nếu luật đã thay đổi (không bắt buộc)"}
```

   - `ty`: `mcq` (trắc nghiệm), `tf` (Đúng/Sai, `o` = `["Đúng","Sai"]`), `essay` (tự luận – dùng `model` thay cho `o`, `a`, `w`).
   - `st`: `v` đã kiểm chứng, `r` cần kiểm tra lại, `old` đáp án theo luật cũ.
   - `d`: 1 nhớ, 2 hiểu, 3 vận dụng.
   - `ref`: mã tài liệu bài giảng + số trang/slide: `SL1` (slide Chương 1), `PL` (Chương_1_p2.pdf), `DS1` (Chương_3_P1.pdf), `TK` (Chương_3_P2.pdf – thừa kế), `DL` (slide đòi lại tài sản), `LD` (Chương 4 lao động), `HS` (Chương_2.pdf – luật hình sự), `SL5` (slide Chương 5).
2. Thêm câu vào một đề/bộ trong `build.py` (danh sách `EXAMS`). Một câu xuất hiện ở nhiều đề chỉ khai báo một lần; nếu đề khác xáo phương án, khai báo `perm` (thứ tự phương án hiển thị) và `ot` (chữ khác bản gốc) cho đề đó.
3. Chạy `python build.py`. Script dừng và báo lỗi nếu thiếu trường, sai chỉ số đáp án, sai hoán vị, trang tài liệu không tồn tại hoặc câu chưa thuộc đề nào. (Kiểm tra trang tài liệu cần file `pages.json` – mục lục trang bài giảng; nếu không có, xóa đoạn kiểm tra `ref` trong build.py.)
4. Đưa `site/bank.json` mới lên (Vercel tự cập nhật). Tiến độ người dùng giữ nguyên vì được lưu theo mã câu.

**Không đổi mã `id` của câu đã có** – tiến độ của người dùng gắn với mã này.

## 7. Phím tắt khi làm bài

A–E (hoặc 1–5) chọn đáp án · ← → chuyển câu · F đánh dấu · H ẩn/hiện giải thích.
