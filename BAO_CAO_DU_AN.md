# BÁO CÁO DỰ ÁN: ỨNG DỤNG QUÉT TÀI LIỆU TỰ ĐỘNG (DOCSCAN XLA)

> **Trường:** Trường Đại học Sư phạm Hà Nội — Khoa Công nghệ Thông tin (FIT.HNUE)  
> **Học phần:** Xử lý ảnh số  
> **Đề tài:** Đề 4 — Tự động quét tài liệu  
> **Nhóm thực hiện:** Nhóm 10  
> **Giảng viên hướng dẫn:** Nguyễn Tiến Đạt  
> **Thành viên nhóm:**
> - **Phạm Hoài Nam** — MSSV: `745102068` — Thiết kế kiến trúc, Backend Flask, lõi xử lý ảnh số (`detector`/`enhancer`/`quality`), kiểm thử tự động & đánh giá ảnh thật (50%)
> - **Phạm Anh Quân** — MSSV: `745102085` — Giao diện người dùng (`HTML`/`CSS`/`JS`, Canvas editor, Camera), tích hợp OCR đa engine, xuất PDF, lưu trữ, đóng gói & tài liệu (50%)
>
> **Ngày hoàn thiện:** 26/12/2026

---

## MỤC LỤC

1. [Tổng quan đề tài](#1-tổng-quan-đề-tài)
2. [Cơ sở lý thuyết & Ánh xạ thuật toán Xử lý ảnh số (Chương 1–7)](#2-cơ-sở-lý-thuyết--ánh-xạ-thuật-toán-xử-lý-ảnh-số)
3. [Kiến trúc hệ thống & Thiết kế chi tiết](#3-kiến-trúc-hệ-thống--thiết-kế-chi-tiết)
4. [Triển khai & Hướng dẫn cài đặt / sử dụng](#4-triển-khai--hướng-dẫn-cài-đặt--sử-dụng)
5. [Kiểm thử & Đánh giá kết quả](#5-kiểm-thử--đánh-giá-kết-quả)
6. [Kết luận & Hướng phát triển](#6-kết-luận--hướng-phát-triển)
7. [Phụ lục](#7-phụ-lục)

---

## 1. Tổng quan đề tài

### 1.1. Đặt vấn đề
Trong học tập và công việc, việc số hóa tài liệu giấy (giáo trình, phiếu bài tập, biên lai, ghi chép tay) bằng ảnh chụp điện thoại thường gặp nhiều hạn chế: ảnh bị chụp nghiêng gây méo phối cảnh, ánh sáng không đều hoặc có bóng đổ che mờ chữ, độ tương phản thấp, nền bàn/phông phía sau gây rối và khó in ấn hoặc trích xuất văn bản.

### 1.2. Mục tiêu đề tài
Xây dựng ứng dụng web chạy cục bộ **DocScan XLA** đáp ứng đầy đủ các yêu cầu của **Đề 4: Tự động quét tài liệu**:
- Tự động phát hiện biên, xác định 4 góc trang tài liệu và biến đổi phối cảnh làm phẳng tài liệu.
- Cho phép người dùng chỉnh sửa linh hoạt: kéo thả 4 góc thủ công trên `<canvas>`, xoay ảnh (`-90°/+90°`), chỉnh độ sáng/tương phản, chọn 5 chế độ lọc (`Gốc`, `Tăng nét màu`, `Ảnh xám`, `Scan Đen-Trắng`, `Scan Otsu`) và bật/tắt làm sắc nét.
- Hỗ trợ đa nguồn ảnh: chọn/kéo thả nhiều file ảnh (`.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.tif`, `.tiff`, giới hạn 20 MB/ảnh, tự xoay theo EXIF) và chụp trực tiếp từ Camera/Webcam.
- Chuyển đổi 1 hoặc nhiều trang đã quét sang tệp **PDF chuẩn A4** (mặc định xuất **PDF văn bản OCR** nhúng font Unicode tiếng Việt bôi đen/sao chép được; tùy chọn **PDF hình ảnh tài liệu quét**).
- Nhận diện văn bản (**OCR**) **đa engine** Tiếng Việt + Tiếng Anh: **Tự động (`EasyOCR` + `VietOCR`)**, **`VietOCR`** (`vgg_transformer` chuyên chữ viết tay tiếng Việt) và **`Tesseract OCR`** (`vie+eng`), sao chép nhanh và xuất kèm tệp `.txt`.
- Lưu trữ trọn bộ kết quả vào thư mục cố định có thể cấu hình trên máy tính.
- Cung cấp hệ thống cảnh báo chất lượng ảnh, mã lỗi rõ ràng và hướng dẫn khắc phục cho người dùng.

### 1.3. Công nghệ sử dụng

| Thành phần | Công nghệ / Thư viện | Mục đích |
|---|---|---|
| Backend | Python 3.11, Flask `>=3.0` | Xây dựng web server và REST API cục bộ |
| Xử lý ảnh số | OpenCV (`opencv-python>=4.9`), NumPy `>=1.26`, Pillow `>=10.0` | Tiền xử lý, phát hiện biên, biến đổi phối cảnh, lọc ảnh, đọc EXIF |
| Nhận diện văn bản | EasyOCR, VietOCR (`vgg_transformer`), Tesseract OCR 5.4.0 (`pytesseract>=0.3.10`, dữ liệu `vie` + `eng`) | Trích xuất văn bản Tiếng Việt & Tiếng Anh (chữ in, chữ màu, chữ viết tay) |
| Xuất PDF | ReportLab `>=4.1`, `pypdf>=4.0` | Đóng gói văn bản OCR Unicode hoặc ảnh thành PDF chuẩn A4, kiểm thử số trang |
| Frontend | HTML5, CSS3, Vanilla JavaScript, Canvas API | Giao diện kéo thả, chỉnh 4 góc trực quan, camera |
| Kiểm thử & đánh giá | `pytest>=8.0`, `scripts/evaluate_real_images.py` | 25 kiểm thử tự động & đánh giá trên 11 ảnh thật có đáp án (`eval/`) |
| Triển khai 1-click | Batch (`start.bat`), PowerShell (`scripts/launch.ps1`), PyInstaller (`DocScan_XLA.spec`) | Tự động tạo `.venv`, cài thư viện, cài Tesseract, đóng gói `DocScan_XLA.exe` |

---

## 2. Cơ sở lý thuyết & Ánh xạ thuật toán Xử lý ảnh số

Ứng dụng vận dụng trực tiếp kiến thức từ **Chương 1 đến Chương 7** của giáo trình Xử lý ảnh số:

| Chương | Kỹ thuật áp dụng | Tham số / Cách cài đặt trong dự án | Tệp mã nguồn |
|---|---|---|---|
| **Chương 1** | Ma trận ảnh số `uint8`, chuyển đổi không gian màu RGB/BGR/Gray, chuẩn hóa hướng EXIF | Đọc ảnh qua `PIL.ImageOps.exif_transpose()`, ghép nền trắng cho ảnh có kênh alpha (`RGBA`, `LA`, `P`), kiểm tra kích thước tối thiểu `10×10 px`, giới hạn `20 MB`. | `app/core/io_utils.py` |
| **Chương 2** | Histogram, biến đổi tuyến tính sáng/tương phản, CLAHE, phân ngưỡng Otsu | Công thức $g(x,y) = \text{clip}(\alpha \cdot f(x,y) + \beta, 0, 255)$ với $\alpha \in [0.5, 2.0]$, $\beta \in [-100, 100]$. CLAHE với `tileGridSize=(8, 8)`. Phân ngưỡng Otsu (`THRESH_OTSU`). | `app/core/quality.py`, `app/core/enhancer.py` |
| **Chương 3** | Lọc không gian: Gaussian, Bilateral giữ cạnh, Unsharp Masking | `bilateralFilter(d=9, sigmaColor=75, sigmaSpace=75)` khử nhiễu nhưng giữ sắc cạnh trang giấy; `GaussianBlur(5×5)`; làm sắc nét bằng `addWeighted(img, 1.5, blur, -0.5, 0)` với $\sigma=2.0$. | `app/core/detector.py`, `app/core/enhancer.py` |
| **Chương 4** | Xử lý miền tần số: đo độ nét / phát hiện ảnh mờ bằng phổ biên độ FFT 2D kết hợp phương sai Laplacian | Thu ảnh về cạnh dài tối đa `512 px`, tính `fft2` + `fftshift`, đo tỷ lệ năng lượng tần số cao ngoài bán kính `r = 10%` cạnh ngắn. Cảnh báo mờ khi `(laplacian_var < 35 và fft_hf_ratio < 0.08)` hoặc `laplacian_var < 20`. | `app/core/quality.py` |
| **Chương 5** | Không gian màu CIE Lab & Cân bằng trắng Gray World | Chuyển ảnh sang `LAB`, chỉ áp dụng CLAHE lên kênh độ sáng `L` (`clipLimit=2.2` hoặc `2.5`) để không làm lệch màu. Gray World chuẩn hóa trung bình 3 kênh B, G, R về cùng giá trị xám trung bình. | `app/core/detector.py`, `app/core/enhancer.py` |
| **Chương 6** | Xử lý hình thái học (Opening/Closing), khử bóng đổ nền, phân ngưỡng thích nghi & Contours | Đóng hình thái học elip `15×15` (2 lần lặp) để xóa nét chữ bên trong trang khi dò biên. Khử bóng đổ bằng `bg = MORPH_CLOSE(gray, ellipse 25×25)` rồi `divide(gray, bg, scale=255)` kết hợp `ADAPTIVE_THRESH_GAUSSIAN_C` (`blockSize=21, C=10`). | `app/core/detector.py`, `app/core/enhancer.py` |
| **Chương 7** | Phát hiện biên Canny tự động theo trung vị & Biến đổi Hough (`HoughLinesP`) dự phòng | Ngưỡng Canny tự động: $T_{low} = \max(10, 0.66 \cdot \text{median})$, $T_{high} = \min(255, 1.33 \cdot \text{median})$. Nếu dò contours thất bại trên Canny/Otsu, chuyển sang tìm giao điểm 2 đường ngang & 2 đường dọc từ `HoughLinesP`. | `app/core/detector.py` |

### 2.1. Pipeline tự động phát hiện biên và làm phẳng phối cảnh (`app/core/detector.py`)

1. **Thu nhỏ ảnh xử lý (tăng tốc):** Resize sao cho cạnh dài nhất không vượt quá `900 px` (tọa độ 4 góc tìm được sẽ nhân ngược hệ số `scale_x, scale_y` về ảnh gốc).
2. **Tăng tương phản nền giấy:** Chuyển `BGR → Lab`, áp dụng CLAHE (`clipLimit=2.5`, lưới `8×8`) trên kênh `L`.
3. **Loại bỏ nét chữ & làm mượt giữ biên:** `MORPH_CLOSE` elip `15×15` (2 lượt) → `bilateralFilter` → `GaussianBlur(5×5)`.
4. **Phát hiện biên đa chiến lược (fallback theo thứ tự ưu tiên):**
   - **Chiến lược A (`contour_canny`):** Canny tự động theo trung vị + giãn nở (`dilate` `3×3`) → tìm contours ngoài lớn nhất, xấp xỉ đa giác `approxPolyDP` với `ε ∈ {0.02, 0.03, 0.04, 0.05}`.
   - **Chiến lược B (`contour_otsu`, `contour_otsu_inv`, `contour_canny_closed`):** Áp dụng khi ảnh thiếu sáng, bóng đổ mạnh hoặc tài liệu tối màu trên nền sáng.
   - **Chiến lược C (`hough_lines`):** Dùng `cv2.HoughLinesP` lọc nhóm đoạn thẳng ngang (`angle ≤ 35°`) và dọc (`angle ≥ 55°`), tính giao điểm 4 góc.
5. **Kiểm tra tính hợp lệ tứ giác (`validate_quad`):** Tứ giác phải lồi, diện tích nằm trong khoảng `[10%, 98.5%]` diện tích ảnh, và cả 4 góc trong nằm trong `[35°, 145°]`.
6. **Sắp xếp 4 góc & Biến đổi phối cảnh (`order_points`, `warp_perspective`):** Sắp thứ tự `[TL, TR, BR, BL]` theo tổng và hiệu tọa độ, tính `getPerspectiveTransform` và `warpPerspective` với nội suy `INTER_CUBIC`.

Nếu cả 3 chiến lược đều không tìm được tứ giác hợp lệ, hệ thống **không bị sập** mà trả mã lỗi `DOCUMENT_NOT_FOUND` (HTTP 422) kèm 4 góc dự phòng (cách biên 5%) để người dùng kéo chỉnh thủ công ngay trên giao diện.

### 2.2. Đánh giá chất lượng ảnh đầu vào (`app/core/quality.py`)
Các chỉ số được tính ngay khi tải ảnh lên:
- `mean_brightness` (độ sáng trung bình, cảnh báo thiếu sáng nếu `< 55.0`; cảnh báo quá sáng/tương phản thấp nếu `> 225.0` và `contrast_std < 30.0`)
- `contrast_std` (độ lệch chuẩn tương phản)
- `dark_ratio` (tỷ lệ điểm ảnh `< 30`) và `bright_ratio` (tỷ lệ điểm ảnh `> 235`)
- `laplacian_var` (phương sai toán tử Laplacian)
- `fft_hf_ratio` (tỷ lệ năng lượng tần số cao trong phổ FFT 2D)

### 2.3. 5 chế độ bộ lọc làm đẹp tài liệu (`app/core/enhancer.py`)
- **`original` (Gốc):** Giữ nguyên màu sắc sau khi làm phẳng phối cảnh.
- **`color_enhance` (Tăng nét màu):** Cân bằng trắng Gray World + CLAHE trên kênh `L` (`clipLimit=2.2`).
- **`grayscale` (Ảnh xám):** Chuyển ảnh xám + CLAHE (`clipLimit=2.0`).
- **`bw_adaptive` (Scan Đen-Trắng):** Khử bóng đổ bằng phép chia ảnh gốc cho nền `MORPH_CLOSE` elip `25×25`, sau đó phân ngưỡng thích nghi Gaussian (`blockSize=21, C=10`). Phù hợp nhất cho tài liệu chụp bị bóng râm.
- **`bw_otsu` (Scan Otsu):** Lọc Gaussian `5×5` + phân ngưỡng tự động Otsu. Phù hợp với tài liệu ánh sáng đều.

### 2.4. Tiền xử lý và nhận diện OCR đa engine (`app/core/ocr_engine.py`)
- **Chế độ `auto` (mặc định):** Ưu tiên chạy `EasyOCR`; nếu văn bản rỗng hoặc độ tin cậy `< 55%` và có sẵn `VietOCR` thì tự động chạy `VietOCR` (`vgg_transformer`) và chọn kết quả có độ tin cậy cao hơn. Nếu không có EasyOCR thì tự rơi về `Tesseract`.
- **Chế độ `vietocr`:** Dùng bộ dò vùng dòng của EasyOCR kết hợp mô hình `vgg_transformer` của VietOCR (tối ưu cho chữ viết tay và chữ nghệ thuật tiếng Việt).
- **Chế độ `tesseract`:** Tự động tìm `tesseract.exe` theo thứ tự: `config.json` → biến môi trường `TESSERACT_CMD` → `PATH` → các đường dẫn cài đặt phổ biến trên Windows. Ưu tiên thư mục `tessdata` cạnh file thực thi Tesseract hoặc dùng `tessdata/` đi kèm dự án (`eng.traineddata`, `vie.traineddata`). Ảnh cạnh ngắn `< 600 px` được phóng to (`INTER_CUBIC`, tối đa `2.5×`) kèm CLAHE nhẹ (`clipLimit=1.8`), thử các biến thể và chế độ bố cục (`--oem 3 --psm {3,6,11}`).

---

## 3. Kiến trúc hệ thống & Thiết kế chi tiết

### 3.1. Sơ đồ luồng xử lý tổng thể

```text
[Người dùng: Tải file / Kéo thả / Camera]
                 │
                 ▼
       POST /api/scan (Flask)
                 │
    ┌────────────┼────────────┐
    ▼            ▼            ▼
io_utils.py  quality.py   detector.py
(EXIF, kiểm  (Laplacian,  (Lab+CLAHE ->
 tra định    FFT, độ sáng  Morph -> Canny/
 dạng/size)  -> cảnh báo)  Otsu/Hough -> 4 góc)
                 │
                 ▼
       warp_perspective() + enhance_document()
                 │
                 ▼
[Giao diện Canvas: kéo 4 góc / xoay / lọc / làm nét]
      │                           │
      ▼                           ▼
POST /api/pages/<id>/transform   POST /api/pages/<id>/ocr
                                  (Tesseract vie+eng)
      │
      ▼
POST /api/export
(images_to_pdf_bytes -> ReportLab A4)
      │
      ▼
save_document_bundle() -> scanned_documents/<ten>_<timestamp>/
  ├── <ten>.pdf
  ├── page_01.png, page_02.png, ...
  ├── <ten>_ocr.txt  (nếu có OCR)
  └── metadata.json
```

### 3.2. Cấu trúc thư mục dự án

```text
DocScan_XLA/
├── app/
│   ├── __init__.py            # Factory create_app()
│   ├── config.py              # Đọc/ghi config.json, tìm đường dẫn Tesseract
│   ├── errors.py              # Định nghĩa ErrorCode & ngoại lệ chuẩn AppError
│   ├── routes.py              # REST API Flask & quản lý phiên trang tài liệu
│   └── core/
│       ├── io_utils.py        # Đọc/ghi ảnh Unicode, EXIF, mã hóa Base64
│       ├── quality.py         # Phân tích độ sáng, tương phản, mờ (FFT/Laplacian)
│       ├── detector.py        # Phát hiện 4 góc & làm phẳng phối cảnh
│       ├── enhancer.py        # Xoay, sáng/tương phản, 5 bộ lọc, Unsharp Masking
│       ├── ocr_engine.py      # Tích hợp Tesseract OCR (vie+eng)
│       ├── pdf_exporter.py    # Chuyển đổi danh sách ảnh thành PDF A4
│       └── storage.py         # Lưu trữ thư mục cố định & liệt kê lịch sử
├── static/
│   ├── css/                   # style.css, guide.css
│   └── js/                    # api.js, camera.js, canvas_editor.js, guide.js, main.js
├── templates/
│   ├── index.html             # Giao diện ứng dụng chính
│   └── guide.html             # Trang giải thích cơ chế & hướng dẫn XLA
├── docs/                      # Tài nguyên trang minh họa cơ chế XLA
├── tessdata/                  # Dữ liệu OCR offline (eng.traineddata, vie.traineddata)
├── scripts/
│   ├── launch.ps1             # Script PowerShell tự động thiết lập & khởi chạy
│   ├── build_report.py        # Tạo báo cáo BAO_CAO_XLA_NHOM.docx & .pdf
│   └── evaluate_real_images.py # Đánh giá phát hiện 4 góc & OCR trên ảnh thật có đáp án
├── eval/
│   ├── images/                # 4 ảnh chụp tài liệu thật công khai
│   ├── ground_truth.json      # Tập đáp án chuẩn cho 11 ảnh thật (4 góc + văn bản gốc)
│   ├── eval_results.json      # Kết quả đo chi tiết (IoU, sai số góc, CER, WER)
│   └── EVAL_REPORT.md         # Báo cáo đánh giá chi tiết trên tập ảnh thật
├── tests/                     # Bộ kiểm thử pytest (25 test cases)
├── config.json                # Cấu hình output_dir, tesseract_cmd, default_ocr_lang
├── requirements.txt           # Danh sách thư viện Python
├── run.py                     # Điểm khởi chạy server Flask
├── start.bat                  # Khởi chạy 1-click trên Windows
├── giai_thich_co_che_xla.html # Trang trình bày trực quan thuật toán XLA
├── README.md                  # Hướng dẫn nhanh
└── BAO_CAO_DU_AN.md / .docx   # Báo cáo dự án
```

### 3.3. Danh sách REST API

| Phương thức | Đường dẫn | Chức năng |
|---|---|---|
| `GET` | `/` | Trang giao diện quét tài liệu chính |
| `GET` | `/guide` | Trang hướng dẫn & giải thích trực quan cơ chế XLA |
| `POST` | `/api/scan` | Tải ảnh (`multipart/form-data` hoặc `image_b64` từ camera), phân tích chất lượng, phát hiện biên & trả ảnh xem trước các bước |
| `POST` | `/api/pages/<page_id>/transform` | Cập nhật 4 góc, xoay, độ sáng, tương phản, chế độ lọc và làm sắc nét |
| `DELETE` | `/api/pages/<page_id>` | Xóa trang khỏi phiên làm việc hiện tại |
| `POST` | `/api/pages/<page_id>/ocr` | Chạy Tesseract OCR trích xuất văn bản trên ảnh đã xử lý |
| `POST` | `/api/export` | Xuất 1 hoặc nhiều trang sang PDF A4 và lưu trọn bộ vào thư mục cố định |
| `GET` / `PUT` | `/api/settings` | Đọc / cập nhật thư mục lưu cố định, ngôn ngữ OCR mặc định và trạng thái Tesseract |
| `GET` | `/api/history` | Lấy danh sách các bộ tài liệu đã lưu |
| `GET` | `/api/download/<bundle_id>/<filename>` | Tải tệp `.pdf` hoặc `_ocr.txt` (có kiểm tra chống path traversal) |

---

## 4. Triển khai & Hướng dẫn cài đặt / sử dụng

### 4.1. Yêu cầu hệ thống
- Hệ điều hành: **Windows 10/11**
- **Python 3.11** (tải từ `python.org`, nhớ tick chọn *Add Python to PATH* khi cài)
- Kết nối Internet ở lần chạy đầu để tự động cài thư viện Python và bộ cài Tesseract OCR (gói ngôn ngữ `eng.traineddata` và `vie.traineddata` đã được đính kèm sẵn trong thư mục `tessdata/` để hoạt động ổn định).

### 4.2. Khởi chạy 1-click (Khuyên dùng)
1. Giải nén file `DocScan_XLA_Package.zip` ra một thư mục (ví dụ `D:\DocScan_XLA`).
2. Nhấp đúp chuột vào tệp **`start.bat`**.
3. Script `scripts/launch.ps1` sẽ tự động:
   - Tạo môi trường ảo Python `.venv`.
   - Cài đặt các thư viện còn thiếu trong `requirements.txt`.
   - Kiểm tra / cài đặt Tesseract OCR (chế độ `/CURRENTUSER`, **không cần quyền Admin**) và chép `eng.traineddata`, `vie.traineddata` từ thư mục `tessdata/`.
   - Chạy server Flask và tự động mở trình duyệt tại `http://127.0.0.1:5000`.
4. Những lần sau chỉ mất 1–2 giây để mở lại ứng dụng. Đóng cửa sổ dòng lệnh hoặc nhấn `Ctrl+C` để tắt.

### 4.3. Cài đặt thủ công (tùy chọn)
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

### 4.4. Quy trình sử dụng nhanh
1. **Thêm tài liệu:** Kéo thả/chọn nhiều ảnh từ máy tính hoặc bấm **Camera** để chụp trực tiếp.
2. **Kiểm tra biên & các bước XLA:** Quan sát khung tứ giác tự động và 4 ảnh trung gian (CLAHE, Hình thái học, Canny, Phát hiện 4 góc). Nếu chưa chuẩn, kéo 4 điểm đỏ trực tiếp trên ảnh gốc.
3. **Chỉnh sửa:** Chọn bộ lọc (`Gốc`, `Tăng nét màu`, `Ảnh xám`, `Scan Đen-Trắng`, `Scan Otsu`), xoay `-90°/+90°`, chỉnh sáng/tương phản và bật **Làm sắc nét**.
4. **Nhận diện văn bản (OCR):** Bấm nút OCR để trích xuất văn bản Tiếng Việt + Tiếng Anh và sao chép nếu cần.
5. **Xuất PDF & Lưu trữ:** Đặt tên tài liệu, bấm **Xuất PDF** — tệp sẽ tự lưu vào thư mục cố định (`scanned_documents/` hoặc đường dẫn tùy chỉnh trong nút **Thư mục lưu**) kèm ảnh từng trang, file `.txt` OCR và `metadata.json`.

---

## 5. Kiểm thử & Đánh giá kết quả

### 5.1. Kết quả kiểm thử tự động (`pytest`)
Toàn bộ bộ kiểm thử tự động trong thư mục `tests/` đã được thực thi và đạt **25/25 test cases PASSED (100%)** trong `80.66 giây` (đã bao gồm thời gian nạp mô hình `EasyOCR` ở lượt chạy đầu):

| Tệp kiểm thử | Số test | Kịch bản kiểm tra chính | Kết quả |
|---|---:|---|---|
| `tests/test_api.py` | 1 | Kiểm thử luồng end-to-end REST API: quét ảnh, chỉnh tham số, chạy OCR, xuất PDF, đọc cài đặt và lịch sử. | PASSED |
| `tests/test_detector.py` | 8 | Dò 4 góc trên 5 điều kiện ảnh (sáng đều, nghiêng phối cảnh mạnh, bóng đổ, thiếu sáng, nền nhiễu); bỏ qua mảng tối bám viền; trả mã `DOCUMENT_NOT_FOUND` khi không có giấy; cảnh báo mờ và thiếu sáng. | PASSED |
| `tests/test_enhancer.py` | 7 | Đúng kích thước khi xoay ảnh; chỉnh độ sáng và tương phản không tràn số `uint8`; chạy đúng 5 bộ lọc (`original`, `color_enhance`, `grayscale`, `bw_adaptive`, `bw_otsu`) kèm làm sắc nét. | PASSED |
| `tests/test_ocr.py` | 3 | Nhận diện văn bản tiếng Việt và tiếng Anh; đọc chữ màu trên nền thưa kèm metadata độ tin cậy; báo lỗi `OCR_ENGINE_UNAVAILABLE` khi thiếu engine. | PASSED |
| `tests/test_pdf_and_storage.py` | 6 | Xuất PDF ảnh 1 trang và nhiều trang; xuất PDF văn bản OCR tiếng Việt bôi đen/sao chép được; báo lỗi khi danh sách trang hoặc văn bản rỗng; lưu trữ thư mục cố định và chặn đường dẫn ghi không hợp lệ. | PASSED |

### 5.2. Đánh giá trên tập ảnh thật có đáp án (`eval/`)
Nhóm đã xây dựng bộ dữ liệu kiểm thử gồm **11 ảnh thật** tại `eval/ground_truth.json` (gồm **4 ảnh chụp tài liệu trên mặt bàn** từ nguồn công khai không chứa thông tin cá nhân + **7 ảnh thật** trong `Mẫu ảnh thử/`). Chạy tái lập bằng lệnh:

```powershell
.\.venv\Scripts\python.exe scripts/evaluate_real_images.py
```

#### a) Đánh giá phát hiện 4 góc tài liệu (4 ảnh chụp thực tế)
- **Tỷ lệ phát hiện thành công:** **4/4 (100.00%)**
- **IoU trung bình:** **0.9151**
- **Sai số góc trung bình:** **45.66 px (2.29% đường chéo ảnh)**

| Ảnh | Kích thước | Phương pháp | IoU | Sai số góc TB (px) | % đường chéo | Thời gian (s) |
|---|---|---|---:|---:|---:|---:|
| `real_doc_01_muo` | 1200×1600 | `contour_otsu` | 0.8814 | 53.53 | 2.68% | 0.094 |
| `real_doc_02_opencv_page` | 1200×1600 | `contour_otsu` | 0.9964 | 2.41 | 0.12% | 0.059 |
| `real_doc_03_hello_card` | 500×561 | `contour_canny` | 1.0000 | 0.00 | 0.00% | 0.050 |
| `real_doc_04_speech_ballot` | 1200×1600 | `contour_canny_closed` | 0.7826 | 126.70 | 6.34% | 0.074 |

#### b) Đánh giá OCR theo engine trên toàn bộ 11 ảnh thật

| Engine | Số ảnh | Độ chính xác ký tự TB (%) | CER TB | Độ chính xác từ TB (%) | WER TB | Thời gian TB (s) |
|---|---:|---:|---:|---:|---:|---:|
| `auto` (`EasyOCR` + fallback `VietOCR`) | 11 | **75.96%** | **0.2404** | 40.86% | 0.5914 | 6.43 |
| `vietocr` (`vgg_transformer`) | 11 | 69.60% | 0.3040 | 37.61% | 0.6239 | 16.56 |
| `tesseract` (`vie+eng`) | 11 | 56.72% | 0.4397 | **45.82%** | **0.5691** | **2.56** |

#### c) Nhận xét & phân tích lỗi sai thực tế
- **Văn bản in rõ nét** (`sample_printed_vi`, `real_doc_02_opencv_page`): `tesseract` đạt độ chính xác ký tự rất cao (**97.33%** và **95.47%**), thời gian nhanh nhất (~2.5–4.6 giây/ảnh).
- **Chữ viết tay tiếng Việt** (`sample_handwritten_vi_01`, `sample_handwritten_vi_02`): chế độ `auto` tự động chuyển sang `vietocr`, đạt **70.18%** ký tự trung bình — vượt trội so với `tesseract` (**13.01%**).
- **Chữ nghệ thuật tiếng Anh** (`sample_stylized_en_01`, `sample_stylized_en_02`): `vietocr` đạt **74.16%** ký tự và `auto` đạt **60.41%**, trong khi `tesseract` chỉ đạt **19.59%**.
- **Ảnh chụp nền nhiễu / cắt lề** (`real_doc_01_muo`, `real_doc_04_speech_ballot`): vết sáng trên mặt gỗ và đồ vật quanh laptop làm góc trên-trái trượt nhẹ (IoU giảm xuống `0.8814` và `0.7826`), kéo theo độ chính xác OCR giảm (`58.71%` trên `real_doc_01_muo` với `auto`). Người dùng có thể kéo tay lại 4 điểm đỏ trên giao diện `<canvas>` trước khi chạy OCR để khắc phục.
- Chi tiết từng ảnh xem thêm tại `eval/EVAL_REPORT.md` và `eval/eval_results.json`.

### 5.3. Đánh giá ưu điểm và hạn chế
- **Ưu điểm:**
  - Chạy hoàn toàn cục bộ, bảo mật dữ liệu tài liệu cá nhân.
  - Tự động hóa cao từ phát hiện biên, làm phẳng, khử bóng đổ đến xuất PDF văn bản OCR Unicode hoặc PDF hình ảnh.
  - Kết hợp 3 engine OCR (`EasyOCR`, `VietOCR`, `Tesseract`) giúp xử lý tốt cả chữ in chuẩn lẫn chữ viết tay/chữ nghệ thuật.
  - Có giao diện trực quan hiển thị từng bước tiền xử lý XLA, hỗ trợ tốt cho việc học và bảo vệ đề tài.
  - Hỗ trợ khởi chạy `start.bat` 1-click và bản đóng gói độc lập `DocScan_XLA.exe` (~77 MB).
- **Hạn chế:**
  - Phiên làm việc (`PAGES`) hiện lưu trong RAM nên khi tắt server các trang chưa xuất PDF sẽ không giữ lại (các trang đã xuất PDF vẫn còn nguyên trong `scanned_documents/`).
  - Độ chính xác dò biên vẫn có thể bị lệch khi nền quanh giấy chứa nhiều vật sáng/nhiễu (`IoU = 0.7826` ở `real_doc_04_speech_ballot`).
  - Bản đóng gói `.exe` chỉ tích hợp `Tesseract OCR` để giữ dung lượng gọn nhẹ; `EasyOCR` và `VietOCR` cần chạy từ môi trường Python.

---

## 6. Kết luận & Hướng phát triển

### 6.1. Kết luận
Dự án **DocScan XLA** đã hoàn thành đầy đủ các yêu cầu của **Đề 4 — Tự động quét tài liệu**, kết hợp nhuần nhuyễn lý thuyết Xử lý ảnh số (Chương 1–7) vào một ứng dụng thực tiễn có giao diện đơn giản, trực quan, dễ cài đặt, vượt qua **25/25 test cases tự động (100% pass)** và được kiểm chứng thực nghiệm trên **11 ảnh thật có đáp án chuẩn** (phát hiện 4 góc đạt **4/4**, IoU trung bình **0.9151**; OCR `auto` đạt độ chính xác ký tự TB **75.96%**).

### 6.2. Hướng phát triển
- Tạo **PDF có lớp văn bản tìm kiếm được** (*searchable PDF*) nhúng trực tiếp kết quả OCR.
- Bổ sung phát hiện biên bằng mô hình học sâu nhẹ (segmentation/corner detection) cho trường hợp tài liệu cong hoặc nền trùng màu giấy.
- Hỗ trợ **kéo thả sắp xếp lại thứ tự trang** trước khi xuất PDF nhiều trang.
- Lưu trữ phiên làm việc tạm xuống ổ đĩa để không mất dữ liệu khi tải lại trang hoặc khởi động lại server.
- Nâng cấp đóng gói thành bộ cài độc lập (`.exe` / installer kèm sẵn Tesseract) cho máy người dùng cuối không có Python.

---

## 7. Phụ lục

### 7.1. Bảng mã lỗi chuẩn hóa trong hệ thống (`app/errors.py`)

| Mã lỗi | Ý nghĩa | Hướng xử lý |
|---|---|---|
| `INVALID_FILE_FORMAT` | Tệp rỗng, sai đuôi hoặc dữ liệu ảnh hỏng | Dùng ảnh `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.tif`, `.tiff`. |
| `FILE_TOO_LARGE` | Dung lượng ảnh `> 20 MB` | Nén hoặc giảm độ phân giải ảnh trước khi tải lên. |
| `IMAGE_QUALITY_WARNING` | Ảnh mờ, thiếu sáng hoặc quá sáng/lóa | Chụp lại đủ sáng, giữ chắc tay hoặc chỉnh sáng/tương phản & Làm sắc nét. |
| `DOCUMENT_NOT_FOUND` | Không tìm thấy tứ giác hợp lệ (`>= 10%` diện tích) | Kéo chỉnh 4 điểm đỏ thủ công hoặc chụp trên nền tương phản rõ hơn. |
| `INVALID_CORNERS` | Tọa độ 4 góc không hợp lệ | Chọn đúng 4 góc tài liệu trên ảnh gốc. |
| `OCR_ENGINE_UNAVAILABLE` | Thiếu Tesseract OCR hoặc tệp `.traineddata` | Chạy `start.bat` để tự cài hoặc cấu hình `tesseract_cmd` trong `config.json`. |
| `OCR_FAILED` | Tesseract lỗi trong quá trình nhận diện | Chuyển sang bộ lọc **Scan Đen-Trắng** / bật Làm sắc nét rồi chạy lại. |
| `PDF_EXPORT_FAILED` | Danh sách trang trống hoặc lỗi tạo PDF | Đảm bảo có ít nhất 1 trang hợp lệ trước khi xuất. |
| `STORAGE_WRITE_FAILED` | Thư mục lưu không hợp lệ hoặc không có quyền ghi | Chọn thư mục hợp lệ có quyền ghi tại nút **Thư mục lưu**. |
| `PAGE_NOT_FOUND` | Không tìm thấy `page_id` trong phiên hiện tại | Tải lại ảnh tài liệu. |

### 7.2. Bảng phân công nhiệm vụ nhóm (Nhóm 10)

| Thành viên | MSSV | Công việc phụ trách | Tỷ lệ đóng góp |
|---|---|---|---:|
| Phạm Hoài Nam | `745102068` | Thiết kế kiến trúc backend Flask (`app/__init__.py`, `config.py`, `errors.py`, `routes.py`); xây dựng lõi xử lý ảnh số (`io_utils.py`, `quality.py`, `detector.py`, `enhancer.py`); thiết kế bộ kiểm thử tự động `pytest` (25 test cases) và đánh giá trên tập ảnh thật có đáp án (`eval/`, `scripts/evaluate_real_images.py`). | 50% (5/10) |
| Phạm Anh Quân | `745102085` | Xây dựng giao diện người dùng (`index.html`, `guide.html`, `style.css`, `guide.css`) và logic trình duyệt (`api.js`, `camera.js`, `canvas_editor.js`, `guide.js`, `main.js`); tích hợp OCR đa engine (`ocr_engine.py`), xuất PDF (`pdf_exporter.py`), lưu trữ (`storage.py`); hoàn thiện `start.bat`, đóng gói `DocScan_XLA.exe` và tài liệu báo cáo. | 50% (5/10) |
