# BÁO CÁO DỰ ÁN: ỨNG DỤNG QUÉT TÀI LIỆU TỰ ĐỘNG (DOCSCAN XLA)

> **Trường:** Trường Đại học Sư phạm Hà Nội — Khoa Công nghệ Thông tin (FIT.HNUE)  
> **Học phần:** Xử lý ảnh số  
> **Đề tài:** Đề 4 — Tự động quét tài liệu  
> **Nhóm thực hiện:** *(Điền số nhóm / tên nhóm)*  
> **Giảng viên hướng dẫn:** *(Điền tên giảng viên)*  
> **Thành viên nhóm:**
> - Phạm Hoài Nam — MSSV: *(điền MSSV)* — Trưởng nhóm / Backend & XLA *(chỉnh sửa theo thực tế)*
> - *(Thành viên 2)* — MSSV: *(điền MSSV)* — Vai trò: *(điền vai trò)*
> - *(Thành viên 3)* — MSSV: *(điền MSSV)* — Vai trò: *(điền vai trò)*
>
> **Ngày hoàn thiện:** 20/12/2026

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
- Chuyển đổi 1 hoặc nhiều trang đã quét sang tệp **PDF chuẩn A4** (tự động chọn khổ dọc/ngang).
- Nhận diện văn bản (**OCR**) **Tiếng Việt + Tiếng Anh** bằng Tesseract OCR (`vie+eng`), sao chép nhanh và xuất kèm tệp `.txt`.
- Lưu trữ trọn bộ kết quả vào thư mục cố định có thể cấu hình trên máy tính.
- Cung cấp hệ thống cảnh báo chất lượng ảnh, mã lỗi rõ ràng và hướng dẫn khắc phục cho người dùng.

### 1.3. Công nghệ sử dụng

| Thành phần | Công nghệ / Thư viện | Mục đích |
|---|---|---|
| Backend | Python 3.11, Flask `>=3.0` | Xây dựng web server và REST API cục bộ |
| Xử lý ảnh số | OpenCV (`opencv-python>=4.9`), NumPy `>=1.26`, Pillow `>=10.0` | Tiền xử lý, phát hiện biên, biến đổi phối cảnh, lọc ảnh, đọc EXIF |
| Nhận diện văn bản | Tesseract OCR 5.4.0 (`pytesseract>=0.3.10`), dữ liệu `vie` + `eng` | Trích xuất văn bản Tiếng Việt & Tiếng Anh |
| Xuất PDF | ReportLab `>=4.1`, `pypdf>=4.0` | Đóng gói ảnh thành PDF chuẩn A4, kiểm thử số trang |
| Frontend | HTML5, CSS3, Vanilla JavaScript, Canvas API | Giao diện kéo thả, chỉnh 4 góc trực quan, camera |
| Kiểm thử | `pytest>=8.0` | Kiểm thử đơn vị và kiểm thử tích hợp API end-to-end |
| Triển khai 1-click | Batch (`start.bat`) + PowerShell (`scripts/launch.ps1`) | Tự động tạo `.venv`, cài thư viện, cài Tesseract & mở trình duyệt |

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

### 2.4. Tiền xử lý và nhận diện OCR (`app/core/ocr_engine.py`)
- Tự động tìm `tesseract.exe` theo thứ tự: `config.json` → biến môi trường `TESSERACT_CMD` → `PATH` → các đường dẫn cài đặt phổ biến trên Windows.
- Ưu tiên thư mục `tessdata` cạnh file thực thi Tesseract; nếu không có thì tự động dùng `tessdata/` đi kèm trong dự án (`eng.traineddata`, `vie.traineddata`).
- Nếu ảnh có cạnh ngắn `< 600 px`, tự động phóng to (`INTER_CUBIC`, tối đa `2.5×`) để chữ rõ hơn, sau đó áp dụng CLAHE nhẹ (`clipLimit=1.8`).
- Gọi Tesseract với cấu hình `--oem 3 --psm 6` và ngôn ngữ mặc định `vie+eng`.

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
│   └── launch.ps1             # Script PowerShell tự động thiết lập & khởi chạy
├── tests/                     # Bộ kiểm thử pytest (21 test cases)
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
Toàn bộ bộ kiểm thử tự động đã được thực thi và đạt **21/21 test cases PASSED** trong `1.78 giây`:

```text
tests/test_api.py::test_api_end_to_end_flow                                 PASSED
tests/test_detector.py::test_detect_and_warp_various_conditions[uniform_doc_scene]      PASSED
tests/test_detector.py::test_detect_and_warp_various_conditions[perspective_doc_scene]  PASSED
tests/test_detector.py::test_detect_and_warp_various_conditions[shadow_doc_scene]       PASSED
tests/test_detector.py::test_detect_and_warp_various_conditions[low_light_doc_scene]    PASSED
tests/test_detector.py::test_detect_and_warp_various_conditions[noisy_bg_doc_scene]     PASSED
tests/test_detector.py::test_detect_no_document_raises_standard_error       PASSED
tests/test_detector.py::test_quality_warnings_blurry_and_low_light          PASSED
tests/test_enhancer.py::test_rotation_dimensions                            PASSED
tests/test_enhancer.py::test_brightness_contrast_no_overflow                PASSED
tests/test_enhancer.py::test_enhance_modes_and_sharpen[original]            PASSED
tests/test_enhancer.py::test_enhance_modes_and_sharpen[color_enhance]       PASSED
tests/test_enhancer.py::test_enhance_modes_and_sharpen[grayscale]           PASSED
tests/test_enhancer.py::test_enhance_modes_and_sharpen[bw_adaptive]         PASSED
tests/test_enhancer.py::test_enhance_modes_and_sharpen[bw_otsu]             PASSED
tests/test_ocr.py::test_ocr_vietnamese_and_english                          PASSED
tests/test_ocr.py::test_ocr_unavailable_raises_error                        PASSED
tests/test_pdf_and_storage.py::test_export_single_and_multipage_pdf         PASSED
tests/test_pdf_and_storage.py::test_export_empty_pdf_raises_error           PASSED
tests/test_pdf_and_storage.py::test_save_and_list_document_bundle           PASSED
tests/test_pdf_and_storage.py::test_verify_output_dir_invalid_path_is_file  PASSED

============================== 21 passed in 1.78s ==============================
```

### 5.2. Bao phủ các kịch bản kiểm thử
- **Phát hiện biên trong 5 điều kiện ánh sáng & nền:** Sáng đều (`uniform`), nghiêng phối cảnh mạnh (`perspective`), bóng đổ không đều (`shadow`), thiếu sáng (`low_light`), nền nhiễu phức tạp (`noisy_bg`).
- **Xử lý chất lượng & lỗi:** Phát hiện cảnh báo ảnh mờ (FFT + Laplacian) và ảnh thiếu sáng; trả mã lỗi chuẩn `DOCUMENT_NOT_FOUND` khi ảnh không có tài liệu; trả lỗi `OCR_ENGINE_UNAVAILABLE` khi thiếu Tesseract.
- **Chỉnh sửa ảnh:** Đúng kích thước khi xoay, không tràn số `uint8` khi tăng/giảm sáng & tương phản cực đại, hoạt động đúng cả 5 bộ lọc và chế độ làm sắc nét.
- **Xuất PDF & lưu trữ:** Kiểm tra header `%PDF-` và số trang thực tế cho cả PDF 1 trang & nhiều trang; chặn đường dẫn lưu không hợp lệ; kiểm tra chống path traversal khi tải file.

### 5.3. Đánh giá ưu điểm và hạn chế
- **Ưu điểm:**
  - Chạy hoàn toàn cục bộ, bảo mật dữ liệu tài liệu cá nhân.
  - Tự động hóa cao từ phát hiện biên, làm phẳng, khử bóng đổ đến xuất PDF và OCR tiếng Việt.
  - Có giao diện trực quan hiển thị từng bước tiền xử lý XLA, hỗ trợ tốt cho việc học và bảo vệ đề tài.
  - Gói triển khai nhẹ (~5 MB), tích hợp `start.bat` 1-click giúp thành viên nhóm chạy dễ dàng.
- **Hạn chế:**
  - Phiên làm việc (`PAGES`) hiện lưu trong RAM nên khi tắt server các trang chưa xuất PDF sẽ không giữ lại (các trang đã xuất PDF vẫn còn nguyên trong `scanned_documents/`).
  - Độ chính xác OCR phụ thuộc vào độ nét ảnh đầu vào và phông chữ (chữ viết tay chưa phải thế mạnh của Tesseract).
  - Cần Python 3.11 và lần chạy đầu cần mạng để cài đặt thư viện/Tesseract.

---

## 6. Kết luận & Hướng phát triển

### 6.1. Kết luận
Dự án **DocScan XLA** đã hoàn thành đầy đủ các yêu cầu của **Đề 4 — Tự động quét tài liệu**, kết hợp nhuần nhuyễn lý thuyết Xử lý ảnh số (Chương 1–7) vào một ứng dụng thực tiễn có giao diện đơn giản, trực quan, dễ cài đặt và được kiểm chứng bằng 21 test cases tự động (100% pass).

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

### 7.2. Bảng phân công nhiệm vụ nhóm (mẫu chỉnh sửa trước khi nộp)

| Thành viên | MSSV | Công việc phụ trách | Mức độ hoàn thành |
|---|---|---|---|
| Phạm Hoài Nam | *(điền MSSV)* | Thiết kế kiến trúc, xử lý ảnh (detector/enhancer/quality), kiểm thử | 100% |
| *(Thành viên 2)* | *(điền MSSV)* | Giao diện người dùng (HTML/CSS/JS, canvas editor, camera) | *(điền %)* |
| *(Thành viên 3)* | *(điền MSSV)* | Tích hợp OCR, xuất PDF, lưu trữ, viết báo cáo & slide thuyết trình | *(điền %)* |
