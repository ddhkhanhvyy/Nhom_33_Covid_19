# Phân tích mối tương quan giữa tỷ lệ bao phủ vắc xin COVID-19, tỷ lệ tử vong và thực trạng an ninh lương thực toàn cầu

## Cau hoi phan tich
Trong giai đoạn 12/2020 – 03/2022, tỷ lệ bao phủ tiêm đủ liều vắc xin COVID-19, khả năng đạt mốc 50% dân số tiêm đủ liều và tỷ lệ tử vong COVID-19 chênh lệch bao nhiêu lần giữa nhóm quốc gia có tỷ lệ thiếu dinh dưỡng cao (>= 15%) so với nhóm thấp (< 5%)?

## Nguon du lieu

| Nguồn | Tệp thô trong `data/raw/` | Mô tả & Phạm vi | Đường dẫn gốc & Giấy phép |
| :--- | :--- | :--- | :--- |
| **Nguồn 1 (COVID-19)** | `covid-vaccination-vs-death_ratio.csv` | Chuỗi thời gian tiêm chủng và tử vong mới theo quốc gia (`32.911` dòng x `10` cột, `12/2020–03/2022`). | Kaggle / Our World in Data *(https://www.kaggle.com/datasets/sinakaraji/covid-vaccination-vs-death/data)* - `CC0: Public Domain`. |
| **Nguồn 2 (Dinh dưỡng)** | `Food_Supply_Quantity_kg_Data.csv` | Mặt cắt ngang cơ cấu nguồn cung thực phẩm, béo phì và tỷ lệ thiếu dinh dưỡng (`170` quốc gia x `32` cột). | Kaggle / FAO *(https://www.kaggle.com/datasets/mariaren/covid19-healthy-diet-dataset)* — Giấy phép mở `CC BY-SA 3.0`. |

## Cach chay

<<<<<<< Updated upstream
Đặt 2 tệp dữ liệu thô ở mục *Nguon du lieu* vào thư mục `data/raw/`, sau đó chạy lần lượt các lệnh sau tại thư mục gốc kho mã (Windows PowerShell):
=======
### 1. Chuẩn bị dữ liệu thô

Hai tệp dữ liệu thô đã được đính kèm sẵn ở chế độ chỉ đọc trong thư mục `data/raw/` trên kho Git (nếu cần tải lại bản gốc, dùng các liên kết Kaggle ở mục *Nguon du lieu* và đặt nguyên bản vào đúng đường dẫn sau):

- `data/raw/covid-vaccination-vs-death_ratio.csv`
- `data/raw/Food_Supply_Quantity_kg_Data.csv`

### 2. Tạo môi trường ảo, cài thư viện và chạy toàn bộ quy trình

Chạy lần lượt các lệnh sau tại thư mục gốc kho mã (**Windows PowerShell**):
>>>>>>> Stashed changes

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

## Cau truc thu muc

```
Nhom_33_Covid_19/
<<<<<<< Updated upstream
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- .gitignore
|-- data/
|   |-- raw/
=======
|-- README.md                           # Mo ta du an (du 8 muc H2 bat buoc)
|-- PHAN_CONG.md                        # Bang phan cong va so commit tung thanh vien
|-- requirements.txt                    # Danh sach thu vien phu thuoc da ghim phien ban
|-- cau_hinh.yaml                       # Tap trung duong dan, nguong, anh xa va seed
|-- chay.py                             # Diem vao CLI duy nhat va lop dieu phoi QuyTrinhPhanTich
|-- .gitignore                          # Loai data/interim/, data/processed/, .venv/, __pycache__/, ket_qua/ (giu data/raw/)
|-- data/
|   |-- raw/                            # Du lieu goc, CHI DOC, theo doi tren kho Git, khong bao gio sua
>>>>>>> Stashed changes
|   |   |-- covid-vaccination-vs-death_ratio.csv
|   |   `-- Food_Supply_Quantity_kg_Data.csv
|   |-- external/
|   |-- interim/
|   `-- processed/
|-- src/
|   `-- covid_19/
|       |-- __init__.py
|       |-- cau_hinh.py
|       |-- lop_co_so.py
|       |-- nap.py
|       |-- lam_sach.py
|       |-- phan_tich.py
|       `-- bieu_do.py
|-- tests/
|   |-- du_lieu_mau/
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py
|-- notebooks/
<<<<<<< Updated upstream
|   `-- 1.0-khao-sat-ban-dau.ipynb
=======
|   `-- 1.0-khao-sat-ban-dau.ipynb      # Notebook EDA kham pha du lieu tho ban dau (theo doi tren kho Git)
>>>>>>> Stashed changes
|-- ket_qua/
|   |-- hinh/
|   |-- bang/
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```    

## Danh sach lop

| Tên lớp | Tệp chứa | Trách nhiệm trong một câu |
| :--- | :--- | :--- |
| `LoiDuAn` và 4 lớp con (`LoiCauHinhError`, `LoiNapDuLieuError`, `ThieuCotError`, `DuLieuRongError`) | `src/covid_19/lop_co_so.py` | Hệ thống ngoại lệ kế thừa `Exception` nhằm chuẩn hóa mọi lỗi nghiệp vụ để `chay.py` bắt gọn và `pytest.raises` kiểm chứng chính xác loại lỗi. |
| `BoLamSachCoSo` | `src/covid_19/lop_co_so.py` | Lớp trừu tượng (`abc.ABC`) định nghĩa giao diện làm sạch thống nhất, kiểm tra bảng rỗng, đếm thống kê làm sạch và hợp nhất hai nguồn dữ liệu. |
| `CauHinhDuAn` | `src/covid_19/cau_hinh.py` | Lớp quản lý cấu hình đọc, kiểm tra tính hợp lệ và cung cấp đường dẫn, ngưỡng, bảng ánh xạ cùng `seed` từ `cau_hinh.yaml` cho toàn bộ hệ thống. |
| `NapCsv` | `src/covid_19/nap.py` | Lớp nạp dữ liệu CSV kiểm tra tồn tại tệp, đọc bảng theo mã hóa chuẩn, chuẩn hóa tên cột và kiểm tra đủ các cột bắt buộc. |
| `LamSachCovid` | `src/covid_19/lam_sach.py` | Lớp con kế thừa `BoLamSachCoSo` xử lý bảng COVID-19: ép kiểu ngày, lọc khung thời gian, khử trùng, cắt ngoại lai và ánh xạ tên quốc gia. |
| `LamSachFood` | `src/covid_19/lam_sach.py` | Lớp con kế thừa `BoLamSachCoSo` xử lý bảng Food: đổi chuỗi ngưỡng `<2.5` sang số, bỏ cột trùng ngữ nghĩa và phân nhóm thiếu dinh dưỡng. |
| `BoPhanTichCovid` | `src/covid_19/phan_tich.py` | Lớp phân tích nghiệp vụ tính toán chỉ số vector hóa, tổng hợp theo nhóm dinh dưỡng, trả lời câu hỏi nghiên cứu và xác định nhóm tổn thương kép. |
| `BoVeBieuDo` | `src/covid_19/bieu_do.py` | Lớp trực quan hóa dựng và xuất các biểu đồ `.png` độ phân giải tối thiểu 150 dpi vào thư mục đầu ra mà không gọi `plt.show()`. |
| `QuyTrinhPhanTich` | `chay.py` | Lớp điều phối (quan hệ chứa Composition) ghép nối cấu hình, bộ nạp, bộ làm sạch, bộ phân tích và bộ vẽ biểu đồ để chạy từng giai đoạn CLI. |

### Sơ đồ lớp (UML)

```mermaid
classDiagram
direction TB

%% 1. He thong ngoai le rieng (lop_co_so.py)
class Exception {
  <<built-in>>
}
class LoiDuAn {
  +str thong_diep
}
class LoiCauHinhError
class LoiNapDuLieuError
class ThieuCotError
class DuLieuRongError

Exception <|-- LoiDuAn
LoiDuAn <|-- LoiCauHinhError
LoiDuAn <|-- LoiNapDuLieuError
LoiDuAn <|-- ThieuCotError
LoiDuAn <|-- DuLieuRongError

%% 2. Cau hinh du an (cau_hinh.py)
class CauHinhDuAn {
  +dict~str, Any~ du_lieu_goc
  +int seed
  +Path duong_dan_tho «property»
  +Path duong_dan_sach «property»
  +Path duong_dan_ket_qua «property»
  +dict~str, str~ anh_xa_quoc_gia «property»
  +tu_tep_yaml(duong_dan: Path)$ CauHinhDuAn
  +kiem_tra_hop_le() None
  +ˍˍreprˍˍ() str
}

%% 3. Nap du lieu CSV (nap.py)
class NapCsv {
  -Path _duong_dan
  -list~str~ _cot_bat_buoc
  +str ma_hoa
  +str ten_nguon «property»
  +Path duong_dan «property»
  +nap() DataFrame
  +kiem_tra_tep_ton_tai() None
  +kiem_tra_cot_bat_buoc(df: DataFrame) None
  +chuan_hoa_ten_cot(cot: list~str~)$ list~str~
  +ˍˍreprˍˍ() str
}

%% 4. Lop truu tuong va cac lop con lam sach (lop_co_so.py & lam_sach.py)
class BoLamSachCoSo {
  <<abstract>>
  #CauHinhDuAn _cau_hinh
  #dict~str, int~ _thong_ke_gan_nhat
  +dict~str, int~ thong_ke_gan_nhat «property»
  +lam_sach(df: DataFrame)* DataFrame
  +kiem_tra_du_lieu_rong(df: DataFrame) None
  +thong_ke_lam_sach(truoc: DataFrame, sau: DataFrame) dict~str, int~
  +hop_nhat_nguon(df_covid: DataFrame, df_food: DataFrame, cau_hinh: CauHinhDuAn)$ DataFrame
  +ˍˍreprˍˍ() str
}
class LamSachCovid {
  +lam_sach(df: DataFrame) DataFrame
}
class LamSachFood {
  +lam_sach(df: DataFrame) DataFrame
  +chuan_hoa_gia_tri_nguong(gia_tri: Any, thay_the: float)$ float
}

BoLamSachCoSo <|-- LamSachCovid
BoLamSachCoSo <|-- LamSachFood

%% 5. Phan tich va Ve bieu do (phan_tich.py, bieu_do.py)
class BoPhanTichCovid {
  -DataFrame _df
  -CauHinhDuAn _cau_hinh
  +int so_quoc_gia «property»
  +tong_hop(theo: list~str~) DataFrame
  +tra_loi_cau_hoi() dict~str, object~
  +xac_dinh_nhom_ton_thuong_kep() DataFrame
  +ˍˍlenˍˍ() int
  +ˍˍreprˍˍ() str
}
class BoVeBieuDo {
  -CauHinhDuAn _cau_hinh
  +ve_tat_ca(df: DataFrame, thu_muc_ra: Path) list~Path~
  +ve_so_sanh_bao_phu_vac_xin(df: DataFrame, thu_muc_ra: Path) Path
  +ve_dien_bien_theo_thang(df: DataFrame, thu_muc_ra: Path) Path
  +ve_tuong_quan_dinh_duong_tu_vong(df: DataFrame, thu_muc_ra: Path) Path
  +ˍˍreprˍˍ() str
}

%% 6. Lop dieu phoi pipeline (chay.py)
class QuyTrinhPhanTich {
  -CauHinhDuAn _cau_hinh
  -dict~str, NapCsv~ _cac_bo_nap
  -dict~str, BoLamSachCoSo~ _cac_bo_lam_sach
  -BoVeBieuDo or None _bo_ve_bieu_do
  +chay_nap() dict~str, DataFrame~
  +chay_lam_sach() DataFrame
  +chay_phan_tich() dict~str, object~
  +chay_bieu_do() list~Path~
  +chay_tat_ca() dict~str, object~
  +ˍˍreprˍˍ() str
}

%% Quan he giua cac lop
QuyTrinhPhanTich *-- CauHinhDuAn : chua
QuyTrinhPhanTich *-- NapCsv : chua 2 bo nap
QuyTrinhPhanTich *-- BoLamSachCoSo : chua 2 bo lam sach
QuyTrinhPhanTich *-- BoVeBieuDo : chua
QuyTrinhPhanTich ..> BoPhanTichCovid : khoi tao & dung
BoLamSachCoSo o-- CauHinhDuAn : dung cau hinh
BoPhanTichCovid o-- CauHinhDuAn : dung cau hinh
BoVeBieuDo o-- CauHinhDuAn : dung cau hinh
```

### Phân bổ các thành phần OOP và giao diện công khai:

- **Lớp trừu tượng (`abc.ABC`) & Đa hình:** `BoLamSachCoSo` định nghĩa `@abstractmethod def lam_sach(df)` và được 2 lớp con có nghiệp vụ khác hẳn nhau (`LamSachCovid`, `LamSachFood`) cài đè; hàm vỏ mỏng `lam_sach(df)` trong `src/covid_19/__init__.py` tự nhận diện lược đồ cột của `df` để điều phối gọi `LamSachCovid`, `LamSachFood` hoặc lần lượt cả hai trên bảng đã ghép.
- **Quan hệ chứa (Composition):** `QuyTrinhPhanTich` giữ và điều phối `CauHinhDuAn`, các đối tượng `NapCsv`, `BoLamSachCoSo` và `BoVeBieuDo` qua `__init__`; các lớp nghiệp vụ nhận dùng chung `CauHinhDuAn`.
- **`@property`:** Đặt cho các thuộc tính chỉ-đọc hoặc tính động (`CauHinhDuAn.duong_dan_tho`, `NapCsv.ten_nguon`, `BoLamSachCoSo.thong_ke_gan_nhat`, `BoPhanTichCovid.so_quoc_gia`), dùng trực tiếp khi ghi `ket_qua/nhat_ky.log` và dựng `ket_qua/tom_tat.json`.
- **`@classmethod` & `@staticmethod`:** `CauHinhDuAn.tu_tep_yaml()` là `@classmethod` tạo đối tượng cấu hình từ tệp YAML; `NapCsv.chuan_hoa_ten_cot()`, `BoLamSachCoSo.hop_nhat_nguon()` và `LamSachFood.chuan_hoa_gia_tri_nguong()` là `@staticmethod` tiện ích thuần túy, dễ gọi và kiểm thử độc lập.
- **Phương thức đặc biệt (`__repr__`, `__len__`):** `__repr__` dùng thật trong mọi dòng nhật ký `logging.info(f"{obj!r}")` để truy vết rõ trạng thái đối tượng; `BoPhanTichCovid.__len__()` trả về số bản ghi sạch phục vụ kiểm tra bảng rỗng, ghi log và kiểm chứng `assert len(...)` trong `pytest`.

## Quyet dinh lam sach du lieu

## Ket qua chinh

<<<<<<< Updated upstream
## Moi truong
=======
Toàn bộ con số dưới đây khớp chính xác với khóa `"ket_qua"` trong `ket_qua/tom_tat.json` và bảng tổng hợp `ket_qua/bang/b1_tong_hop_theo_nhom_dinh_duong.csv`, `ket_qua/bang/b2_nhom_ton_thuong_kep.csv` (trên tổng số `32.911` bản ghi sạch của `197` quốc gia/vùng lãnh thổ, `seed = 20262`):

### 1. So sánh trực tiếp hai nhóm cực đoan (trả lời câu hỏi phân tích)

| Chỉ số phân tích | Nhóm thiếu dinh dưỡng thấp (`< 5%`) | Nhóm thiếu dinh dưỡng cao (`>= 15%`) | Chênh lệch (Thấp / Cao) | Khóa tương ứng trong `tom_tat.json` |
| :--- | :---: | :---: | :---: | :--- |
| **Số quốc gia trong nhóm** | `66` | `35` | — | `so_quoc_gia_nhom_thap`, `so_quoc_gia_nhom_cao` |
| **Tỷ lệ bao phủ tiêm đủ liều TB (%)** | `64,86%` | `23,42%` | **`2,77` lần** | `ty_le_bao_phu_vac_xin_nhom_thap_pct`, `ty_le_bao_phu_vac_xin_nhom_cao_pct`, `chenh_lech_bao_phu_vac_xin_lan` |
| **Tỷ lệ quốc gia đạt mốc 50% tiêm đủ liều (%)** | `78,79%` *(52/66 nước)* | `14,29%` *(5/35 nước)* | **`5,52` lần** | `ty_le_dat_moc_50pct_nhom_thap_pct`, `ty_le_dat_moc_50pct_nhom_cao_pct`, `chenh_lech_dat_moc_50pct_lan` |
| **Tỷ lệ tử vong COVID-19 TB (ca / 100.000 dân)** | `87,70` | `8,95` | **`9,80` lần** | `ty_le_tu_vong_tren_100k_nhom_thap`, `ty_le_tu_vong_tren_100k_nhom_cao`, `chenh_lech_tu_vong_lan` |
| **Số quốc gia tổn thương kép** *(thiếu dinh dưỡng `>= 15%` và `< 50%` tiêm đủ liều)* | — | **`30`** *(chiếm `85,71%` nhóm cao)* | — | `so_quoc_gia_ton_thuong_kep` |

### 2. Tổng hợp đầy đủ theo 4 nhóm thiếu dinh dưỡng (`b1_tong_hop_theo_nhom_dinh_duong.csv`)

| Nhóm thiếu dinh dưỡng | Số quốc gia | Tiêm đủ liều TB (%) | Tiêm đủ liều trung vị (%) | Đạt mốc 50% (nước / %) | Tử vong / 100k dân TB | Tử vong / 100k dân trung vị | Tổng ca tử vong ghi nhận |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `Thap (<5%)` | `66` | `64,86%` | `69,66%` | `52` (`78,79%`) | `87,70` | `74,92` | `2.484.218` |
| `Trung binh (5-<15%)` | `53` | `44,30%` | `45,50%` | `24` (`45,28%`) | `37,46` | `13,87` | `763.958` |
| `Cao (>=15%)` | `35` | `23,42%` | `17,06%` | `5` (`14,29%`) | `8,95` | `0,54` | `41.369` |
| `Khong ro` | `43` | `53,77%` | `63,66%` | `26` (`60,47%`) | `18,74` | `5,37` | `5.460` |

### 3. Diễn giải kết quả và giới hạn dữ liệu

- **Khoảng cách tiếp cận vắc xin rất rõ rệt:** Nhóm quốc gia có an ninh lương thực tốt (`< 5%` thiếu dinh dưỡng) đạt tỷ lệ tiêm đủ liều trung bình `64,86%`, cao gấp **`2,77` lần** nhóm thiếu dinh dưỡng cao (`23,42%`). Xét khả năng đạt mốc mục tiêu `50%` dân số tiêm đủ liều, tỷ lệ ở nhóm thấp đạt `78,79%` (`52/66` nước), cao gấp **`5,52` lần** nhóm cao (`14,29%`, chỉ `5/35` nước).
- **Nhóm tổn thương kép tập trung dày đặc:** Có tới **`30/35`** quốc gia thuộc nhóm thiếu dinh dưỡng cao rơi vào tình trạng tổn thương kép (`b2_nhom_ton_thuong_kep.csv`), với mức bao phủ tiêm đủ liều thấp nhất ghi nhận tại `Chad` (`0,89%`), `Haiti` (`0,97%`) và `Yemen` (`1,31%`).
- **Nghịch lý tử vong ghi nhận & giới hạn diễn giải:** Tỷ lệ tử vong COVID-19 ghi nhận trung bình ở nhóm thiếu dinh dưỡng thấp (`87,70` ca / 100.000 dân) cao gấp **`9,80` lần** nhóm thiếu dinh dưỡng cao (`8,95` ca / 100.000 dân). Đây là con số thống kê mô tả trên dữ liệu báo cáo và **không hàm ý quan hệ nhân quả** rằng thiếu dinh dưỡng làm giảm tử vong: chênh lệch chịu ảnh hưởng mạnh từ các biến nhiễu ngoài dữ liệu như năng lực xét nghiệm và báo cáo ca tử vong hạn chế ở các nước thu nhập thấp, cấu trúc dân số trẻ hơn ở nhóm thiếu dinh dưỡng cao, cũng như tính không liên tục của chuỗi báo cáo ngày (`17,98%` bước nhảy `> 1` ngày; tổng ca tử vong chỉ cộng trên các ngày có báo cáo vắc xin).

### 4. Các tệp sản phẩm đầu ra (sinh vào `ket_qua/` khi chạy quy trình)

- **Tổng hợp & Nhật ký:** `ket_qua/tom_tat.json` (13 khóa chuẩn UTF-8), `ket_qua/nhat_ky.log`.
- **Bảng số liệu CSV:**
  - `ket_qua/bang/b1_tong_hop_theo_nhom_dinh_duong.csv` — Thống kê mô tả theo 4 nhóm thiếu dinh dưỡng.
  - `ket_qua/bang/b2_nhom_ton_thuong_kep.csv` — Danh sách `30` quốc gia tổn thương kép.
- **Biểu đồ PNG (150 dpi):**
  - `ket_qua/hinh/h1_so_sanh_bao_phu_vac_xin.png` — So sánh tỷ lệ tiêm đủ liều trung bình và tỷ lệ quốc gia đạt mốc `50%` giữa các nhóm.
  - `ket_qua/hinh/h2_dien_bien_theo_thang.png` — Diễn biến tỷ lệ bao phủ tiêm đủ liều theo từng tháng (`2020-12` đến `2022-03`).
  - `ket_qua/hinh/h3_tuong_quan_dinh_duong_tu_vong.png` — Phân tán giữa tỷ lệ thiếu dinh dưỡng (%) và tỷ lệ tử vong COVID-19 (ca / 100.000 dân).
  - `ket_qua/hinh/h4_nhom_ton_thuong_kep.png` — Top `15` quốc gia tổn thương kép có tỷ lệ tiêm đủ liều thấp nhất.

*(Lưu ý: Thư mục `ket_qua/` được loại khỏi kho Git theo `.gitignore` và sẽ được tạo mới đầy đủ sau khi chạy `python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml`.)*

## Moi truong

- **Phiên bản Python:** `Python 3.14.2` *(khớp khóa `"phien_ban_python": "3.14.2"` trong `ket_qua/tom_tat.json`)*
- **Hệ điều hành đã chạy thử:** `Windows 11` (64-bit, kiến trúc `AMD64`, phiên bản `Windows-11-10.0.26300-SP0`), chạy thử trên `Windows PowerShell`
- **Các thư viện cốt lõi đã kiểm thử:** `pandas==3.1.2`, `numpy==2.5.5`, `matplotlib==3.11.2`, `PyYAML==6.0.4`, `pytest==9.2.0`
- **Tính tái lập & hiệu năng:** Hạt giống cố định `seed = 20262` trong [cau_hinh.yaml](cau_hinh.yaml); chạy toàn bộ quy trình `python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml` hoàn tất offline trong khoảng `~1,6 – 2,0` giây (mã thoát `0`, đáp ứng yêu cầu `< 5` phút); bộ kiểm thử `pytest -q` đi qua `99/99` ca kiểm thử offline.
>>>>>>> Stashed changes
