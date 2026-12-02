# Phân tích mối tương quan giữa tỷ lệ bao phủ vắc xin COVID-19, tỷ lệ tử vong và thực trạng an ninh lương thực toàn cầu

## Cau hoi phan tich
Trong giai đoạn 12/2020 – 03/2022, tỷ lệ bao phủ tiêm đủ liều vắc xin COVID-19, khả năng đạt mốc 50% dân số tiêm đủ liều và tỷ lệ tử vong COVID-19 chênh lệch bao nhiêu lần giữa nhóm quốc gia có tỷ lệ thiếu dinh dưỡng cao (>= 15%) so với nhóm thấp (< 5%)?

## Nguon du lieu

| Nguồn | Tệp thô trong `data/raw/` | Mô tả & Phạm vi | Đường dẫn gốc & Giấy phép |
| :--- | :--- | :--- | :--- |
| **Nguồn 1 (COVID-19)** | `covid-vaccination-vs-death_ratio.csv` | Chuỗi thời gian tiêm chủng và tử vong mới theo quốc gia (`32.911` dòng x `10` cột, `12/2020–03/2022`). | Kaggle / Our World in Data *(https://www.kaggle.com/datasets/sinakaraji/covid-vaccination-vs-death/data)* - `CC0: Public Domain`. |
| **Nguồn 2 (Dinh dưỡng)** | `Food_Supply_Quantity_kg_Data.csv` | Mặt cắt ngang cơ cấu nguồn cung thực phẩm, béo phì và tỷ lệ thiếu dinh dưỡng (`170` quốc gia x `32` cột). | Kaggle / FAO *(https://www.kaggle.com/datasets/mariaren/covid19-healthy-diet-dataset)* — Giấy phép mở `CC BY-SA 3.0`. |

## Cach chay

Đặt 2 tệp dữ liệu thô ở mục *Nguon du lieu* vào thư mục `data/raw/`, sau đó chạy lần lượt các lệnh sau tại thư mục gốc kho mã (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

## Cau truc thu muc

```
Nhom_33_Covid_19/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py
|-- .gitignore
|-- data/
|   |-- raw/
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
|   `-- 1.0-khao-sat-ban-dau.ipynb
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
  -BoVeBieuDo _bo_ve_bieu_do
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

## Moi truong