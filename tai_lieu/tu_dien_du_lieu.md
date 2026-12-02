# Từ điển dữ liệu (Data Dictionary)

- **Đề tài:** Phân tích mối tương quan giữa tỷ lệ bao phủ vắc xin COVID-19, tỷ lệ tử vong và thực trạng an ninh lương thực toàn cầu
- **Nhóm thực hiện:** Nhóm 33
  - Tôn Thất Thiện Minh: 25280027
  - Đặng Huỳnh Khánh Vy: 25280052
  - Trần Thị Thu Uyên: 25280078
- **Tệp cấu hình tham chiếu:** `cau_hinh.yaml` (đặt tại thư mục gốc kho mã).
- **Quy ước kiểu dữ liệu:** Cột *Kiểu dữ liệu* ghi kiểu khi đọc thô (`str` / `object` tùy phiên bản pandas) và kiểu mục tiêu sau làm sạch trong Python/pandas (`datetime64[ns]`, `float64`, `int64`, `str`). Lưu ý: khi nạp lại `data/processed/du_lieu_sach.csv` bằng `pd.read_csv()`, cần truyền `parse_dates=['date']` để khôi phục kiểu `datetime64[ns]`.
- **Quy ước đặt tên cột:** Giữ nguyên tên cột gốc ở hai bộ dữ liệu nguồn để đảm bảo khả năng truy vết; sử dụng `snake_case` tiếng Việt không dấu cho các cột tạo mới (Feature Engineering) và các cột tổng hợp cấp quốc gia.

---

## 1. Bảng 1 – Dữ liệu tiêm chủng và tử vong COVID-19 (Nguồn thô 1)

- **Tệp nguồn (chỉ đọc):** `data/raw/covid-vaccination-vs-death_ratio.csv`
- **Kích thước thô:** 32.911 dòng x 10 cột (197 quốc gia/vùng lãnh thổ, 472 mốc ngày từ `2020-12-13` đến `2022-03-29`).
- **Độ phân giải (Granularity):** Mỗi dòng là một bản ghi cập nhật của một quốc gia trong một ngày, khóa logic `(country, date)` duy nhất (0 dòng trùng).
- **Lớp xử lý:** `NapCsv` (`src/covid_19/nap.py`) -> `LamSachCovid` (`src/covid_19/lam_sach.py`).

| Tên cột (gốc & chuẩn hóa) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Tình trạng lỗi (Missing, Outliers, Khóa ghép...) |
| :--- | :--- | :--- | :--- | :--- |
| `Unnamed: 0` *(loại bỏ)* | `int64` | Không đơn vị (chỉ số thứ tự) / `[0, 32.910]` | Cột chỉ số dòng thừa sinh ra từ bước xuất CSV của tác giả gốc. | Missing: 0. Loại bỏ trong `LamSachCovid` (theo `cot_loai_bo_covid` trong `cau_hinh.yaml`). |
| `country` -> `country` | `str` | Danh mục / 197 quốc gia & vùng lãnh thổ | Tên quốc gia hoặc vùng lãnh thổ ghi nhận số liệu COVID-19. | Khóa ghép trái (`khoa_trai_covid`) & khóa khử trùng. Missing: 0; khoảng trắng thừa: 0; lệch hoa/thường: 0. Áp dụng `strip()` và ánh xạ 4 tên lệch sang chuẩn Food (`Viet Nam` -> `Vietnam`, `The United Kingdom` -> `United Kingdom`, `Republic of Korea` -> `Korea, South`, `Bolivia (Plurinational State of)` -> `Bolivia`). Còn 36 vùng lãnh thổ chỉ có ở bảng COVID không có cặp bên Food (giữ lại khi `LEFT JOIN` và gán nhóm `'Khong ro'`). |
| `iso_code` -> `iso_code` | `str` | Mã chuẩn ISO 3166-1 alpha-3 / Chuỗi 3 ký tự in hoa (197 mã duy nhất, VD: `AFG`, `VNM`) | Mã định danh quốc tế 3 ký tự của quốc gia/vùng lãnh thổ. | Missing: 0. Giữ nguyên để đối chiếu định danh; chỉ dùng `strip()`. |
| `date` -> `date` | Thô: `str` -> Sạch: `datetime64[ns]` | Ngày lịch (`YYYY-MM-DD`) / Hợp lệ theo `cau_hinh.yaml`: `2020-12-13` đến `2022-03-29` | Ngày báo cáo số liệu tiêm chủng và tử vong COVID-19. | Lỗi sai kiểu (`kieu_sai`): lưu dạng chuỗi; 0 dòng sai định dạng khi ép `pd.to_datetime`. Khóa khử trùng cùng `country`. Lưu ý nghiệp vụ: chuỗi ngày không liên tục (17,87% bước nhảy `> 1` ngày, khoảng trống lớn nhất 188 ngày), không nội suy qua khoảng trống. |
| `total_vaccinations` -> `total_vaccinations` | `float64` | Liều vắc xin (tích lũy) / `>= 0` (thực tế: 1 – 3.243.599.000) | Tổng số mũi vắc xin đã tiêm cộng dồn tính đến ngày `date` (gồm cả mũi 1, mũi 2, mũi nhắc). | Missing: 0. Không có giá trị âm. Giữ nguyên để tham chiếu quy mô chiến dịch. |
| `people_vaccinated` -> `people_vaccinated` | `float64` | Người (tích lũy) / `>= 0` (thực tế: 1 – 1.275.541.000) | Tổng số người đã tiêm ít nhất 1 mũi vắc xin tính đến ngày `date`. | Missing: 0. Có 255 dòng `people_vaccinated > population` (tại Gibraltar, Malta do tiêm cho lao động vãng lai/mẫu số dân số cũ). |
| `people_fully_vaccinated` -> `people_fully_vaccinated` | `float64` | Người (tích lũy) / `>= 0` (thực tế: 1 – 1.240.777.000) | Tổng số người đã hoàn thành đủ liều cơ bản vắc xin COVID-19 tính đến ngày `date`. | Missing: 0; không giảm ngược theo thời gian (0 dòng không đơn điệu). Có 221 dòng `people_fully_vaccinated > population` (Gibraltar, Malta), xử lý bằng cắt trần ở cột tỷ lệ tạo mới `ty_le_tiem_du_lieu`. |
| `New_deaths` -> `New_deaths` | `int64` | Ca tử vong / ngày / Hợp lệ: `>= 0` (thực tế thô: -2.440 – 11.447) | Số ca tử vong mới do COVID-19 ghi nhận tại ngày `date`. | Missing: 0. Outlier phi logic: có 6 dòng âm (`New_deaths < 0`, nặng nhất Mỹ `-2.440` ngày `2022-03-16` do hiệu chỉnh hồi cứu). Xử lý: cắt cận dưới về 0 (`clip(lower=0)` theo `new_deaths_toi_thieu`) và ghi log. |
| `population` -> `population` | `float64` | Người / `> 0` (thực tế: 1.373 – 1.447.065.329) | Dân số quốc gia dùng làm mẫu số thống nhất cho toàn bộ chỉ số bao phủ vắc xin và tử vong trên 100.000 dân. | Missing: 0; bất biến theo ngày trong từng quốc gia (197 giá trị duy nhất). Chênh lệch trung bình 2,78% (tối đa 24,69%) so với cột `Population` bên Food nên chọn cột này làm mẫu số chuẩn duy nhất. |
| `ratio` -> `ratio` | `float64` | Phần trăm (%) / Hợp lệ sau sạch: `[0,0; 100,0]` (thực tế thô: 0,00 – 124,74) | Tỷ lệ dân số đã tiêm ít nhất 1 mũi (`people_vaccinated / population * 100`). | Missing: 0. Bẫy ngữ nghĩa: kiểm chứng độ lệch tối đa `0,00e+00` cho thấy đây là tỷ lệ tiêm 1 mũi, không dùng thay tỷ lệ tiêm đủ liều. Outlier: 255 dòng `> 100%`, cắt trần về `[0,0; 100,0]` theo `cau_hinh.yaml`. |

---

## 2. Bảng 2 – Dữ liệu cơ cấu lương thực và thiếu dinh dưỡng toàn cầu (Nguồn thô 2)

- **Tệp nguồn (chỉ đọc):** `data/raw/Food_Supply_Quantity_kg_Data.csv`
- **Kích thước thô:** 170 dòng x 32 cột (170 quốc gia duy nhất, ảnh chụp mặt cắt ngang nền FAO).
- **Độ phân giải (Granularity):** Mỗi dòng đại diện cho đúng một quốc gia, khóa `Country` duy nhất 100% (`is_unique == True`, 0 dòng trùng).
- **Lớp xử lý:** `NapCsv` (`src/covid_19/nap.py`) -> `LamSachFood` (`src/covid_19/lam_sach.py`).
- **Lưu ý cấu trúc tỷ trọng thực phẩm:** Theo nguồn gốc FAO/Kaggle, tổng `Animal Products + Vegetal Products` xấp xỉ 50% và tổng 21 nhóm thực phẩm chi tiết còn lại cũng xấp xỉ 50% (tổng cả 23 cột thực phẩm bằng 100%). Cần lưu ý thang chuẩn này khi phân tích cơ cấu động vật/thực vật.

### 2.1. Nhóm cột định danh, dinh dưỡng cốt lõi và cột trùng ngữ nghĩa (9 cột)

| Tên cột (gốc & chuẩn hóa) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Tình trạng lỗi (Missing, Outliers, Khóa ghép...) |
| :--- | :--- | :--- | :--- | :--- |
| `Country` -> `Country` *(bỏ sau ghép)* | `str` | Danh mục / 170 quốc gia duy nhất | Tên quốc gia theo bộ dữ liệu nguồn cung thực phẩm FAO. | Khóa ghép phải (`khoa_phai_food`) & khóa khử trùng (`is_unique == True`). Missing: 0; khoảng trắng thừa: 0. Làm sạch ký tự nhiễu `*` (VD: `Taiwan*` -> `Taiwan`) theo `ky_tu_nhieu_can_xoa`. Có 9 nước chỉ xuất hiện ở bảng Food không có cặp bên COVID. |
| `Undernourished` -> `Undernourished` | Thô: `str` -> Sạch: `float64` | Phần trăm dân số (%) / Hợp lệ: `[0,0; 100,0]` (thực tế sau sạch: 2,4 – 59,6) | Tỷ lệ phần trăm dân số bị thiếu dinh dưỡng (an ninh lương thực) của quốc gia (biến phân nhóm chính của đề tài). | Missing (`gia_tri_thieu`): thiếu 7 quốc gia (4,12%: Antigua and Barbuda, Bahamas, Grenada, Republic of Moldova, Saint Kitts and Nevis, Saint Lucia, Tajikistan), giữ `NaN`, gán nhóm `'Khong ro'` và tách riêng khi so sánh nhóm `<5%` vs `>=15%`. Sai kiểu (`kieu_sai`): 44 quốc gia ghi chuỗi ngưỡng `'<2.5'`, quy đổi sang `2.4` (theo `gia_tri_thay_the_nguong_thap` trong YAML) rồi ép `float64` nhằm giữ giá trị sát cận trên khoảng `<2.5%` (hạn chế kéo lệch phân phối so với gán `0`) và bảo toàn đúng nhóm/thứ hạng. |
| `Obesity` -> `Obesity` | `float64` | Phần trăm dân số trưởng thành (%) / `[0,0; 100,0]` (thực tế: 2,1 – 45,6) | Tỷ lệ béo phì ở người trưởng thành của quốc gia. | Missing: thiếu 3 quốc gia (1,76%: French Polynesia, New Caledonia, `Taiwan*`). Giữ nguyên `NaN` (không điền giả định), tự bỏ qua trong phép tính tương quan theo cặp. |
| `Confirmed` *(loại bỏ)* | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,0003 – 10,4082) | Tỷ lệ ca nhiễm COVID-19 tích lũy chụp tại thời điểm cũ đầu năm 2021. | Missing: 6 (3,53%). Loại bỏ (`cot_loai_bo_food`) vì là ảnh chụp lỗi thời, không khớp giai đoạn 12/2020 – 03/2022. |
| `Deaths` *(loại bỏ)* | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,0000 – 0,1854) | Tỷ lệ tử vong COVID-19 chụp tại thời điểm cũ đầu năm 2021. | Missing: 6 (3,53%). Loại bỏ (`cot_loai_bo_food`) để tránh trùng ngữ nghĩa với `New_deaths` bên Bảng 1. |
| `Recovered` *(loại bỏ)* | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,0000 – 9,0399) | Tỷ lệ ca hồi phục COVID-19 chụp tại thời điểm cũ đầu năm 2021. | Missing: 6 (3,53%). Loại bỏ (`cot_loai_bo_food`), không phục vụ câu hỏi phân tích. |
| `Active` *(loại bỏ)* | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,0000 – 8,0198) | Tỷ lệ ca đang điều trị COVID-19 chụp tại thời điểm cũ đầu năm 2021. | Missing: 8 (4,71%). Loại bỏ (`cot_loai_bo_food`), không phục vụ câu hỏi phân tích. |
| `Population` *(loại bỏ)* | `float64` | Người / `> 0` (thực tế: 54.000 – 1.402.385.000) | Dân số quốc gia theo nguồn Food (năm tham chiếu khác Bảng 1). | Missing: 0. Loại bỏ (`cot_loai_bo_food`) do lệch tối đa 24,69% so với `population` bên COVID; thống nhất chỉ giữ `population` của Bảng 1. |
| `Unit (all except Population)` *(loại bỏ)* | `str` | Hằng số chuỗi / Duy nhất giá trị `'%'` | Cột ghi chú đơn vị đo cho các cột tỷ trọng trong bảng Food. | Missing: 0; 1 giá trị duy nhất (`'%'`). Loại bỏ (`cot_loai_bo_food`) vì không mang thông tin biến thiên. |

### 2.2. Nhóm 23 cột cơ cấu nguồn cung thực phẩm theo khối lượng (kg)

Tất cả 23 cột dưới đây đều có Missing: 0, kiểu `float64`, đơn vị tính là phần trăm tỷ trọng khối lượng cung ứng thực phẩm (`%`, quy đổi trên tổng 23 nhóm = 100%), miền hợp lệ `[0,0; 100,0]`, được giữ lại sau làm sạch để hỗ trợ phân tích tương quan cơ cấu dinh dưỡng:

| Tên cột (gốc & chuẩn hóa) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Tình trạng lỗi (Missing, Outliers, Khóa ghép...) |
| :--- | :--- | :--- | :--- | :--- |
| `Animal Products` -> `Animal Products` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 1,7391 – 26,8865) | Tổng tỷ trọng sản phẩm có nguồn gốc động vật (cột bắt buộc dùng phân tích tương quan). | Missing: 0. Không có giá trị âm hay ngoại lai phi logic. |
| `Vegetal Products` -> `Vegetal Products` | `float64` | % khối lượng cung ứng / `[0,0; 100,0]` (thực tế: 23,1132 – 48,2585) | Tổng tỷ trọng sản phẩm có nguồn gốc thực vật (cột bắt buộc dùng phân tích tương quan). | Missing: 0. Không có giá trị âm; cộng với `Animal Products` luôn xấp xỉ 50%. |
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
  - **Độ phủ sau khi ánh xạ 4 cặp tên quốc gia:** Khớp được 161 quốc gia (29.587 dòng, chiếm 89,90%), cứu thêm 1.401 dòng so với ghép thô (28.186 dòng). Còn 36 vùng lãnh thổ nhỏ (3.324 dòng, 10,10%) chỉ có ở Bảng 1 được giữ lại với giá trị `NaN` ở các cột Food và gán nhãn `'Khong ro'` (không bỏ im lặng, ghi đầy đủ vào `ket_qua/nhat_ky.log`).
  - **Phân bổ 197 quốc gia theo `nhom_thieu_dinh_duong`:**
    - `'Thap (<5%)'`: 66 nước (18.069 dòng)
    - `'Trung binh (5-<15%)'`: 53 nước (7.897 dòng)
    - `'Cao (>=15%)'`: 35 nước (3.095 dòng)
    - `'Khong ro'`: 43 nước (3.850 dòng = 36 lãnh thổ không khớp Food + 7 nước khớp nhưng thiếu `Undernourished`)

### 3.1. Các cột tạo mới cấp dòng trong `data/processed/du_lieu_sach.csv` (3 cột)

Ngoài 9 cột sạch của Bảng 1 và 25 cột sạch của Bảng 2, bảng tổng hợp bổ sung 3 cột dẫn xuất sau (tổng cộng 37 cột):

| Tên cột (gốc & chuẩn hóa) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Tình trạng lỗi (Missing, Outliers, Khóa ghép...) |
| :--- | :--- | :--- | :--- | :--- |
| *(Tạo mới)* -> `ty_le_tiem_du_lieu` | `float64` | Phần trăm dân số (%) / `[0,0; 100,0]` (thực tế: 0,00 – 100,00) | Tỷ lệ dân số đã tiêm đủ liều tính đến ngày `date`: `(people_fully_vaccinated / population) * 100`. | Tính vector hóa trong `LamSachCovid`; cắt trần về `[0,0; 100,0]` theo `ty_le_tiem_toi_thieu` / `ty_le_tiem_toi_da` để xử lý 221 dòng vượt 100% (Gibraltar, Malta). Missing: 0. |
| *(Tạo mới)* -> `thang` | `str` | Tháng lịch (`YYYY-MM`) / 16 tháng từ `'2020-12'` đến `'2022-03'` | Nhãn tháng trích xuất từ cột `date` phục vụ gom nhóm diễn biến bao phủ vắc xin theo tháng. | Sinh bằng `date.dt.to_period('M').astype(str)` theo tên cấu hình `cot_tao_moi.thang`. Missing: 0. |
| *(Tạo mới)* -> `nhom_thieu_dinh_duong` | `str` | Danh mục / 4 nhãn cấu hình trong `cau_hinh.yaml`: `'Thap (<5%)'`, `'Trung binh (5-<15%)'`, `'Cao (>=15%)'`, `'Khong ro'` | Phân tầng quốc gia theo mức độ thiếu dinh dưỡng nền (`< 5,0%`, `5,0% – <15,0%`, `>= 15,0%`, hoặc thiếu dữ liệu). | Gán bằng ngưỡng `nguong_dinh_duong_thap` (`5.0`) và `nguong_dinh_duong_cao` (`15.0`). Mọi dòng không khớp Food hoặc `Undernourished` là `NaN` đều nhận `'Khong ro'` (tách riêng khi tính tỷ số so sánh 2 nhóm cực đoan theo `loai_thieu_dinh_duong_null_khi_phan_nhom: true`). |

### 3.2. Các cột tổng hợp cấp quốc gia (đầu ra từ `BoPhanTichCovid`, xuất tại `ket_qua/bang/` và `ket_qua/tom_tat.json`)

Hai cột dưới đây **không nằm trong `data/processed/du_lieu_sach.csv`**, mà được tổng hợp theo từng quốc gia trong bước phân tích (197 dòng cho bảng tổng hợp đầy đủ; còn 154 quốc gia có dữ liệu `Undernourished` hợp lệ — gồm 66 nhóm thấp, 53 nhóm trung bình và 35 nhóm cao — khi loại nhóm `'Khong ro'` để tính chỉ số so sánh theo `cau_hinh.yaml`):

| Tên cột (dẫn xuất) | Kiểu dữ liệu (Python/Pandas) | Đơn vị tính / Miền giá trị hợp lệ | Mô tả ý nghĩa nghiệp vụ | Ghi chú xử lý / Giới hạn diễn giải |
| :--- | :--- | :--- | :--- | :--- |
| *(Tổng hợp cấp quốc gia)* -> `dat_moc_50pct` | `bool` | Nhị phân / `{True, False}` | Đánh dấu quốc gia có đạt mốc tối thiểu 50% dân số tiêm đủ liều vào cuối giai đoạn hay không (`max(ty_le_tiem_du_lieu) >= 50.0`). | Sinh trong `BoPhanTichCovid` theo tham số `moc_bao_phu_muc_tieu_pct` (`50.0`) trong `cau_hinh.yaml`. |
| *(Tổng hợp cấp quốc gia)* -> `ty_le_tu_vong_tren_100k` | `float64` | Ca tử vong / 100.000 dân / `>= 0` | Tỷ lệ tử vong COVID-19 tích lũy trên 100.000 dân trong giai đoạn quan sát: `(sum(New_deaths) / population) * 100000`. | Sinh trong `BoPhanTichCovid` theo `he_so_tu_vong_dan_so` (`100000`). Giới hạn dữ liệu cần diễn giải: do chuỗi ngày đứt quãng không đều giữa các quốc gia (17,87% bước nhảy `> 1` ngày), chỉ số này phản ánh tổng số tử vong trên các ngày có báo cáo vắc xin, không nội suy ngày thiếu. |