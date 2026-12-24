# Phân tích mối tương quan giữa tỷ lệ bao phủ vắc xin COVID-19, tỷ lệ tử vong và thực trạng an ninh lương thực toàn cầu

*Đồ án cuối kỳ học phần MTH10605 — Python cho Khoa học Dữ liệu · Nhóm 33*

## Cau hoi phan tich

Trong giai đoạn 12/2020 – 03/2022, tỷ lệ bao phủ tiêm đủ liều vắc xin COVID-19, khả năng đạt mốc 50% dân số tiêm đủ liều và tỷ lệ tử vong COVID-19 chênh lệch bao nhiêu lần giữa nhóm quốc gia có tỷ lệ thiếu dinh dưỡng cao (>= 15%) so với nhóm thấp (< 5%)?

Bên cạnh 3 chỉ số so sánh cốt lõi trên, chương trình còn phân tích diễn biến bao phủ vắc xin theo từng tháng (`2020-12` đến `2022-03`) và nhận diện **nhóm quốc gia tổn thương kép** (thiếu dinh dưỡng `>= 15%` đồng thời chưa đạt mốc `50%` dân số tiêm đủ liều).

## Nguon du lieu

Dự án kết hợp **2 nguồn dữ liệu mở độc lập** (cùng đặt ở chế độ chỉ đọc trong `data/raw/`), tổng cộng `33.081` dòng thô (`so_dong_tho`) và hợp nhất theo khóa tên quốc gia (`country` ↔ `Country`) thành `32.911` dòng sạch (`so_dong_sach`) × `37` cột:

| Nguồn | Tệp thô trong `data/raw/` | Mô tả & Phạm vi | Đường dẫn gốc & Giấy phép |
| :--- | :--- | :--- | :--- |
| **Nguồn 1 (COVID-19)**<br>*(Ty le tu vong va do phu vaccine cua cac nuoc tren the gioi)* | `covid-vaccination-vs-death_ratio.csv` | Chuỗi thời gian tiêm chủng và ca tử vong mới theo ngày của `197` quốc gia/vùng lãnh thổ (`32.911` dòng × `10` cột, quan sát từ `2020-12-13` đến `2022-03-29`; biên kỳ cấu hình `2020-12-01` – `2022-03-31`). | [Kaggle / Our World in Data](https://www.kaggle.com/datasets/sinakaraji/covid-vaccination-vs-death/data) — `CC0: Public Domain` |
| **Nguồn 2 (Dinh dưỡng)**<br>*(Phan bo luong thuc cua cac nuoc tren the gioi)* | `Food_Supply_Quantity_kg_Data.csv` | Ảnh chụp mặt cắt ngang cơ cấu nguồn cung thực phẩm theo khối lượng, tỷ lệ béo phì và tỷ lệ thiếu dinh dưỡng nền của `170` quốc gia (`170` dòng × `32` cột). | [Kaggle / FAO](https://www.kaggle.com/datasets/mariaren/covid19-healthy-diet-dataset) — `CC BY-SA 3.0` |

- **Từ điển dữ liệu chi tiết:** Xem mô tả đầy đủ tên cột, kiểu dữ liệu, đơn vị tính và miền giá trị của từng bảng tại [tai_lieu/tu_dien_du_lieu.md](tai_lieu/tu_dien_du_lieu.md).
- **Quy tắc dữ liệu:** Thư mục `data/raw/` là **chỉ đọc** (không chỉnh sửa trực tiếp); dữ liệu chảy một chiều từ `data/raw/` → `data/interim/` → `data/processed/` → `ket_qua/`.

## Cach chay

### 1. Chuẩn bị dữ liệu thô

Hai tệp dữ liệu thô đã được đính kèm sẵn ở chế độ chỉ đọc trong thư mục `data/raw/` trên kho Git (nếu cần tải lại bản gốc, dùng các liên kết Kaggle ở mục *Nguon du lieu* và đặt nguyên bản vào đúng đường dẫn sau):

- `data/raw/covid-vaccination-vs-death_ratio.csv`
- `data/raw/Food_Supply_Quantity_kg_Data.csv`

### 2. Tạo môi trường ảo, cài thư viện và chạy toàn bộ quy trình

Chạy lần lượt các lệnh sau tại thư mục gốc kho mã (**Windows PowerShell**):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

*(Trên **Linux / macOS**, thay dòng kích hoạt môi trường ảo bằng `source .venv/bin/activate`.)*

Khi chạy thành công (mã thoát `0`, hoàn toàn offline sau khi đã có `data/raw/`), màn hình in đúng tiến độ từng giai đoạn:

```text
[xong] nap
[xong] lam-sach
[xong] phan-tich
[xong] bieu-do
[xong] tat-ca
```

Toàn bộ kết quả đầu ra được sinh tự động vào `data/interim/`, `data/processed/` và `ket_qua/` (bao gồm `ket_qua/tom_tat.json`, `ket_qua/nhat_ky.log`, 2 bảng CSV trong `ket_qua/bang/` và 4 biểu đồ PNG trong `ket_qua/hinh/`). Xóa sạch ba thư mục `data/interim/`, `data/processed/`, `ket_qua/` rồi chạy lại lệnh trên sẽ tái tạo đầy đủ toàn bộ kết quả giống hệt nhau.

### 3. Chạy từng giai đoạn riêng lẻ

Điểm vào duy nhất là [chay.py](chay.py) (tham số `--cau-hinh` mặc định là [cau_hinh.yaml](cau_hinh.yaml)):

```powershell
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

*(Các giai đoạn `phan-tich` và `bieu-do` khi chạy lẻ sẽ đọc tệp `data/processed/du_lieu_sach.csv` do giai đoạn `lam-sach` sinh ra.)*

### 4. Chạy bộ kiểm thử tự động

Bộ kiểm thử chạy hoàn toàn **offline**, không phụ thuộc thư mục `data/` (sử dụng dữ liệu mẫu gọn nhẹ trong `tests/du_lieu_mau/`):

```powershell
pytest -q
```

## Cau truc thu muc

```text
Nhom_33_Covid_19/
|-- README.md                           # Mo ta du an (du 8 muc H2 bat buoc)
|-- PHAN_CONG.md                        # Bang phan cong va so commit tung thanh vien
|-- requirements.txt                    # Danh sach thu vien phu thuoc da ghim phien ban
|-- cau_hinh.yaml                       # Tap trung duong dan, nguong, anh xa va seed
|-- chay.py                             # Diem vao CLI duy nhat va lop dieu phoi QuyTrinhPhanTich
|-- .gitignore                          # Loai data/interim/, data/processed/, .venv/, __pycache__/, ket_qua/ (giu data/raw/, data/external/)
|-- data/
|   |-- raw/                            # Du lieu goc, CHI DOC, theo doi tren kho Git, khong bao gio sua
|   |   |-- covid-vaccination-vs-death_ratio.csv
|   |   `-- Food_Supply_Quantity_kg_Data.csv
|   |-- external/                       # Bang tra cuu nguon ngoai (theo chuan cau truc)
|   |-- interim/                        # Du lieu trung gian sinh tu ma (du_lieu_hop_nhat.csv)
|   `-- processed/                      # Du lieu sach dung cho phan tich (du_lieu_sach.csv)
|-- src/
|   `-- covid_19/
|       |-- __init__.py                 # Xuat 6 ham vo mong cong khai theo Muc 5.2
|       |-- cau_hinh.py                 # Lop CauHinhDuAn doc va kiem tra cau_hinh.yaml
|       |-- lop_co_so.py                # He thong ngoai le LoiDuAn va lop truu tuong BoLamSachCoSo
|       |-- nap.py                      # Lop NapCsv va ham nap_du_lieu
|       |-- lam_sach.py                 # Lop LamSachCovid, LamSachFood va ham lam_sach, thong_ke_lam_sach
|       |-- phan_tich.py                # Lop BoPhanTichCovid va ham tong_hop, tra_loi_cau_hoi
|       `-- bieu_do.py                  # Lop BoVeBieuDo va ham ve_bieu_do
|-- tests/
|   |-- du_lieu_mau/                    # Tep mau nho (< 100 KB) cho kiem thu offline
|   |   |-- lam_sach_covid_mau.csv
|   |   `-- lam_sach_food_mau.csv
|   |-- test_nap.py                     # Kiem thu NapCsv va nap_du_lieu
|   |-- test_lam_sach.py                # Kiem thu LamSachCovid, LamSachFood, lam_sach, thong_ke_lam_sach
|   |-- test_phan_tich.py               # Kiem thu BoPhanTichCovid, tong_hop, tra_loi_cau_hoi
|   `-- test_bieu_do.py                 # Kiem thu BoVeBieuDo va ve_bieu_do
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb      # Notebook EDA kham pha du lieu tho ban dau (theo doi tren kho Git)
|-- ket_qua/
|   |-- hinh/                           # 4 bieu do PNG (>= 150 dpi)
|   |   |-- h1_so_sanh_bao_phu_vac_xin.png
|   |   |-- h2_dien_bien_theo_thang.png
|   |   |-- h3_tuong_quan_dinh_duong_tu_vong.png
|   |   `-- h4_nhom_ton_thuong_kep.png
|   |-- bang/                           # 2 bang tong hop CSV
|   |   |-- b1_tong_hop_theo_nhom_dinh_duong.csv
|   |   `-- b2_nhom_ton_thuong_kep.csv
|   |-- tom_tat.json                    # Tep tong hop 13 khoa ket qua chinh (UTF-8)
|   `-- nhat_ky.log                     # Nhat ky chi tiet lan chay gan nhat
`-- tai_lieu/
    |-- BAO_CAO.pdf                     # Bao cao tong ket do an
    |-- SLIDE.pdf                       # Tep trinh chieu bao ve
    `-- tu_dien_du_lieu.md              # Mo ta y nghia, don vi, mien gia tri tung cot
```

## Danh sach lop

| Tên lớp | Tệp chứa | Trách nhiệm trong một câu |
| :--- | :--- | :--- |
| `LoiDuAn` | [src/covid_19/lop_co_so.py](src/covid_19/lop_co_so.py) | Ngoại lệ gốc kế thừa `Exception` nhằm chuẩn hóa toàn bộ lỗi nghiệp vụ trong chương trình để `chay.py` bắt gọn mà không tràn truy vết. |
| `LoiCauHinhError` | [src/covid_19/lop_co_so.py](src/covid_19/lop_co_so.py) | Ngoại lệ con của `LoiDuAn` phát ra khi tệp `cau_hinh.yaml` bị thiếu, sai cú pháp, dùng đường dẫn tuyệt đối hoặc sai giá trị ngưỡng. |
| `LoiNapDuLieuError` | [src/covid_19/lop_co_so.py](src/covid_19/lop_co_so.py) | Ngoại lệ con của `LoiDuAn` phát ra khi không tìm thấy tệp nguồn, không đọc được CSV hoặc tên cột bị trùng sau chuẩn hóa. |
| `ThieuCotError` | [src/covid_19/lop_co_so.py](src/covid_19/lop_co_so.py) | Ngoại lệ con của `LoiDuAn` phát ra khi bảng dữ liệu thiếu cột bắt buộc, thiếu khóa ghép hoặc thiếu cột phân nhóm cần thiết. |
| `DuLieuRongError` | [src/covid_19/lop_co_so.py](src/covid_19/lop_co_so.py) | Ngoại lệ con của `LoiDuAn` phát ra khi bảng dữ liệu là `None`, rỗng hoặc chứa cột bắt buộc toàn giá trị thiếu (`NaN`). |
| `BoLamSachCoSo` | [src/covid_19/lop_co_so.py](src/covid_19/lop_co_so.py) | Lớp trừu tượng (`abc.ABC`) định nghĩa giao diện `lam_sach()`, kiểm tra bảng rỗng/cột toàn thiếu, đếm thống kê 4 nhóm khuyết tật và hợp nhất hai nguồn dữ liệu. |
| `CauHinhDuAn` | [src/covid_19/cau_hinh.py](src/covid_19/cau_hinh.py) | Lớp quản lý cấu hình đọc, kiểm tra tính hợp lệ và cung cấp đường dẫn tương đối, ngưỡng, bảng ánh xạ cùng `seed` từ `cau_hinh.yaml`. |
| `NapCsv` | [src/covid_19/nap.py](src/covid_19/nap.py) | Lớp nạp dữ liệu CSV kiểm tra tồn tại tệp, đọc bảng theo bảng mã cấu hình, chuẩn hóa khoảng trắng tên cột và kiểm tra đủ cột bắt buộc. |
| `LamSachCovid` | [src/covid_19/lam_sach.py](src/covid_19/lam_sach.py) | Lớp con kế thừa `BoLamSachCoSo` làm sạch bảng COVID-19: ép kiểu ngày ISO-8601, lọc kỳ, khử trùng, cắt ngoại lai, chuẩn hóa tên quốc gia và tạo cột `ty_le_tiem_du_lieu`, `thang`. |
| `LamSachFood` | [src/covid_19/lam_sach.py](src/covid_19/lam_sach.py) | Lớp con kế thừa `BoLamSachCoSo` làm sạch bảng Food: bỏ cột trùng ngữ nghĩa, xóa ký tự nhiễu tên quốc gia, đổi chuỗi ngưỡng `<2.5` sang số thực và phân nhóm `nhom_thieu_dinh_duong`. |
| `BoPhanTichCovid` | [src/covid_19/phan_tich.py](src/covid_19/phan_tich.py) | Lớp phân tích nghiệp vụ tính chỉ số cấp quốc gia bằng NumPy/pandas vector hóa, tổng hợp theo nhóm, xác định nhóm tổn thương kép và trả lời câu hỏi phân tích. |
| `BoVeBieuDo` | [src/covid_19/bieu_do.py](src/covid_19/bieu_do.py) | Lớp trực quan hóa dựng và xuất 4 biểu đồ `.png` độ phân giải tối thiểu `150 dpi` qua `FigureCanvasAgg` vào thư mục đầu ra mà không gọi `plt.show()`. |
| `QuyTrinhPhanTich` | [chay.py](chay.py) | Lớp điều phối (Composition) kết nối `CauHinhDuAn`, hai đối tượng `NapCsv`, hai đối tượng `BoLamSachCoSo`, `BoPhanTichCovid` và `BoVeBieuDo` để thực thi các giai đoạn CLI và ghi `ket_qua/tom_tat.json`. |

### Sơ đồ lớp (UML)

```mermaid
classDiagram
direction TB

%% 1. He thong ngoai le rieng (src/covid_19/lop_co_so.py)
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

%% 2. Cau hinh du an (src/covid_19/cau_hinh.py)
class CauHinhDuAn {
  +dict~str, Any~ du_lieu_goc
  +int seed
  +Path duong_dan_tho «property»
  +Path duong_dan_sach «property»
  +Path duong_dan_ket_qua «property»
  +dict~str, str~ anh_xa_quoc_gia «property»
  +tu_tep_yaml(duong_dan: str or Path)$ CauHinhDuAn
  +kiem_tra_hop_le() None
  +ˍˍreprˍˍ() str
}

%% 3. Nap du lieu CSV (src/covid_19/nap.py)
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
  +kiem_tra_cot_toan_thieu(df: DataFrame, cot_bat_buoc: list~str~) None
  +thong_ke_lam_sach(truoc: DataFrame, sau: DataFrame) dict~str, int~
  +hop_nhat_nguon(df_covid: DataFrame, df_food: DataFrame, cau_hinh: CauHinhDuAn)$ DataFrame
  +ˍˍreprˍˍ() str
}
class LamSachCovid {
  +lam_sach(df: DataFrame) DataFrame
}
class LamSachFood {
  +lam_sach(df: DataFrame) DataFrame
  +chuan_hoa_gia_tri_nguong(gia_tri: Any, thay_the: float, chuoi_nguong: str or None)$ float
}

BoLamSachCoSo <|-- LamSachCovid
BoLamSachCoSo <|-- LamSachFood

%% 5. Phan tich va Ve bieu do (phan_tich.py, bieu_do.py)
class BoPhanTichCovid {
  -DataFrame _df
  -CauHinhDuAn _cau_hinh
  +int so_quoc_gia «property»
  +tong_hop(theo: list~str~) DataFrame
  +xac_dinh_nhom_ton_thuong_kep() DataFrame
  +tra_loi_cau_hoi() dict~str, object~
  +ˍˍlenˍˍ() int
  +ˍˍreprˍˍ() str
}
class BoVeBieuDo {
  -CauHinhDuAn _cau_hinh
  +ve_so_sanh_bao_phu_vac_xin(df: DataFrame, thu_muc_ra: Path) Path
  +ve_dien_bien_theo_thang(df: DataFrame, thu_muc_ra: Path) Path
  +ve_tuong_quan_dinh_duong_tu_vong(df: DataFrame, thu_muc_ra: Path) Path
  +ve_nhom_ton_thuong_kep(df: DataFrame, thu_muc_ra: Path) Path
  +ve_tat_ca(df: DataFrame, thu_muc_ra: Path) list~Path~
  +ˍˍreprˍˍ() str
}

%% 6. Lop dieu phoi pipeline (chay.py)
class QuyTrinhPhanTich {
  -CauHinhDuAn _cau_hinh
  -dict~str, NapCsv~ _cac_bo_nap
  -dict~str, BoLamSachCoSo~ _cac_bo_lam_sach
  -BoVeBieuDo or None _bo_ve_bieu_do
  +chay_nap() dict~str, DataFrame~
  +chay_lam_sach(du_lieu_tho: dict or None) DataFrame
  +chay_phan_tich(df_sach: DataFrame or None) dict~str, object~
  +chay_bieu_do(df_sach: DataFrame or None) list~Path~
  +chay_tat_ca(bao_cao_giai_doan: Callable or None) dict~str, object~
  +ˍˍreprˍˍ() str
}

%% Quan he giua cac lop
QuyTrinhPhanTich *-- CauHinhDuAn : chua
QuyTrinhPhanTich *-- NapCsv : chua 2 bo nap
QuyTrinhPhanTich *-- BoLamSachCoSo : chua 2 bo lam sach
QuyTrinhPhanTich *-- BoVeBieuDo : chua
QuyTrinhPhanTich ..> BoPhanTichCovid : khoi tao & dung
BoVeBieuDo ..> BoPhanTichCovid : khoi tao & dung
BoLamSachCoSo o-- CauHinhDuAn : dung cau hinh
BoPhanTichCovid o-- CauHinhDuAn : dung cau hinh
BoVeBieuDo o-- CauHinhDuAn : dung cau hinh
```

### Phân bổ các thành phần OOP và giao diện công khai

- **Lớp trừu tượng (`abc.ABC`) & Đa hình:** `BoLamSachCoSo` định nghĩa `@abstractmethod def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame` và được 2 lớp con có quy trình xử lý riêng biệt (`LamSachCovid`, `LamSachFood`) cài đè; hàm vỏ mỏng `lam_sach(df)` tự nhận diện lược đồ cột đầu vào để điều phối đúng lớp con hoặc chạy lần lượt cả hai trên bảng đã ghép.
- **Quan hệ chứa (Composition):** `QuyTrinhPhanTich` nhận và quản lý `CauHinhDuAn`, các đối tượng `NapCsv`, `BoLamSachCoSo` và `BoVeBieuDo` qua `__init__`; các lớp nghiệp vụ `BoLamSachCoSo`, `BoPhanTichCovid`, `BoVeBieuDo` đều nhận dùng chung đối tượng `CauHinhDuAn` qua `__init__`.
- **`@property`:** Dùng cho các thuộc tính chỉ đọc hoặc tính động (`CauHinhDuAn.duong_dan_tho`, `duong_dan_sach`, `duong_dan_ket_qua`, `anh_xa_quoc_gia`; `NapCsv.ten_nguon`, `duong_dan`; `BoLamSachCoSo.thong_ke_gan_nhat`; `BoPhanTichCovid.so_quoc_gia`), phục vụ trực tiếp khi điều phối quy trình, ghi nhật ký và tổng hợp `tom_tat.json`.
- **`@classmethod` & `@staticmethod`:** `CauHinhDuAn.tu_tep_yaml()` là `@classmethod` khởi tạo và kiểm tra cấu hình từ YAML; `NapCsv.chuan_hoa_ten_cot()`, `BoLamSachCoSo.hop_nhat_nguon()` và `LamSachFood.chuan_hoa_gia_tri_nguong()` là `@staticmethod` tiện ích thuần túy, kiểm thử độc lập được.
- **Phương thức đặc biệt (`__repr__`, `__len__`):** `__repr__` cài đè trên toàn bộ các lớp nghiệp vụ để in trạng thái đối tượng vào mọi dòng nhật ký `logging`; `BoPhanTichCovid.__len__()` trả về số bản ghi sạch phục vụ ghi log và kiểm chứng `len(...)` trong `pytest`.
- **6 hàm vỏ mỏng công khai xuất tại [src/covid_19/\_\_init\_\_.py](src/covid_19/__init__.py):**
  - `nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame` ([nap.py](src/covid_19/nap.py))
  - `lam_sach(df: pd.DataFrame) -> pd.DataFrame` ([lam_sach.py](src/covid_19/lam_sach.py))
  - `thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]` ([lam_sach.py](src/covid_19/lam_sach.py))
  - `tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame` ([phan_tich.py](src/covid_19/phan_tich.py))
  - `tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]` ([phan_tich.py](src/covid_19/phan_tich.py))
  - `ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]` ([bieu_do.py](src/covid_19/bieu_do.py))

## Quyet dinh lam sach du lieu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
| :--- | :--- | :--- |
| **Giá trị thiếu (`gia_tri_thieu = 36` ô):** `0` ô ở bảng COVID; `36` ô ở bảng Food gồm `Undernourished` (`7` quốc gia), `Obesity` (`3` quốc gia) và 4 cột ảnh chụp COVID lỗi thời (`Confirmed`: `6`, `Deaths`: `6`, `Recovered`: `6`, `Active`: `8`). | Loại bỏ 6 cột rác/trùng ngữ nghĩa bên Food (`Confirmed`, `Deaths`, `Recovered`, `Active`, `Population`, `Unit (all except Population)`) và cột chỉ số thừa `Unnamed: 0` bên COVID theo `cau_hinh.yaml`; giữ nguyên `NaN` ở `Undernourished` và `Obesity`, đồng thời gán nhãn `'Khong ro'` cho `7` quốc gia thiếu `Undernourished` trong `LamSachFood`. | Không điền trung bình/trung vị toàn cầu vì thiếu dinh dưỡng mang đặc thù từng quốc gia — nội suy giả định sẽ xếp sai nhóm và làm méo chênh lệch giữa nhóm `<5%` và `>=15%`; nếu dùng `dropna()` xóa dòng sẽ làm mất dữ liệu tiêm chủng và tử vong COVID-19 của các quốc gia đó. |
| **Sai kiểu dữ liệu (`kieu_sai = 32.955` ô):** `32.911` ô cột `date` bên COVID lưu dạng chuỗi văn bản; `44` ô cột `Undernourished` bên Food lưu chuỗi ngưỡng `'<2.5'` làm cả cột mang kiểu chuỗi. | (1) Ép `date` sang `datetime64[ns]` chuẩn ISO-8601 (`errors="coerce"`), lọc trong biên kỳ `2020-12-01` – `2022-03-31` (`0` dòng lỗi ngày/ngoài kỳ bị loại) và tách cột `thang` (`YYYY-MM`); (2) Quy đổi `44` ô `'<2.5'` sang `2.4` (theo `gia_tri_thay_the_nguong_thap` trong `cau_hinh.yaml`) rồi ép `float64` trên `[0, 100]`. | Không ép kiểu ngày sẽ không lọc được biên kỳ và không gom nhóm chuỗi thời gian theo tháng chính xác; với `44` nước ghi `'<2.5'`, nếu ép số trực tiếp (`errors="coerce"`) sẽ biến cả `44` nước phát triển thành `NaN` làm mất phần lớn nhóm `<5%`, còn nếu gán `0.0` sẽ kéo lệch mạnh phân phối thực tế so với cận trên `2,5%` của FAO. |
| **Danh mục chưa chuẩn hóa (`danh_muc_chuan_hoa = 1.402` dòng):** Tên quốc gia lệch giữa hai nguồn (`The United Kingdom`: `442`, `Republic of Korea`: `397`, `Bolivia (Plurinational State of)`: `390`, `Viet Nam`: `172` — tổng `1.401` dòng COVID) và ký tự nhiễu `*` ở `Taiwan*` (`1` dòng Food). | Xóa ký tự nhiễu (`*`), cắt khoảng trắng thừa (`strip()`) và ánh xạ 4 cặp tên lệch sang chuẩn bảng Food theo khối `chuan_hoa_danh_muc` trong `cau_hinh.yaml` (`The United Kingdom` → `United Kingdom`, `Republic of Korea` → `Korea, South`, `Bolivia (Plurinational State of)` → `Bolivia`, `Viet Nam` → `Vietnam`). | Nâng tỷ lệ khớp giữa hai nguồn từ `157` nước (`28.186` dòng) lên `161` nước (`29.587` dòng, `89,90%`), cứu thêm `1.401` dòng quan trọng; nếu ghép trực tiếp không chuẩn hóa sẽ làm rơi mất toàn bộ thông tin dinh dưỡng của Anh, Hàn Quốc, Bolivia và Việt Nam vào nhóm không khớp. |
| **Bản ghi trùng (`ban_ghi_trung = 0` dòng):** Dữ liệu gốc hiện tại có `0` dòng trùng theo `(country, date)` trên COVID và `0` dòng trùng theo `Country` trên Food. | Vẫn áp dụng `drop_duplicates()` theo khóa cấu hình `khoa_khu_trung_covid` (`['country', 'date']`) và `khoa_khu_trung_food` (`['Country']`), kèm ràng buộc `validate="many_to_one"` khi ghép bảng. | Bảo đảm chương trình chạy đúng trên dữ liệu mới có bản ghi lặp; nếu bỏ qua khử trùng và kiểm tra `many_to_one`, chỉ một tên nước bị lặp ở bảng Food sẽ gây nổ dòng khi `merge` và nhân sai tổng ca tử vong. |
| **Ngoại lai phi logic & bẫy ngữ nghĩa (COVID-19):** `6` dòng `New_deaths < 0` (thấp nhất `-2.440` do hiệu chỉnh hồi cứu); `255` dòng `ratio > 100%` (tối đa `124,74%`); `221` dòng `ty_le_tiem_du_lieu > 100%` (tối đa `122,35%` tại Gibraltar, Malta); cột `ratio` là tỷ lệ tiêm ít nhất 1 mũi, không phải tiêm đủ liều; `Population` bên Food lệch tới `24,69%` so với `population` bên COVID. | Cắt cận dưới `New_deaths` về `0` (`clip(lower=0)`); tính mới cột `ty_le_tiem_du_lieu = people_fully_vaccinated / population * 100` (với `population > 0`) và cắt cả `ratio` lẫn `ty_le_tiem_du_lieu` về `[0.0, 100.0]` theo `cau_hinh.yaml`; loại bỏ `Population` bên Food để dùng một mẫu số dân số duy nhất. | Giữ `New_deaths` âm làm giảm giả tổng ca tử vong, còn xóa cả dòng âm làm đứt chuỗi tiêm chủng tích lũy ngày đó; giữ tỷ lệ `> 100%` kéo lệch trung bình nhóm; dùng nhầm `ratio` thay cho tiêm đủ liều sẽ trả lời sai câu hỏi phân tích; dùng hai cột dân số khác năm gây bất nhất mẫu số. |
| **Khóa không khớp khi hợp nhất nhiều nguồn:** `36` vùng lãnh thổ nhỏ chỉ có bên COVID (`3.324` dòng, chiếm `10,10%`) và `9` quốc gia chỉ có bên Food. | Thực hiện `LEFT JOIN` từ bảng COVID (trái) sang bảng Food (phải) trong `BoLamSachCoSo.hop_nhat_nguon` với `validate="many_to_one"`, xóa cột khóa trùng `Country`, điền nhãn `'Khong ro'` cho `nhom_thieu_dinh_duong` bị `NaN` và ghi rõ `3.324` dòng không khớp vào `ket_qua/nhat_ky.log`. | Bảo toàn đầy đủ `32.911` bản ghi (`197` quốc gia/vùng lãnh thổ) mà không bỏ dữ liệu im lặng, đồng thời tách nhóm `'Khong ro'` (`43` nước = `7` nước thiếu `Undernourished` + `36` lãnh thổ không khớp) khỏi phép so sánh hai nhóm cực đoan; nếu dùng `INNER JOIN` sẽ làm mất im lặng `10,10%` dữ liệu COVID-19. |

**Đối chiếu `thong_ke_lam_sach` (khớp 100% với `ket_qua/tom_tat.json` và `ket_qua/nhat_ky.log`):** `so_dong_tho = 33.081` (`32.911` COVID + `170` Food) → `so_dong_sach = 32.911` (`0` dòng bị loại ở bước làm sạch) · `gia_tri_thieu = 36` · `ban_ghi_trung = 0` · `kieu_sai = 32.955` · `danh_muc_chuan_hoa = 1.402`.

## Ket qua chinh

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
- **Tính tái lập & hiệu năng:** Hạt giống cố định `seed = 20262` trong [cau_hinh.yaml](cau_hinh.yaml); chạy toàn bộ quy trình `python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml` hoàn tất offline trong khoảng `~1,7 – 3,0` giây (mã thoát `0`, đáp ứng yêu cầu `< 5` phút); bộ kiểm thử `pytest -q` đi qua `99/99` ca kiểm thử offline.
