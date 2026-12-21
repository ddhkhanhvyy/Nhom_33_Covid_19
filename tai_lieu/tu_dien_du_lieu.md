# Từ điển dữ liệu (Data Dictionary)

- **Đề tài:** Phân tích mối tương quan giữa tỷ lệ bao phủ vắc xin COVID-19, tỷ lệ tử vong và thực trạng an ninh lương thực toàn cầu
- **Nhóm thực hiện:** Nhóm 33
  - Tôn Thất Thiện Minh: 25280027
  - Đặng Huỳnh Khánh Vy: 25280052
  - Trần Thị Thu Uyên: 25280078
- **Tệp cấu hình tham chiếu:** `cau_hinh.yaml` (đặt tại thư mục gốc kho mã).
- **Quy ước kiểu dữ liệu:** Cột *Kiểu dữ liệu* ghi kiểu khi đọc thô (`str` / `object` tùy phiên bản pandas) và kiểu mục tiêu sau làm sạch trong Python/pandas (`datetime64[ns]`, `float64`, `int64`, `str`). Lưu ý: khi nạp lại `data/processed/du_lieu_sach.csv` bằng `pd.read_csv()`, cần truyền `parse_dates=['date']` để khôi phục kiểu `datetime64[ns]`.
- **Quy ước đặt tên cột:** Giữ nguyên tên cột gốc ở hai bộ dữ liệu nguồn để đảm bảo khả năng truy vết; sử dụng `snake_case` tiếng Việt không dấu cho các cột tạo mới (Feature Engineering) và các cột tổng hợp cấp quốc gia/nhóm.
- **Quy ước định dạng số:** Dùng dấu phẩy (`,`) cho phần thập phân và dấu chấm (`.`) cho phân tách hàng nghìn trong văn bản mô tả tiếng Việt; giữ nguyên dấu chấm (`.`) bên trong ký hiệu mã nguồn và giá trị cấu hình YAML (ví dụ `5.0`, `15.0`, `50.0`, `2.4`).

---

## 1. Bảng 1 – Dữ liệu tiêm chủng và tử vong COVID-19 (Nguồn thô 1)

- **Tệp nguồn (chỉ đọc):** `data/raw/covid-vaccination-vs-death_ratio.csv` (`3.014.685` bytes ≈ `2,88 MB`)
- **Nguồn gốc & Giấy phép:** Kaggle / Our World in Data (`CC0: Public Domain`).
- **Kích thước thô:** 32.911 dòng x 10 cột (197 quốc gia/vùng lãnh thổ, 472 mốc ngày quan sát từ `2020-12-13` đến `2022-03-29`; biên kỳ cấu hình trong `cau_hinh.yaml`: `2020-12-01` đến `2022-03-31`).
- **Độ phân giải (Granularity):** Mỗi dòng là một bản ghi cập nhật của một quốc gia trong một ngày, khóa logic `(country, date)` duy nhất (0 dòng trùng).
- **Lớp xử lý:** `NapCsv` (`src/covid_19/nap.py`) -> `LamSachCovid` (`src/covid_19/lam_sach.py`).

| Tên cột (gốc & chuẩn hóa) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Tình trạng lỗi (Missing, Outliers, Khóa ghép...) |
| :--- | :--- | :--- | :--- | :--- |
| `Unnamed: 0` *(loại bỏ)* | `int64` | Không đơn vị (chỉ số thứ tự) / `[0, 32.910]` | Cột chỉ số dòng thừa sinh ra từ bước xuất CSV của tác giả gốc. | Missing: 0. Loại bỏ trong `LamSachCovid` (theo `cot_loai_bo_covid` trong `cau_hinh.yaml`). |
| `country` -> `country` | `str` | Danh mục / 197 quốc gia & vùng lãnh thổ | Tên quốc gia hoặc vùng lãnh thổ ghi nhận số liệu COVID-19. | Khóa ghép trái (`khoa_trai_covid`) & khóa khử trùng. Missing: 0; khoảng trắng thừa: 0; lệch hoa/thường: 0. Áp dụng `strip()` và ánh xạ 4 tên lệch sang chuẩn Food (`Viet Nam` -> `Vietnam`, `The United Kingdom` -> `United Kingdom`, `Republic of Korea` -> `Korea, South`, `Bolivia (Plurinational State of)` -> `Bolivia`), tổng `1.401` dòng chuẩn hóa (góp vào `danh_muc_chuan_hoa`). Còn 36 vùng lãnh thổ chỉ có ở bảng COVID không có cặp bên Food (giữ lại với `NaN` ở cột Food khi `LEFT JOIN` và gộp vào `'Khong ro'` ở bước phân tích/vẽ biểu đồ). |
| `iso_code` -> `iso_code` | `str` | Mã chuẩn ISO 3166-1 alpha-3 / Chuỗi 3 ký tự in hoa (197 mã duy nhất, VD: `AFG`, `VNM`) | Mã định danh quốc tế 3 ký tự của quốc gia/vùng lãnh thổ. | Missing: 0. Giữ nguyên để đối chiếu định danh; chỉ dùng `strip()`. |
| `date` -> `date` | Thô: `str` -> Sạch: `datetime64[ns]` | Ngày lịch (`YYYY-MM-DD`) / Hợp lệ theo `cau_hinh.yaml`: `2020-12-01` đến `2022-03-31` (quan sát thực tế: `2020-12-13` đến `2022-03-29`) | Ngày báo cáo số liệu tiêm chủng và tử vong COVID-19. | Lỗi sai kiểu (`kieu_sai`): `32.911` ô lưu dạng chuỗi (cùng `44` ô `'<2.5'` bên Food tạo thành tổng `kieu_sai = 32.955`); 0 dòng sai định dạng khi ép `pd.to_datetime`. Khóa khử trùng cùng `country`. Lưu ý nghiệp vụ: chuỗi ngày không liên tục (`17,98%` bước nhảy `> 1` ngày trên `32.714` cặp bản ghi liên tiếp, khoảng trống lớn nhất 188 ngày), không nội suy qua khoảng trống. |
| `total_vaccinations` -> `total_vaccinations` | `float64` | Liều vắc xin (tích lũy) / `>= 0` (thực tế: 1 – 3.243.599.000) | Tổng số mũi vắc xin đã tiêm cộng dồn tính đến ngày `date` (gồm cả mũi 1, mũi 2, mũi nhắc). | Missing: 0. Không có giá trị âm. Giữ nguyên để tham chiếu quy mô chiến dịch. |
| `people_vaccinated` -> `people_vaccinated` | `float64` | Người (tích lũy) / `>= 0` (thực tế: 1 – 1.275.541.000) | Tổng số người đã tiêm ít nhất 1 mũi vắc xin tính đến ngày `date`. | Missing: 0. Có 255 dòng `people_vaccinated > population` (tại Gibraltar: 166, Malta: 88, Niue: 1 dòng do tiêm cho lao động vãng lai/mẫu số dân số cũ). |
| `people_fully_vaccinated` -> `people_fully_vaccinated` | `float64` | Người (tích lũy) / `>= 0` (thực tế: 1 – 1.240.777.000) | Tổng số người đã hoàn thành đủ liều cơ bản vắc xin COVID-19 tính đến ngày `date`. | Missing: 0; không giảm ngược theo thời gian (0 dòng không đơn điệu). Có 221 dòng `people_fully_vaccinated > population` (Gibraltar: 154, Malta: 67), xử lý bằng cắt trần ở cột tỷ lệ tạo mới `ty_le_tiem_du_lieu`. |
| `New_deaths` -> `New_deaths` | `int64` | Ca tử vong / ngày / Hợp lệ: `>= 0` (thực tế thô: -2.440 – 11.447) | Số ca tử vong mới do COVID-19 ghi nhận tại ngày `date`. | Missing: 0. Outlier phi logic: có 6 dòng âm (`New_deaths < 0`, nặng nhất Mỹ `-2.440` ngày `2022-03-16` do hiệu chỉnh hồi cứu). Xử lý: cắt cận dưới về 0 (`clip(lower=0)` theo `new_deaths_toi_thieu`) và ghi log. |
| `population` -> `population` | `float64` | Người / `> 0` (thực tế: 1.373 – 1.447.065.329) | Dân số quốc gia dùng làm mẫu số thống nhất cho toàn bộ chỉ số bao phủ vắc xin và tử vong trên 100.000 dân. | Missing: 0; bất biến theo ngày trong từng quốc gia (197 giá trị duy nhất). Chênh lệch trung bình 2,76% trên 161 quốc gia sau ánh xạ (2,78% trên 157 nước khớp thô; tối đa 24,69% tại Serbia) so với cột `Population` bên Food nên chọn cột này làm mẫu số chuẩn duy nhất. |
| `ratio` -> `ratio` | `float64` | Phần trăm (%) / Hợp lệ sau sạch: `[0,0; 100,0]` (thực tế thô: `1,14e-05` – 124,74; không có dòng bằng 0 tuyệt đối) | Tỷ lệ dân số đã tiêm ít nhất 1 mũi (`people_vaccinated / population * 100`). | Missing: 0. Bẫy ngữ nghĩa: kiểm chứng độ lệch tối đa `0,00e+00` cho thấy đây là tỷ lệ tiêm 1 mũi, không dùng thay tỷ lệ tiêm đủ liều. Outlier: 255 dòng `> 100%` (Gibraltar: 166, Malta: 88, Niue: 1), cắt trần về `[0,0; 100,0]` theo `cau_hinh.yaml`. |

---

## 2. Bảng 2 – Dữ liệu cơ cấu lương thực và thiếu dinh dưỡng toàn cầu (Nguồn thô 2)

- **Tệp nguồn (chỉ đọc):** `data/raw/Food_Supply_Quantity_kg_Data.csv` (`44.319` bytes ≈ `0,04 MB`)
- **Nguồn gốc & Giấy phép:** Kaggle / FAO (`CC BY-SA 3.0`).
- **Kích thước thô:** 170 dòng x 32 cột (170 quốc gia duy nhất, ảnh chụp mặt cắt ngang nền FAO).
- **Độ phân giải (Granularity):** Mỗi dòng đại diện cho đúng một quốc gia, khóa `Country` duy nhất 100% (`is_unique == True`, 0 dòng trùng).
- **Lớp xử lý:** `NapCsv` (`src/covid_19/nap.py`) -> `LamSachFood` (`src/covid_19/lam_sach.py`).
- **Lưu ý cấu trúc tỷ trọng thực phẩm:** Theo nguồn gốc FAO/Kaggle, tổng `Animal Products + Vegetal Products` xấp xỉ 50% và tổng 21 nhóm thực phẩm chi tiết còn lại cũng xấp xỉ 50% (tổng cả 23 cột thực phẩm bằng 100%). Cần lưu ý thang chuẩn này khi phân tích cơ cấu động vật/thực vật.

### 2.1. Nhóm cột định danh, dinh dưỡng cốt lõi và cột trùng ngữ nghĩa (9 cột)

| Tên cột (gốc & chuẩn hóa) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Tình trạng lỗi (Missing, Outliers, Khóa ghép...) |
| :--- | :--- | :--- | :--- | :--- |
| `Country` -> `Country` *(bỏ sau ghép)* | `str` | Danh mục / 170 quốc gia duy nhất | Tên quốc gia theo bộ dữ liệu nguồn cung thực phẩm FAO. | Khóa ghép phải (`khoa_phai_food`) & khóa khử trùng (`is_unique == True`). Missing: 0; khoảng trắng thừa: 0. Làm sạch `1` dòng chứa ký tự nhiễu `*` (`Taiwan*` -> `Taiwan`) theo `ky_tu_nhieu_can_xoa` (cùng `1.401` dòng bên COVID tạo thành `danh_muc_chuan_hoa = 1.402`). Có 9 nước chỉ xuất hiện ở bảng Food không có cặp bên COVID. |
<<<<<<< Updated upstream
| `Undernourished` -> `Undernourished` | Thô: `str` -> Sạch: `float64` | Phần trăm dân số (%) / Hợp lệ: `[0,0; 100,0]` (thực tế sau sạch: 2,4 – 59,6) | Tỷ lệ phần trăm dân số bị thiếu dinh dưỡng (an ninh lương thực) của quốc gia (biến phân nhóm chính của đề tài). | Missing (`gia_tri_thieu`, tổng toàn bảng Food: `36` ô): thiếu 7 quốc gia (4,12%: Antigua and Barbuda, Bahamas, Grenada, Republic of Moldova, Saint Kitts and Nevis, Saint Lucia, Tajikistan), giữ `NaN`, gán nhóm `'Khong ro'` trong `LamSachFood` và tách riêng khi so sánh nhóm `<5%` vs `>=15%`. Sai kiểu (`kieu_sai`): 44 quốc gia ghi chuỗi ngưỡng `'<2.5'` (cùng `32.911` ô `date` bên COVID tạo thành tổng `kieu_sai = 32.955`), quy đổi sang `2.4` (theo `gia_tri_thay_the_nguong_thap` trong YAML) rồi ép `float64` nhằm giữ giá trị sát cận trên khoảng `<2.5%` (hạn chế kéo lệch phân phối so với gán `0`) và bảo toàn đúng nhóm/thứ hạng. |
| `Obesity` -> `Obesity` | `float64` | Phần trăm dân số trưởng thành (%) / `[0,0; 100,0]` (thực tế: 2,1 – 45,6) | Tỷ lệ béo phì ở người trưởng thành của quốc gia (cột bắt buộc trong lược đồ kiểm tra đầu vào của `cau_hinh.yaml`). | Missing: thiếu 3 quốc gia (1,76%: French Polynesia, New Caledonia, `Taiwan*`). Giữ nguyên `NaN` (không điền giả định) trong `du_lieu_sach.csv` để phục vụ đối chiếu dinh dưỡng mở rộng. |
=======
| `Undernourished` -> `Undernourished` | Thô: `str` -> Sạch: `float64` | Phần trăm dân số (%) / Hợp lệ: `[0,0; 100,0]` (thực tế sau sạch: 2,4 – 59,6) | Tỷ lệ phần trăm dân số bị thiếu dinh dưỡng (an ninh lương thực) của quốc gia (biến phân nhóm chính của đề tài). | Missing (`gia_tri_thieu`, tổng toàn bảng Food thô: `36` ô; trong `du_lieu_sach.csv` là `3.850` dòng `NaN` = `3.324` dòng của 36 lãnh thổ không khớp + `526` dòng của 7 nước nêu bên dưới): thiếu 7 quốc gia (4,12%: Antigua and Barbuda, Bahamas, Grenada, Republic of Moldova, Saint Kitts and Nevis, Saint Lucia, Tajikistan), giữ `NaN`, gán nhóm `'Khong ro'` trong `LamSachFood` và tách riêng khi so sánh nhóm `<5%` vs `>=15%`. Sai kiểu (`kieu_sai`): 44 quốc gia ở bảng Food thô ghi chuỗi ngưỡng `'<2.5'` (bảng sạch còn 42 nước mang giá trị `2.4`, vì Czechia và Turkey thuộc 9 nước chỉ có ở Food; cùng `32.911` ô `date` bên COVID tạo thành tổng `kieu_sai = 32.955`), quy đổi sang `2.4` (theo `gia_tri_thay_the_nguong_thap` trong YAML) rồi ép `float64` nhằm giữ giá trị sát cận trên khoảng `<2.5%` (hạn chế kéo lệch phân phối so với gán `0`) và bảo toàn đúng nhóm/thứ hạng. |
| `Obesity` -> `Obesity` | `float64` | Phần trăm dân số trưởng thành (%) / `[0,0; 100,0]` (thực tế: 2,1 – 45,6) | Tỷ lệ béo phì ở người trưởng thành của quốc gia (cột bắt buộc trong lược đồ kiểm tra đầu vào của `cau_hinh.yaml`). | Missing ở bảng Food thô: 3 quốc gia (1,76%: French Polynesia, New Caledonia, `Taiwan*`). Giữ nguyên `NaN` (không điền giả định). Trong `du_lieu_sach.csv` có `3.436` dòng `NaN` (= `3.324` dòng của 36 lãnh thổ không khớp Food + `112` dòng của French Polynesia và New Caledonia); `Taiwan` không có trong bảng ghép vì không có bên COVID. |
>>>>>>> Stashed changes
| `Confirmed` *(loại bỏ)* | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,0003 – 10,4082) | Tỷ lệ ca nhiễm COVID-19 tích lũy chụp tại thời điểm cũ đầu năm 2021. | Missing: 6 (3,53%). Loại bỏ (`cot_loai_bo_food`) vì là ảnh chụp lỗi thời, không khớp giai đoạn 12/2020 – 03/2022. |
| `Deaths` *(loại bỏ)* | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,0000 – 0,1854) | Tỷ lệ tử vong COVID-19 chụp tại thời điểm cũ đầu năm 2021. | Missing: 6 (3,53%). Loại bỏ (`cot_loai_bo_food`) để tránh trùng ngữ nghĩa với `New_deaths` bên Bảng 1. |
| `Recovered` *(loại bỏ)* | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,0000 – 9,0399) | Tỷ lệ ca hồi phục COVID-19 chụp tại thời điểm cũ đầu năm 2021. | Missing: 6 (3,53%). Loại bỏ (`cot_loai_bo_food`), không phục vụ câu hỏi phân tích. |
| `Active` *(loại bỏ)* | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,0000 – 8,0198) | Tỷ lệ ca đang điều trị COVID-19 chụp tại thời điểm cũ đầu năm 2021. | Missing: 8 (4,71%). Loại bỏ (`cot_loai_bo_food`), không phục vụ câu hỏi phân tích. |
| `Population` *(loại bỏ)* | `float64` | Người / `> 0` (thực tế: 54.000 – 1.402.385.000) | Dân số quốc gia theo nguồn Food (năm tham chiếu khác Bảng 1). | Missing: 0. Loại bỏ (`cot_loai_bo_food`) do lệch tối đa 24,69% so với `population` bên COVID; thống nhất chỉ giữ `population` của Bảng 1. |
| `Unit (all except Population)` *(loại bỏ)* | `str` | Hằng số chuỗi / Duy nhất giá trị `'%'` | Cột ghi chú đơn vị đo cho các cột tỷ trọng trong bảng Food. | Missing: 0; 1 giá trị duy nhất (`'%'`). Loại bỏ (`cot_loai_bo_food`) vì không mang thông tin biến thiên. |

### 2.2. Nhóm 23 cột cơ cấu nguồn cung thực phẩm theo khối lượng (kg)

Tất cả 23 cột dưới đây đều có Missing: 0, kiểu `float64`, đơn vị tính là phần trăm tỷ trọng khối lượng cung ứng thực phẩm (`%`, quy đổi trên tổng 23 nhóm = 100%), miền hợp lệ `[0,0; 100,0]`, được giữ lại trong `du_lieu_sach.csv` để phục vụ đối chiếu cơ cấu dinh dưỡng mở rộng:

| Tên cột (gốc & chuẩn hóa) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Tình trạng lỗi (Missing, Outliers, Khóa ghép...) |
| :--- | :--- | :--- | :--- | :--- |
| `Animal Products` -> `Animal Products` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 1,7391 – 26,8865) | Tổng tỷ trọng sản phẩm có nguồn gốc động vật (cột bắt buộc trong lược đồ kiểm tra đầu vào của `cau_hinh.yaml`). | Missing: 0. Không có giá trị âm hay ngoại lai phi logic; giữ nguyên để đối chiếu mở rộng. |
| `Vegetal Products` -> `Vegetal Products` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 23,1132 – 48,2585) | Tổng tỷ trọng sản phẩm có nguồn gốc thực vật (cột bắt buộc trong lược đồ kiểm tra đầu vào của `cau_hinh.yaml`). | Missing: 0. Không có giá trị âm; cộng với `Animal Products` luôn xấp xỉ 50%. |
| `Alcoholic Beverages` -> `Alcoholic Beverages` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0000 – 15,3706) | Tỷ trọng đồ uống có cồn trong nguồn cung thực phẩm. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Animal fats` -> `Animal fats` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0010 – 1,3559) | Tỷ trọng mỡ động vật. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Aquatic Products, Other` -> `Aquatic Products, Other` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0000 – 1,6794) | Tỷ trọng thủy sản khác ngoài cá và hải sản chính. | Missing: 0. Phần lớn bằng 0,0; hợp lệ, giữ nguyên. |
| `Cereals - Excluding Beer` -> `Cereals - Excluding Beer` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 3,4014 – 29,8045) | Tỷ trọng ngũ cốc (không tính bia). | Missing: 0. Hợp lệ, giữ nguyên. |
| `Eggs` -> `Eggs` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0239 – 1,6960) | Tỷ trọng trứng gia cầm. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Fish, Seafood` -> `Fish, Seafood` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0342 – 8,7959) | Tỷ trọng cá và hải sản. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Fruits - Excluding Wine` -> `Fruits - Excluding Wine` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,6596 – 19,3028) | Tỷ trọng trái cây (không tính rượu vang). | Missing: 0. Hợp lệ, giữ nguyên. |
| `Meat` -> `Meat` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,3560 – 8,1700) | Tỷ trọng các loại thịt. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Milk - Excluding Butter` -> `Milk - Excluding Butter` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0963 – 20,8378) | Tỷ trọng sữa và sản phẩm từ sữa (không tính bơ). | Missing: 0. Hợp lệ, giữ nguyên. |
| `Miscellaneous` -> `Miscellaneous` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0000 – 3,6634) | Tỷ trọng nhóm thực phẩm hỗn hợp khác. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Offals` -> `Offals` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0000 – 1,2256) | Tỷ trọng nội tạng động vật. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Oilcrops` -> `Oilcrops` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0098 – 12,1763) | Tỷ trọng cây có dầu (đậu nành, lạc, dừa...). | Missing: 0. Hợp lệ, giữ nguyên. |
| `Pulses` -> `Pulses` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0000 – 3,4838) | Tỷ trọng các loại đậu hạt khô. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Spices` -> `Spices` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0000 – 0,6626) | Tỷ trọng gia vị. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Starchy Roots` -> `Starchy Roots` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,6796 – 27,7128) | Tỷ trọng cây có củ giàu tinh bột (khoai tây, sắn...). | Missing: 0. Hợp lệ, giữ nguyên. |
| `Stimulants` -> `Stimulants` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0042 – 1,2823) | Tỷ trọng nhóm chất kích thích nhẹ (cà phê, trà, ca cao). | Missing: 0. Hợp lệ, giữ nguyên. |
| `Sugar & Sweeteners` -> `Sugar & Sweeteners` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,3666 – 9,7259) | Tỷ trọng đường và chất tạo ngọt. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Sugar Crops` -> `Sugar Crops` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0000 – 3,0677) | Tỷ trọng cây lấy đường (mía, củ cải đường). | Missing: 0. Phần lớn bằng 0,0; hợp lệ, giữ nguyên. |
| `Treenuts` -> `Treenuts` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0000 – 0,7569) | Tỷ trọng các loại hạt cứng từ cây thân gỗ. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Vegetable Oils` -> `Vegetable Oils` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,0915 – 2,2026) | Tỷ trọng dầu thực vật. | Missing: 0. Hợp lệ, giữ nguyên. |
| `Vegetables` -> `Vegetables` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 0,8570 – 19,2995) | Tỷ trọng rau xanh. | Missing: 0. Hợp lệ, giữ nguyên. |

---

## 3. Bảng 3 – Bảng tổng hợp sau khi ghép và làm sạch (`data/processed/du_lieu_sach.csv`)

- **Cơ chế hợp nhất (`BoLamSachCoSo.hop_nhat_nguon`):**
  - **Phép ghép:** `LEFT JOIN` từ Bảng 1 đã sạch (trái) sang Bảng 2 đã sạch (phải) theo khóa `country` <-> `Country` với ràng buộc `validate="many_to_one"` (chống lỗi nổ dòng). Sau khi ghép, loại bỏ cột khóa trùng `Country` của bảng phải.
  - **Kích thước dự kiến sau ghép:** 32.911 dòng x 37 cột (gồm 9 cột sạch từ COVID + 2 cột tạo mới theo dòng từ COVID + 25 cột sạch từ Food + 1 cột phân nhóm dinh dưỡng).
  - **Độ phủ sau khi ánh xạ 4 cặp tên quốc gia:** Khớp được 161 quốc gia (29.587 dòng, chiếm 89,90%), cứu thêm 1.401 dòng so với ghép thô (28.186 dòng). Còn 36 vùng lãnh thổ nhỏ (3.324 dòng, 10,10%) chỉ có ở Bảng 1 được giữ lại với giá trị `NaN` ở các cột Food (gồm cả cột `nhom_thieu_dinh_duong` trong `data/processed/du_lieu_sach.csv`), không bị bỏ im lặng và được ghi tổng số dòng không khớp (`3.324` dòng) vào `ket_qua/nhat_ky.log`; khi nạp sang `BoPhanTichCovid` và `BoVeBieuDo`, các dòng `NaN` này tự động được điền nhãn `'Khong ro'`.
  - **Đối chiếu 4 khóa `thong_ke_lam_sach` (khớp `ket_qua/tom_tat.json`):** `gia_tri_thieu = 36` (`0` COVID + `36` Food), `ban_ghi_trung = 0`, `kieu_sai = 32.955` (`32.911` ô `date` + `44` ô `'<2.5'`), `danh_muc_chuan_hoa = 1.402` (`1.401` dòng COVID + `1` dòng `Taiwan*` Food).
  - **Phân bổ 197 quốc gia theo `nhom_thieu_dinh_duong` (sau khi gộp `NaN` vào `'Khong ro'` ở bước phân tích):**
    - `'Thap (<5%)'`: 66 nước (18.069 dòng)
    - `'Trung binh (5-<15%)'`: 53 nước (7.897 dòng)
    - `'Cao (>=15%)'`: 35 nước (3.095 dòng)
    - `'Khong ro'`: 43 nước (3.850 dòng = 7 nước khớp nhưng thiếu `Undernourished` mang `'Khong ro'` sẵn từ `LamSachFood` [526 dòng] + 36 lãnh thổ không khớp Food mang `NaN` trong `du_lieu_sach.csv` [3.324 dòng] và được `BoPhanTichCovid`/`BoVeBieuDo` điền thành `'Khong ro'`)

### 3.1. Các cột tạo mới cấp dòng trong `data/processed/du_lieu_sach.csv` (3 cột)

Ngoài 9 cột sạch của Bảng 1 và 25 cột sạch của Bảng 2, bảng tổng hợp bổ sung 3 cột dẫn xuất sau (tổng cộng 37 cột):

| Tên cột (gốc & chuẩn hóa) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Tình trạng lỗi (Missing, Outliers, Khóa ghép...) |
| :--- | :--- | :--- | :--- | :--- |
| *(Tạo mới)* -> `ty_le_tiem_du_lieu` | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: `1,53e-06` – 100,00) | Tỷ lệ dân số đã tiêm đủ liều tính đến ngày `date`: `(people_fully_vaccinated / population) * 100`. | Tính vector hóa trong `LamSachCovid`; lọc an toàn `population > 0` (nếu `<= 0` trả `NaN`) và cắt trần về `[0,0; 100,0]` theo `ty_le_tiem_toi_thieu` / `ty_le_tiem_toi_da` để xử lý 221 dòng vượt 100% (Gibraltar, Malta). Missing trên tập hiện tại: 0. |
| *(Tạo mới)* -> `thang` | `str` | Tháng lịch (`YYYY-MM`) / 16 tháng từ `'2020-12'` đến `'2022-03'` | Nhãn tháng trích xuất từ cột `date` phục vụ gom nhóm diễn biến bao phủ vắc xin theo tháng. | Sinh bằng `date.dt.to_period('M').astype(str)` theo tên cấu hình `cot_tao_moi.thang`. Missing: 0. |
| *(Tạo mới)* -> `nhom_thieu_dinh_duong` | `str` | Danh mục / 4 nhãn cấu hình trong `cau_hinh.yaml`: `'Thap (<5%)'`, `'Trung binh (5-<15%)'`, `'Cao (>=15%)'`, `'Khong ro'` | Phân tầng quốc gia theo mức độ thiếu dinh dưỡng nền (`< 5,0%`, `5,0% – <15,0%`, `>= 15,0%`, hoặc thiếu dữ liệu). | Gán bằng ngưỡng `nguong_dinh_duong_thap` (`5.0`) và `nguong_dinh_duong_cao` (`15.0`) trong `LamSachFood`: 7 nước khớp nhưng thiếu `Undernourished` (`526` dòng) nhận `'Khong ro'`; 36 lãnh thổ không khớp Food (`3.324` dòng) mang `NaN` trong `du_lieu_sach.csv` và được `BoPhanTichCovid`/`BoVeBieuDo` điền nhãn `'Khong ro'` khi tổng hợp và trực quan hóa. |

### 3.2. Các cột tổng hợp đầu ra từ `BoPhanTichCovid` (xuất tại `ket_qua/bang/` và `ket_qua/tom_tat.json`)

Các cột dưới đây **không nằm trong `data/processed/du_lieu_sach.csv`**, mà được sinh trong bước phân tích (`BoPhanTichCovid`) và xuất ra hai tệp bảng tại `ket_qua/bang/`:
- `ket_qua/bang/b1_tong_hop_theo_nhom_dinh_duong.csv`: **4 dòng x 9 cột** (tổng hợp theo 4 nhóm thiếu dinh dưỡng, kể cả `'Khong ro'`; hàm `tra_loi_cau_hoi()` lấy trực tiếp 2 nhóm cực đoan `'Thap (<5%)'` [66 nước] và `'Cao (>=15%)'` [35 nước] để tính tỷ số chênh lệch; cờ `loai_thieu_dinh_duong_null_khi_phan_nhom` trong `cau_hinh.yaml` kiểm soát việc ẩn `'Khong ro'` trên biểu đồ ở `BoVeBieuDo`).
- `ket_qua/bang/b2_nhom_ton_thuong_kep.csv`: **30 dòng x 8 cột** (lọc từ bảng trung gian 197 quốc gia do `_tao_bang_cap_quoc_gia()` dựng trong bộ nhớ — gồm các quốc gia nhóm `'Cao (>=15%)'` có `dat_moc_50pct == False`).

#### 3.2.1. Cột dẫn xuất cấp quốc gia (trong bảng trung gian 197 quốc gia và `b2_nhom_ton_thuong_kep.csv`)

Ngoài các cột nền (`country`, `nhom_thieu_dinh_duong`, `ty_le_tiem_du_lieu` [lấy `max` theo quốc gia], `population`, `Undernourished`), bảng cấp quốc gia bổ sung 3 cột dẫn xuất sau:

| Tên cột (dẫn xuất) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Giới hạn diễn giải |
| :--- | :--- | :--- | :--- | :--- |
| *(Tổng hợp cấp quốc gia)* -> `tong_ca_tu_vong` | `int64` | Ca tử vong / `>= 0` (thực tế 197 nước: 0 – 673.358; trong `b2`: 0 – 10.147) | Tổng số ca tử vong COVID-19 ghi nhận trên các ngày có báo cáo của từng quốc gia (`sum(New_deaths)`). | Đổi tên từ tổng cột `New_deaths` trong `_tao_bang_cap_quoc_gia()` sau khi đã cắt cận dưới `>= 0`. |
| *(Tổng hợp cấp quốc gia)* -> `dat_moc_50pct` | `bool` | Nhị phân / `{True, False}` | Đánh dấu quốc gia có đạt mốc tối thiểu 50% dân số tiêm đủ liều trong giai đoạn quan sát hay không (`max(ty_le_tiem_du_lieu) >= 50.0`). | Sinh theo `moc_bao_phu_muc_tieu_pct` (`50.0`) trong `cau_hinh.yaml`. Lưu ý biên: trên tập hiện tại, `max` trùng giá trị ngày cuối vì `people_fully_vaccinated` đơn điệu không giảm (`0` dòng giảm ngược); trên dữ liệu mới có hiệu chỉnh hồi cứu giảm, công thức này phản ánh trạng thái *đã từng đạt mốc trong kỳ*. |
| *(Tổng hợp cấp quốc gia)* -> `ty_le_tu_vong_tren_100k` | `float64` | Ca tử vong / 100.000 dân / `>= 0` (thực tế 197 nước: 0,00 – 312,83; trong `b2`: 0,00 – 102,81) | Tỷ lệ tử vong COVID-19 tích lũy trên 100.000 dân trong giai đoạn quan sát: `(tong_ca_tu_vong / population) * 100000`. | Sinh theo `he_so_tu_vong_dan_so` (`100000`); trả `NaN` nếu `population <= 0`. Giới hạn diễn giải: do chuỗi ngày đứt quãng không đều (`17,98%` bước nhảy `> 1` ngày trên `32.714` cặp liên tiếp), chỉ số này phản ánh tổng tử vong trên các ngày có báo cáo vắc xin, không nội suy ngày thiếu. |

#### 3.2.2. Cột tổng hợp cấp nhóm thiếu dinh dưỡng (`b1_tong_hop_theo_nhom_dinh_duong.csv`)

Ngoài cột khóa nhóm `nhom_thieu_dinh_duong` (đã mô tả ở Mục 3.1), tệp `b1_tong_hop_theo_nhom_dinh_duong.csv` gồm 8 cột thống kê mô tả sau:

| Tên cột (tổng hợp theo nhóm) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú tính toán |
| :--- | :--- | :--- | :--- | :--- |
| `so_quoc_gia` | `int64` | Quốc gia / `>= 1` (thực tế: 35 – 66) | Số lượng quốc gia duy nhất thuộc từng nhóm thiếu dinh dưỡng. | Đếm `nunique(country)` trên bảng cấp quốc gia (tổng 4 nhóm = 197 quốc gia). |
| `ty_le_tiem_du_lieu_trung_binh` | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 23,42 – 64,86) | Trung bình cộng tỷ lệ bao phủ tiêm đủ liều của các quốc gia trong nhóm. | Tính `mean(ty_le_tiem_du_lieu)` theo nhóm (trọng số đều theo quốc gia). |
| `ty_le_tiem_du_lieu_trung_vi` | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 17,06 – 69,66) | Trung vị tỷ lệ bao phủ tiêm đủ liều của các quốc gia trong nhóm. | Tính `median(ty_le_tiem_du_lieu)` để đối chiếu độ lệch với trung bình. |
| `so_quoc_gia_dat_moc_50pct` | `int64` | Quốc gia / `>= 0` (thực tế: 5 – 52) | Số quốc gia trong nhóm đạt mốc bao phủ mục tiêu (mặc định 50%). | Tính `sum(dat_moc_50pct)` theo từng nhóm. |
| `ty_le_dat_moc_50pct` | `float64` | Phần trăm nhóm (%) / `[0,0; 100,0]` (thực tế: 14,29 – 78,79) | Tỷ lệ phần trăm số quốc gia trong nhóm đạt mốc bao phủ mục tiêu. | Tính `mean(dat_moc_50pct) * 100,0` theo từng nhóm. |
| `ty_le_tu_vong_tren_100k_trung_binh` | `float64` | Ca tử vong / 100.000 dân / `>= 0` (thực tế: 8,95 – 87,70) | Trung bình cộng tỷ lệ tử vong trên 100.000 dân của các quốc gia trong nhóm. | Tính `mean(ty_le_tu_vong_tren_100k)` theo từng nhóm. |
| `ty_le_tu_vong_tren_100k_trung_vi` | `float64` | Ca tử vong / 100.000 dân / `>= 0` (thực tế: 0,54 – 74,92) | Trung vị tỷ lệ tử vong trên 100.000 dân của các quốc gia trong nhóm. | Tính `median(ty_le_tu_vong_tren_100k)` giúp đánh giá ảnh hưởng ngoại lai. |
| `tong_ca_tu_vong` | `int64` | Ca tử vong / `>= 0` (thực tế: 5.460 – 2.484.218) | Tổng cộng dồn số ca tử vong COVID-19 ghi nhận của toàn bộ quốc gia trong nhóm. | Tính `sum(tong_ca_tu_vong)` theo từng nhóm. |

