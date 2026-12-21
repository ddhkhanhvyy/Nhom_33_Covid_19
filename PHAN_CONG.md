# Phân công công việc — Nhóm 33

| MSSV | Họ và tên | Các mô-đun và lớp phụ trách | Số commit |
| :--- | :--- | :--- | :---: |
| `25280052` | Đặng Huỳnh Khánh Vy (`ddhkhanhvyy`) | Khởi tạo cấu trúc kho, khảo sát ban đầu (`notebooks/1.0-khao-sat-ban-dau.ipynb`), thiết kế UML & cấu hình (`cau_hinh.yaml`, `src/covid_19/cau_hinh.py` — `CauHinhDuAn`), hệ thống ngoại lệ & lớp trừu tượng (`src/covid_19/lop_co_so.py` — `LoiDuAn`, `LoiCauHinhError`, `LoiNapDuLieuError`, `ThieuCotError`, `DuLieuRongError`, `BoLamSachCoSo`), giao diện công khai & CLI (`src/covid_19/__init__.py`, `chay.py` — `QuyTrinhPhanTich`), kiểm thử `tests/test_nap.py`, chuẩn hóa `ruff`/sửa lỗi, `README.md`, `tai_lieu/BAO_CAO.pdf` và `tai_lieu/SLIDE.pdf`. | 43 *(21 nội dung + 22 merge)* |
| `25280078` | Trần Thị Thu Uyên (`uyentran2202`) | Khâu nạp dữ liệu (`src/covid_19/nap.py` — `NapCsv`, `nap_du_lieu`), khâu làm sạch dữ liệu (`src/covid_19/lam_sach.py` — `LamSachCovid`, `LamSachFood`, `lam_sach`, `thong_ke_lam_sach`), dữ liệu mẫu kiểm thử (`tests/du_lieu_mau/`), bộ kiểm thử `tests/test_lam_sach.py` và chốt `tai_lieu/tu_dien_du_lieu.md`. | 9 *(6 nội dung + 3 merge)* |
| `25280027` | Tôn Thất Thiện Minh (`Blevk`) | Khâu phân tích (`src/covid_19/phan_tich.py` — `BoPhanTichCovid`, `tong_hop`, `tra_loi_cau_hoi`), khâu trực quan hóa (`src/covid_19/bieu_do.py` — `BoVeBieuDo`, `ve_bieu_do`), bộ kiểm thử `tests/test_phan_tich.py` và `tests/test_bieu_do.py`. | 6 *(3 nội dung + 3 merge)* |

*Ghi chú: Số commit được đối chiếu trực tiếp từ lịch sử Git trên nhánh `main` tính đến commit `d900706` (tổng 58 commit: 30 commit nội dung + 28 commit merge PR/giải quyết xung đột; chưa tính commit dọn dẹp chốt nộp cuối cùng).*
