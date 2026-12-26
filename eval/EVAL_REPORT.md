# Báo cáo đánh giá DocScan XLA trên tập ảnh thật có đáp án

- **Thời gian chạy:** 2026-12-26 12:29:10
- **Số lượng ảnh đánh giá:** 11 ảnh thật (4 ảnh chụp tài liệu trên bàn từ nguồn công khai + 7 ảnh trong `Mẫu ảnh thử/`)
- **Tập đáp án chuẩn:** [eval/ground_truth.json](ground_truth.json)
- **Dữ liệu kết quả chi tiết:** [eval/eval_results.json](eval_results.json)
- **Script tái lập:** `python scripts/evaluate_real_images.py`

## 1. Đánh giá phát hiện 4 góc tài liệu (4 ảnh chụp thực tế)

- **Tỷ lệ phát hiện thành công:** 4/4 (100.00%)
- **IoU trung bình (trên các ảnh phát hiện được):** 0.9151
- **IoU trung bình (toàn bộ 4 ảnh):** 0.9151
- **Sai số góc trung bình (trên các ảnh phát hiện được):** 45.66 px (2.29% đường chéo ảnh)

| Ảnh | Kích thước | Trạng thái | Phương pháp | IoU | Sai số góc TB (px) | % đường chéo | Thời gian (s) |
|---|---|---|---|---:|---:|---:|---:|
| `real_doc_01_muo` | 1200x1600 | Thành công | `contour_otsu` | 0.8814 | 53.53 | 2.68% | 0.094 |
| `real_doc_02_opencv_page` | 1200x1600 | Thành công | `contour_otsu` | 0.9964 | 2.41 | 0.12% | 0.059 |
| `real_doc_03_hello_card` | 500x561 | Thành công | `contour_canny` | 1.0000 | 0.00 | 0.00% | 0.050 |
| `real_doc_04_speech_ballot` | 1200x1600 | Thành công | `contour_canny_closed` | 0.7826 | 126.70 | 6.34% | 0.074 |

> **Ghi chú:** Cả 4 ảnh chụp thực tế đều được tự động dò góc và làm phẳng trước khi chạy OCR. Hai ảnh có sai số góc lớn nhất (`real_doc_01_muo` với IoU 0.8814 và `real_doc_04_speech_ballot` với IoU 0.7826) ảnh hưởng trực tiếp tới kết quả OCR do cắt/nghiêng một phần lề văn bản.

## 2. Tổng hợp kết quả OCR theo engine (11 ảnh)

| Engine | Số ảnh | Độ chính xác ký tự TB (%) | CER TB | Độ chính xác từ TB (%) | WER TB | Thời gian TB (s) |
|---|---:|---:|---:|---:|---:|---:|
| `auto` | 11 | 75.96% | 0.2404 | 40.86% | 0.5914 | 6.43 |
| `vietocr` | 11 | 69.60% | 0.3040 | 37.61% | 0.6239 | 16.56 |
| `tesseract` | 11 | 56.72% | 0.4397 | 45.82% | 0.5691 | 2.56 |

## 3. Kết quả OCR theo nhóm ảnh

| Nhóm ảnh | Engine | Số ảnh | Char Acc TB (%) | Word Acc TB (%) | CER TB | WER TB |
|---|---|---:|---:|---:|---:|---:|
| `handwritten_en` | `auto` | 2 | 79.84% | 40.68% | 0.2015 | 0.5932 |
| `handwritten_en` | `vietocr` | 2 | 70.78% | 57.50% | 0.2922 | 0.4250 |
| `handwritten_en` | `tesseract` | 2 | 82.11% | 63.75% | 0.1789 | 0.3625 |
| `handwritten_vi` | `auto` | 2 | 70.18% | 34.45% | 0.2983 | 0.6555 |
| `handwritten_vi` | `vietocr` | 2 | 70.18% | 34.45% | 0.2983 | 0.6555 |
| `handwritten_vi` | `tesseract` | 2 | 13.01% | 0.00% | 0.9078 | 1.1500 |
| `printed_vi` | `auto` | 1 | 92.54% | 71.33% | 0.0746 | 0.2867 |
| `printed_vi` | `vietocr` | 1 | 84.60% | 70.25% | 0.1540 | 0.2975 |
| `printed_vi` | `tesseract` | 1 | 97.33% | 90.68% | 0.0267 | 0.0932 |
| `real_photo_doc` | `auto` | 4 | 80.54% | 44.47% | 0.1946 | 0.5553 |
| `real_photo_doc` | `vietocr` | 4 | 62.70% | 31.55% | 0.3730 | 0.6845 |
| `real_photo_doc` | `tesseract` | 4 | 74.30% | 63.12% | 0.2570 | 0.3688 |
| `stylized_en` | `auto` | 2 | 60.41% | 25.00% | 0.3958 | 0.7500 |
| `stylized_en` | `vietocr` | 2 | 74.16% | 16.66% | 0.2583 | 0.8334 |
| `stylized_en` | `tesseract` | 2 | 19.59% | 16.66% | 0.8041 | 0.8334 |

## 4. Chi tiết từng ảnh

| Ảnh | Nhóm | Ngôn ngữ | Engine `auto` Char Acc (%) | `auto` Word Acc (%) | `vietocr` Char Acc (%) | `tesseract` Char Acc (%) |
|---|---|---|---:|---:|---:|---:|
| `real_doc_01_muo` | `real_photo_doc` | `eng` | 58.71% | 41.21% | 38.92% | 51.72% |
| `real_doc_02_opencv_page` | `real_photo_doc` | `eng` | 89.75% | 77.86% | 87.2% | 95.47% |
| `real_doc_03_hello_card` | `real_photo_doc` | `eng` | 83.33% | 0.0% | 83.33% | 100.0% |
| `real_doc_04_speech_ballot` | `real_photo_doc` | `eng` | 90.38% | 58.82% | 41.35% | 50.0% |
| `sample_printed_vi` | `printed_vi` | `vie` | 92.54% | 71.33% | 84.6% | 97.33% |
| `sample_handwritten_vi_01` | `handwritten_vi` | `vie` | 70.45% | 26.67% | 70.45% | 0.0% |
| `sample_handwritten_vi_02` | `handwritten_vi` | `vie` | 69.9% | 42.22% | 69.9% | 26.02% |
| `sample_handwritten_en_01` | `handwritten_en` | `eng` | 91.62% | 57.24% | 95.3% | 84.05% |
| `sample_handwritten_en_02` | `handwritten_en` | `eng` | 68.07% | 24.12% | 46.27% | 80.17% |
| `sample_stylized_en_01` | `stylized_en` | `eng` | 87.5% | 50.0% | 75.0% | 12.5% |
| `sample_stylized_en_02` | `stylized_en` | `eng` | 33.33% | 0.0% | 73.33% | 26.67% |
