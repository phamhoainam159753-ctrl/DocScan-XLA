# DocScan XLA — Ứng dụng Quét Tài Liệu Tự Động (Đề 4)

Ứng dụng web chạy cục bộ xây dựng bằng **Python (`Flask` + `OpenCV`)** và **HTML5/CSS3/Vanilla JS**, đáp ứng đầy đủ các yêu cầu của **Đề 4: Tự động quét tài liệu** (học phần Xử lý ảnh số — FIT.HNUE).

## 1. Tính năng chính

1. **Tự động phát hiện và cắt vùng tài liệu:** Tự động tìm biên/4 góc trang giấy (có chấm điểm ưu tiên vùng sáng, tránh bắt nhầm nền tối/bám viền) và biến đổi phối cảnh (`warpPerspective`) làm phẳng tài liệu. Có nút **Toàn ảnh** để bỏ qua bước cắt nhanh và khung xem trực quan các bước tiền xử lý ảnh.
2. **Chỉnh sửa hình ảnh:** Kéo thả chỉnh lại 4 góc thủ công trên `<canvas>`, xoay ảnh (`-90°/+90°`), chỉnh độ sáng (`Brightness`), độ tương phản (`Contrast`), chọn bộ lọc (`Gốc`, `Tăng nét màu`, `Ảnh xám`, `Scan Đen-Trắng`, `Scan Otsu`) và bật/tắt làm sắc nét (`Unsharp Masking`).
3. **Chuyển đổi sang PDF:** Mặc định xuất **PDF văn bản đã nhận diện (OCR)** nhúng font Unicode tiếng Việt đầy đủ dấu (bôi đen/copy được, tự xuống dòng và tách trang A4); có tùy chọn chuyển sang **PDF hình ảnh tài liệu quét**.
4. **Nhận diện văn bản (OCR) đa engine:**
   - **Tự động (`EasyOCR` + `VietOCR`):** đọc tốt chữ in, chữ màu, ảnh chụp webcam và tự chuyển sang `VietOCR` khi gặp chữ viết tay độ tin cậy thấp.
   - **VietOCR AI (`vgg_transformer`):** chuyên nhận diện chữ viết tay Tiếng Việt & Tiếng Anh.
   - **Tesseract OCR (`vie+eng`):** dự phòng nhẹ cho văn bản in chuẩn A4, hỗ trợ chọn chế độ bố cục (`PSM`).
5. **Đa nguồn ảnh & Giao diện đơn giản:** Hỗ trợ kéo thả/chọn nhiều file ảnh (`.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.tif`) từ máy tính hoặc điện thoại (tự xoay đúng hướng EXIF) và chụp trực tiếp từ **Camera/Webcam**.
6. **Lưu trữ thư mục cố định:** Tự động lưu trọn bộ kết quả (`.pdf`, ảnh `page_XX.png`, file OCR `.txt`, `metadata.json`) vào thư mục cố định cấu hình được trên máy (mặc định `scanned_documents/`).
7. **Xử lý lỗi & báo cáo chi tiết:** Hiển thị rõ mã lỗi, nguyên nhân và hướng khắc phục cho các trường hợp ảnh sai định dạng, ảnh mờ/thiếu sáng, không phát hiện được tài liệu, lỗi xuất PDF, lỗi OCR và lỗi ghi thư mục.

## 2. Ánh xạ thuật toán XLA theo Giáo trình (Chương 1–7)

| Chương | Kỹ thuật áp dụng | Vị trí mã nguồn |
|---|---|---|
| Ch. 1 | Ma trận ảnh `uint8`, chuyển đổi RGB/BGR/Gray, chuẩn hóa EXIF | `app/core/io_utils.py` |
| Ch. 2 | Histogram, biến đổi tuyến tính sáng/tương phản, CLAHE, phân ngưỡng Otsu | `app/core/quality.py`, `app/core/enhancer.py` |
| Ch. 3 | Lọc Gaussian, lọc Bilateral giữ cạnh, Unsharp Masking | `app/core/detector.py`, `app/core/enhancer.py` |
| Ch. 4 | Đo độ nét / phát hiện ảnh mờ bằng phổ biên độ FFT kết hợp Laplacian | `app/core/quality.py` |
| Ch. 5 | Không gian màu Lab (CLAHE trên kênh `L`), cân bằng trắng Gray World | `app/core/detector.py`, `app/core/enhancer.py` |
| Ch. 6 | Ngưỡng thích nghi (Adaptive), Opening/Closing, khử bóng đổ, Contours | `app/core/detector.py`, `app/core/enhancer.py` |
| Ch. 7 | Phát hiện biên Canny tự động theo trung vị, Hough Lines dự phòng | `app/core/detector.py` |

## 3. Cài đặt & Mở ứng dụng từ bên ngoài (Windows)

### Cách 1 (Gửi nhóm — 1 file `.exe` độc lập): `dist\DocScan_XLA.exe`

- Chỉ cần gửi file **`dist\DocScan_XLA.exe`** (~77 MB) cho thành viên nhóm.
- **Double-click** `DocScan_XLA.exe` → app tự khởi động và mở đúng **1 tab** trình duyệt tại `http://127.0.0.1:5000`.
- Nếu máy khác chưa có Tesseract OCR, app tự tải và cài ngầm (không cần quyền Admin) + chép sẵn `vie.traineddata` và `eng.traineddata`.
- *(Bản `.exe` dùng **Tesseract OCR** cho gọn nhẹ để dễ gửi qua Zalo/Messenger/Drive.)*

### Cách 2 (Chạy từ mã nguồn — 1 click): Nhấp đúp `start.bat`

Chỉ cần nhấp đúp vào tệp **`start.bat`** trong thư mục dự án. Bộ khởi chạy ([scripts/launch.ps1](scripts/launch.ps1)) sẽ tự động:
1. Kiểm tra / tạo môi trường ảo Python `.venv`.
2. Cài đặt các thư viện Python còn thiếu từ `requirements.txt`.
3. Kiểm tra / tự động cài đặt Tesseract OCR (không cần quyền Admin) và tải gói ngôn ngữ `eng` + `vie`.
4. Khởi chạy ứng dụng và tự động mở đúng **1 tab** trình duyệt tại `http://127.0.0.1:5000`.

*(Giữ cửa sổ dòng lệnh mở khi đang sử dụng; đóng cửa sổ hoặc nhấn `Ctrl+C` để tắt ứng dụng.)*

### Cách 3: Cài đặt thủ công qua dòng lệnh

#### Yêu cầu
- **Python 3.11**
- **Tesseract OCR** (đã kèm gói ngôn ngữ `eng` và `vie`)

#### Các bước cài đặt

```powershell
# 1. Tạo môi trường ảo Python 3.11
py -3.11 -m venv .venv

# 2. Cài đặt thư viện Python cơ bản
.\.venv\Scripts\pip.exe install -r requirements.txt

# 3. Cài đặt Tesseract OCR (nếu chưa có)
# Tải bộ cài UB-Mannheim Tesseract-OCR 5.4.0 và cài vào:
#   %LOCALAPPDATA%\Programs\Tesseract-OCR  (hoặc C:\Program Files\Tesseract-OCR)
# Sau đó tải vie.traineddata và eng.traineddata từ:
#   https://github.com/tesseract-ocr/tessdata_fast
# vào thư mục tessdata của Tesseract (hoặc thư mục tessdata\ của dự án).

# 4. (Tùy chọn) Cài model AI đọc ảnh chụp/chữ màu/chữ viết tay (EasyOCR + VietOCR)
.\.venv\Scripts\pip.exe install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\pip.exe install easyocr
.\.venv\Scripts\pip.exe install vietocr --no-deps
.\.venv\Scripts\pip.exe install einops gdown prefetch_generator
```

#### Khởi chạy ứng dụng

```powershell
.\.venv\Scripts\python.exe run.py
```

Mở trình duyệt tại địa chỉ: `http://127.0.0.1:5000`

*(Tùy chọn: có thể đổi cổng bằng biến môi trường `PORT`, hoặc chạy `HOST=0.0.0.0` để truy cập từ điện thoại cùng mạng Wi-Fi. Hướng dẫn thao tác bên trong app xem tại nút **Hướng dẫn sử dụng** trên thanh tiêu đề.)*

### Tự đóng gói lại file `.exe`

```powershell
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean DocScan_XLA.spec
```

File kết quả xuất ra tại `dist\DocScan_XLA.exe`.

## 4. Chạy bộ kiểm thử tự động & đánh giá ảnh thật

### a) Kiểm thử tự động (`pytest` — **25/25 PASSED**)

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### b) Đánh giá trên tập ảnh thật có đáp án (`eval/`)

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_real_images.py
```

Tập dữ liệu [eval/ground_truth.json](eval/ground_truth.json) gồm **11 ảnh thật** (4 ảnh chụp tài liệu trên bàn từ nguồn công khai không chứa thông tin cá nhân + 7 ảnh thật trong `Mẫu ảnh thử/`). Báo cáo chi tiết lưu tại [eval/EVAL_REPORT.md](eval/EVAL_REPORT.md) và [eval/eval_results.json](eval/eval_results.json):

- **Phát hiện 4 góc tài liệu (4 ảnh chụp thực tế):** **4/4 (100%)**, IoU trung bình **0.9151**, sai số góc trung bình **45.66 px (2.29% đường chéo)**.
- **OCR (11 ảnh thật):** `auto` (`EasyOCR` + `VietOCR`) đạt Char Acc TB **75.96%** (CER `0.2404`); `vietocr` đạt **69.60%**; `tesseract` đạt **56.72%** (riêng văn bản in rõ nét đạt **95.47–97.33%** và nhanh nhất ~**2.56s**/ảnh).

Bộ test trong thư mục `tests/` kiểm tra:
- Phát hiện 4 góc & làm phẳng phối cảnh trên 5 điều kiện ảnh: sáng đều, nghiêng phối cảnh mạnh, bóng đổ không đều, thiếu sáng, nền nhiễu phức tạp.
- Báo lỗi `DOCUMENT_NOT_FOUND` khi ảnh không có tài liệu và cảnh báo `IMAGE_QUALITY_WARNING` khi ảnh mờ/thiếu sáng.
- Xoay, chỉnh độ sáng/tương phản không tràn số `uint8`, và 5 chế độ lọc Scan + làm sắc nét.
- OCR tiếng Việt + tiếng Anh và xử lý lỗi khi thiếu Tesseract.
- Xuất PDF 1 & nhiều trang (kiểm tra `%PDF-` và số trang thực tế), lưu trữ thư mục cố định và kiểm tra đường dẫn không hợp lệ.
- Kiểm thử end-to-end toàn bộ REST API Flask.

## 5. Cấu trúc thư mục lưu trữ cố định

Mặc định tài liệu được lưu vào `./scanned_documents/` (có thể đổi trong nút **Thư mục lưu** trên giao diện hoặc sửa `output_dir` trong `config.json`). **Mỗi khi bấm `Xuất PDF & Lưu tất cả trang`** (không phải mỗi lần mở app), hệ thống tạo 1 thư mục con có gắn thời gian để không ghi đè file cũ:

```text
scanned_documents/
└── <ten_tai_lieu>_<YYYYMMDD_HHMMSS>/
    ├── <ten_tai_lieu>.pdf        # File kết quả chính (văn bản OCR hoặc ảnh quét)
    ├── page_01.png               # Ảnh trang đã cắt & chỉnh sửa (để đối chiếu gốc)
    ├── <ten_tai_lieu>_ocr.txt    # Bản chữ thuần UTF-8 để copy nhanh & nút tải TXT
    └── metadata.json             # Thông tin quản lý cho mục Lịch sử trên giao diện
```

## 6. Bảng mã lỗi & Cách xử lý thường gặp

| Mã lỗi | Nguyên nhân | Cách khắc phục |
|---|---|---|
| `INVALID_FILE_FORMAT` | Tệp không phải ảnh hợp lệ, rỗng hoặc sai đuôi | Dùng ảnh `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.tif`, `.tiff`. |
| `FILE_TOO_LARGE` | Dung lượng ảnh vượt quá 20 MB | Nén ảnh hoặc giảm độ phân giải trước khi tải lên. |
| `IMAGE_QUALITY_WARNING` | Ảnh bị mờ (chỉ số nét FFT/Laplacian thấp), thiếu sáng hoặc lóa | Giữ chắc tay khi chụp, đảm bảo đủ sáng, hoặc dùng thanh trượt Độ sáng/Tương phản & Làm sắc nét. |
| `DOCUMENT_NOT_FOUND` | Không tìm thấy khung tứ giác tài liệu (`>= 10%` diện tích ảnh) | Kéo chỉnh 4 điểm đỏ thủ công trên ảnh gốc, hoặc chụp lại trên nền tương phản rõ hơn. |
| `OCR_ENGINE_UNAVAILABLE` | Chưa cài Tesseract OCR hoặc thiếu tệp `vie.traineddata` / `eng.traineddata` | Cài Tesseract OCR và đặt file ngôn ngữ vào thư mục `tessdata`; kiểm tra `tesseract_cmd` trong `config.json`. |
| `OCR_FAILED` | Tesseract gặp lỗi khi trích xuất chữ | Thử chọn bộ lọc **Scan Đen-Trắng** hoặc **Làm sắc nét** rồi chạy lại OCR. |
| `PDF_EXPORT_FAILED` | Chưa có trang nào hoặc lỗi tạo tệp PDF | Đảm bảo có ít nhất 1 trang hợp lệ trong danh sách trước khi bấm Xuất PDF. |
| `STORAGE_WRITE_FAILED` | Thư mục lưu cố định không tồn tại, là tệp tin hoặc không có quyền ghi | Mở **Thư mục lưu** trên thanh tiêu đề và chọn thư mục hợp lệ có quyền ghi. |
