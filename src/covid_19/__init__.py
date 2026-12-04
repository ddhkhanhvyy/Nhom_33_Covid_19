"""Giao diện công khai của gói covid_19 gồm 6 hàm vỏ mỏng theo Mục 5.2."""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import (
    BoLamSachCoSo,
    DuLieuRongError,
    LoiDuAn,
    LoiNapDuLieuError,
    ThieuCotError,
)

__all__ = [
    "lam_sach",
    "nap_du_lieu",
    "thong_ke_lam_sach",
    "tong_hop",
    "tra_loi_cau_hoi",
    "ve_bieu_do",
]


class _BoThongKeMacDinh(BoLamSachCoSo):
    """Lớp con nội bộ tối giản để tái sử dụng thong_ke_lam_sach của BoLamSachCoSo."""

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bản sao dữ liệu đầu vào."""
        self.kiem_tra_du_lieu_rong(df)
        return df.copy()


def _nap_lop_tu_goi(ten_module: str, ten_lop: str) -> Any:
    """Nạp động một lớp từ mô-đun con trong gói covid_19."""
    try:
        module = importlib.import_module(ten_module, package=__name__)
        return getattr(module, ten_lop)
    except (ImportError, AttributeError) as exc:
        raise LoiDuAn(
            f"Khong the nap lop '{ten_lop}' tu mo-dun '{ten_module}': {exc}"
        ) from exc


def _tai_cau_hinh_mac_dinh() -> CauHinhDuAn:
    """Đọc đối tượng CauHinhDuAn từ cau_hinh.yaml tại thư mục gốc dự án."""
    duong_dan = Path("cau_hinh.yaml")
    if not duong_dan.is_file():
        duong_dan = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"
    return CauHinhDuAn.tu_tep_yaml(duong_dan)


def _kiem_tra_bang_rong(df: pd.DataFrame) -> None:
    """Kiểm tra nhanh bảng dữ liệu đầu vào có rỗng hoặc toàn NaN hay không."""
    if df is None or df.empty or bool(df.isna().all().all()):
        raise DuLieuRongError("Bang du lieu dau vao rong hoac toan bo gia tri la NaN.")


def _chon_cot_bat_buoc(
    cot_hien_co: list[str],
    cau_hinh: CauHinhDuAn,
) -> list[str]:
    """Chọn danh sách cột bắt buộc (COVID hoặc Food) dựa theo độ trùng khớp tên cột."""
    nhom_cot = cau_hinh.du_lieu_goc["cot_va_khoa_ghep"]
    cot_covid = nhom_cot["cot_bat_buoc_covid"]
    cot_food = nhom_cot["cot_bat_buoc_food"]

    tap_hien_co = set(cot_hien_co)
    so_giao_covid = len(tap_hien_co & set(cot_covid))
    so_giao_food = len(tap_hien_co & set(cot_food))

    if so_giao_food > so_giao_covid:
        return list(cot_food)
    return list(cot_covid)


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nạp một tệp dữ liệu nguồn CSV thành DataFrame mà không ghi tệp phụ.

    Tham số:
        duong_dan: Đường dẫn tới tệp dữ liệu nguồn cần đọc.

    Trả về:
        Bảng dữ liệu thô đọc từ tệp nguồn sau khi chuẩn hóa tên cột.

    Ngoại lệ:
        LoiNapDuLieuError: Khi tệp không tồn tại hoặc không đọc được.
        ThieuCotError: Khi tệp thiếu cột bắt buộc theo cấu hình.
        LoiDuAn: Khi mô-đun nap chưa được tích hợp.
    """
    if not isinstance(duong_dan, (str, Path)) or not str(duong_dan).strip():
        raise LoiNapDuLieuError("Duong dan tep du lieu phai la chuoi hoac Path hop le.")

    path = Path(duong_dan)
    if not path.is_file():
        raise LoiNapDuLieuError(f"Khong tim thay tep du lieu tai '{path}'.")

    cau_hinh = _tai_cau_hinh_mac_dinh()
    lop_nap = _nap_lop_tu_goi(".nap", "NapCsv")
    ma_hoa = cau_hinh.du_lieu_goc["doc_du_lieu"]["ma_hoa"]

    try:
        df_tieu_de = pd.read_csv(path, nrows=0, encoding=ma_hoa)
    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError,
        OSError,
    ) as exc:
        raise LoiNapDuLieuError(
            f"Khong the doc tieu de tep CSV tai '{path}': {exc}"
        ) from exc

    cot_tieu_de = lop_nap.chuan_hoa_ten_cot(list(df_tieu_de.columns))
    cot_bat_buoc = _chon_cot_bat_buoc(cot_tieu_de, cau_hinh)

    return lop_nap(
        duong_dan=path,
        cot_bat_buoc=cot_bat_buoc,
        ma_hoa=ma_hoa,
    ).nap()


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Đếm số lượng khuyết tật theo 4 nhóm giữa bảng trước và sau làm sạch.

    Tham số:
        truoc: Bảng dữ liệu thô trước khi làm sạch.
        sau: Bảng dữ liệu sau khi làm sạch.

    Trả về:
        Từ điển gồm đúng 4 khóa kiểu int: 'gia_tri_thieu', 'ban_ghi_trung',
        'kieu_sai' và 'danh_muc_chuan_hoa'.

    Ngoại lệ:
        DuLieuRongError: Khi bảng truoc rỗng/toàn NaN hoặc bảng sau là None.
    """
    cau_hinh = _tai_cau_hinh_mac_dinh()
    return _BoThongKeMacDinh(cau_hinh).thong_ke_lam_sach(truoc, sau)


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch bảng dữ liệu trên bản sao mà không thay đổi bảng gốc và không ghi tệp.

    Tham số:
        df: Bảng dữ liệu thô (nguồn COVID, nguồn Food hoặc bảng đã ghép).

    Trả về:
        Bảng dữ liệu mới đã được làm sạch theo quy tắc trong cau_hinh.yaml.

    Ngoại lệ:
        DuLieuRongError: Khi bảng dữ liệu rỗng hoặc toàn bộ giá trị là NaN.
        ThieuCotError: Khi bảng dữ liệu thiếu các cột bắt buộc.
        LoiDuAn: Khi mô-đun lam_sach chưa được tích hợp.
    """
    _kiem_tra_bang_rong(df)

    cau_hinh = _tai_cau_hinh_mac_dinh()
    nhom_cot = cau_hinh.du_lieu_goc["cot_va_khoa_ghep"]
    cot_covid = nhom_cot["cot_bat_buoc_covid"]
    cot_food = nhom_cot["cot_bat_buoc_food"]

    tap_cot = set(df.columns)
    giao_covid = tap_cot & set(cot_covid)
    giao_food = tap_cot & set(cot_food)

    if not giao_covid and not giao_food:
        raise ThieuCotError(
            "Bang du lieu khong khop voi bat ky cot bat buoc nao cua COVID hay Food."
        )

    chi_covid = not giao_food or (
        len(giao_covid) == len(cot_covid) and len(giao_food) < 2
    )
    chi_food = not giao_covid or (
        len(giao_food) == len(cot_food) and len(giao_covid) < 2
    )

    ban_sao = df.copy()
    if chi_covid:
        lop_covid = _nap_lop_tu_goi(".lam_sach", "LamSachCovid")
        return lop_covid(cau_hinh).lam_sach(ban_sao)

    if chi_food:
        lop_food = _nap_lop_tu_goi(".lam_sach", "LamSachFood")
        return lop_food(cau_hinh).lam_sach(ban_sao)

    lop_covid = _nap_lop_tu_goi(".lam_sach", "LamSachCovid")
    lop_food = _nap_lop_tu_goi(".lam_sach", "LamSachFood")
    ket_qua = lop_covid(cau_hinh).lam_sach(ban_sao)
    return lop_food(cau_hinh).lam_sach(ket_qua)


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tổng hợp số liệu theo các cột phân nhóm được chỉ định.

    Tham số:
        df: Bảng dữ liệu đã làm sạch.
        theo: Danh sách tên cột dùng để gom nhóm.

    Trả về:
        Bảng tổng hợp mới, mỗi dòng ứng với một nhóm kèm các chỉ số thống kê.

    Ngoại lệ:
        DuLieuRongError: Khi bảng dữ liệu rỗng.
        ThieuCotError: Khi có tên cột trong `theo` không tồn tại trong df.
        LoiDuAn: Khi mô-đun phan_tich chưa được tích hợp.
    """
    _kiem_tra_bang_rong(df)

    cau_hinh = _tai_cau_hinh_mac_dinh()
    lop_pt = _nap_lop_tu_goi(".phan_tich", "BoPhanTichCovid")
    return lop_pt(df, cau_hinh).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tính toán bộ chỉ số trả lời trực tiếp cho câu hỏi phân tích của dự án.

    Tham số:
        df: Bảng dữ liệu đã làm sạch.

    Trả về:
        Từ điển kết quả gồm từ 3 khóa trở lên trả lời câu hỏi nghiên cứu.

    Ngoại lệ:
        DuLieuRongError: Khi bảng dữ liệu rỗng.
        ThieuCotError: Khi bảng thiếu các cột cần thiết để tính chỉ số.
        LoiDuAn: Khi mô-đun phan_tich chưa được tích hợp.
    """
    _kiem_tra_bang_rong(df)

    cau_hinh = _tai_cau_hinh_mac_dinh()
    lop_pt = _nap_lop_tu_goi(".phan_tich", "BoPhanTichCovid")
    return lop_pt(df, cau_hinh).tra_loi_cau_hoi()


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Vẽ toàn bộ biểu đồ phân tích và lưu tệp PNG vào thư mục đầu ra.

    Tham số:
        df: Bảng dữ liệu đã làm sạch.
        thu_muc_ra: Đường dẫn thư mục đích để lưu các tệp hình ảnh PNG.

    Trả về:
        Danh sách đối tượng Path trỏ tới các tệp biểu đồ đã xuất.

    Ngoại lệ:
        DuLieuRongError: Khi bảng dữ liệu rỗng.
        LoiNapDuLieuError: Khi đường dẫn thư mục đầu ra không hợp lệ.
        LoiDuAn: Khi mô-đun bieu_do chưa được tích hợp.
    """
    _kiem_tra_bang_rong(df)
    if not isinstance(thu_muc_ra, (str, Path)) or not str(thu_muc_ra).strip():
        raise LoiNapDuLieuError("Thu muc dau ra phai la chuoi hoac Path hop le.")

    cau_hinh = _tai_cau_hinh_mac_dinh()
    lop_ve = _nap_lop_tu_goi(".bieu_do", "BoVeBieuDo")

    duong_dan_ra = Path(thu_muc_ra)
    duong_dan_ra.mkdir(parents=True, exist_ok=True)

    return [Path(p) for p in lop_ve(cau_hinh).ve_tat_ca(df, duong_dan_ra)]
