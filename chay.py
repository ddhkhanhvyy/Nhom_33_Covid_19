"""Điểm vào dòng lệnh (CLI) và lớp điều phối toàn bộ quy trình phân tích."""

from __future__ import annotations

import argparse
import json
import logging
import math
import platform
import random
import shutil
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# Bo sung thu muc src/ vao sys.path theo duong dan tuong doi de import goi covid_19
THU_MUC_GOC = Path(__file__).resolve().parent
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from covid_19.bieu_do import BoVeBieuDo
from covid_19.cau_hinh import CauHinhDuAn
from covid_19.lam_sach import LamSachCovid, LamSachFood
from covid_19.lop_co_so import (
    KHOA_THONG_KE,
    BoLamSachCoSo,
    DuLieuRongError,
    LoiDuAn,
    LoiNapDuLieuError,
)
from covid_19.nap import NapCsv
from covid_19.phan_tich import BoPhanTichCovid

logger = logging.getLogger("covid_19.chay")

CAC_GIAI_DOAN_HOP_LE: tuple[str, ...] = (
    "nap",
    "lam-sach",
    "phan-tich",
    "bieu-do",
    "tat-ca",
)


def _luu_csv(df: pd.DataFrame, duong_dan: Path) -> None:
    """Lưu bảng DataFrame ra tệp CSV chuẩn UTF-8 và bọc lỗi I/O thành LoiDuAn."""
    try:
        duong_dan.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(duong_dan, index=False, encoding="utf-8")
    except OSError as exc:
        raise LoiDuAn(f"Khong the ghi tep CSV tai '{duong_dan}': {exc}") from exc


def _chuyen_doi_json(gia_tri: Any) -> Any:
    """Chuyển đổi các kiểu mở rộng (Path, kiểu số NumPy) sang kiểu thuần Python cho JSON.

    Tham số:
        gia_tri: Đối tượng cần tuần tự hóa khi ghi tệp tom_tat.json.

    Trả về:
        Giá trị tương ứng có thể ghi bằng json.dump.

    Ngoại lệ:
        LoiDuAn: Khi không hỗ trợ tuần tự hóa kiểu dữ liệu đầu vào.
    """
    if isinstance(gia_tri, Path):
        return gia_tri.as_posix()
    if hasattr(gia_tri, "item"):
        gia_tri = gia_tri.item()
        if isinstance(gia_tri, float) and not math.isfinite(gia_tri):
            return None
        return gia_tri
    raise LoiDuAn(f"Khong the tuan tu hoa kieu {type(gia_tri).__name__} sang JSON.")


def _lam_sach_json(gia_tri: Any) -> Any:
    """Chuẩn hóa đệ quy các giá trị NaN/Inf, Path và số NumPy trước khi ghi JSON chặt."""
    if isinstance(gia_tri, Path):
        return gia_tri.as_posix()
    if hasattr(gia_tri, "item") and not isinstance(gia_tri, (bytes, bytearray)):
        gia_tri = gia_tri.item()
    if isinstance(gia_tri, float):
        return None if not math.isfinite(gia_tri) else gia_tri
    if isinstance(gia_tri, dict):
        return {str(k): _lam_sach_json(v) for k, v in gia_tri.items()}
    if isinstance(gia_tri, (list, tuple)):
        return [_lam_sach_json(v) for v in gia_tri]
    return gia_tri


def _dong_nhat_ky() -> None:
    """Đóng và gỡ toàn bộ handler trên root logger để giải phóng khóa tệp log."""
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        handler.flush()
        root_logger.removeHandler(handler)
        handler.close()


def thiet_lap_nhat_ky(duong_dan_log: Path) -> None:
    """Cấu hình ghi nhật ký toàn cục vào tệp ket_qua/nhat_ky.log.

    Tham số:
        duong_dan_log: Đường dẫn tương đối tới tệp nhật ký trong cấu hình.
    """
    duong_dan_log.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        handler.close()

    file_handler = logging.FileHandler(
        duong_dan_log,
        mode="w",
        encoding="utf-8",
    )
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)


def co_dinh_hat_giong(seed: int) -> None:
    """Cố định hạt giống ngẫu nhiên cho thư viện chuẩn và NumPy.

    Tham số:
        seed: Giá trị số nguyên seed đọc từ cau_hinh.yaml.
    """
    random.seed(seed)
    np.random.seed(seed)


class QuyTrinhPhanTich:
    """Lớp điều phối toàn bộ quy trình nạp, làm sạch, phân tích và vẽ biểu đồ."""

    def __init__(
        self,
        cau_hinh: CauHinhDuAn,
        cac_bo_nap: dict[str, NapCsv] | None = None,
        cac_bo_lam_sach: dict[str, BoLamSachCoSo] | None = None,
        bo_ve_bieu_do: BoVeBieuDo | None = None,
    ) -> None:
        """Khởi tạo quy trình điều phối theo quan hệ chứa (Composition).

        Tham số:
            cau_hinh: Đối tượng CauHinhDuAn đã kiểm tra hợp lệ.
            cac_bo_nap: Từ điển 2 bộ nạp tùy chọn (nếu None sẽ tự dựng khi chạy).
            cac_bo_lam_sach: Từ điển 2 bộ làm sạch tùy chọn (nếu None sẽ tự dựng khi chạy).
            bo_ve_bieu_do: Đối tượng vẽ biểu đồ tùy chọn (nếu None sẽ tự dựng khi chạy).
        """
        self._cau_hinh = cau_hinh
        self._cac_bo_nap: dict[str, NapCsv] = dict(cac_bo_nap) if cac_bo_nap else {}
        self._cac_bo_lam_sach: dict[str, BoLamSachCoSo] = (
            dict(cac_bo_lam_sach) if cac_bo_lam_sach else {}
        )
        self._bo_ve_bieu_do: BoVeBieuDo | None = bo_ve_bieu_do

        self._so_dong_tho: int = 0
        self._so_dong_sach: int = 0
        self._thong_ke_lam_sach: dict[str, int] = {k: 0 for k in KHOA_THONG_KE}
        self._danh_sach_bang: list[Path] = []
        self._danh_sach_hinh: list[Path] = []

    def __repr__(self) -> str:
        """Trả về chuỗi mô tả trạng thái đối tượng điều phối để ghi nhật ký.

        Trả về:
            Chuỗi chứa tên lớp, mã nhóm, seed và số bộ nạp/làm sạch đã nạp.
        """
        nhom = self._cau_hinh.du_lieu_goc["du_an"]["nhom"]
        return (
            f"{self.__class__.__name__}("
            f"nhom={nhom!r}, seed={self._cau_hinh.seed!r}, "
            f"so_bo_nap={len(self._cac_bo_nap)}, "
            f"so_bo_lam_sach={len(self._cac_bo_lam_sach)})"
        )

    def _dam_bao_bo_nap(self) -> dict[str, NapCsv]:
        """Khởi tạo 2 bộ nạp COVID và Food từ nap.py nếu chưa có."""
        if "covid" in self._cac_bo_nap and "food" in self._cac_bo_nap:
            return self._cac_bo_nap

        du_lieu = self._cau_hinh.du_lieu_goc
        duong_dan = du_lieu["duong_dan"]
        ma_hoa = du_lieu["doc_du_lieu"]["ma_hoa"]
        cot_va_khoa = du_lieu["cot_va_khoa_ghep"]

        if "covid" not in self._cac_bo_nap:
            bo_nap_covid = NapCsv(
                duong_dan=Path(duong_dan["tep_covid_tho"]),
                cot_bat_buoc=list(cot_va_khoa["cot_bat_buoc_covid"]),
                ma_hoa=ma_hoa,
            )
            self._cac_bo_nap["covid"] = bo_nap_covid
            logger.info("Khoi tao bo nap COVID: %r", bo_nap_covid)

        if "food" not in self._cac_bo_nap:
            bo_nap_food = NapCsv(
                duong_dan=Path(duong_dan["tep_food_tho"]),
                cot_bat_buoc=list(cot_va_khoa["cot_bat_buoc_food"]),
                ma_hoa=ma_hoa,
            )
            self._cac_bo_nap["food"] = bo_nap_food
            logger.info("Khoi tao bo nap Food: %r", bo_nap_food)

        return self._cac_bo_nap

    def _dam_bao_bo_lam_sach(self) -> dict[str, BoLamSachCoSo]:
        """Khởi tạo LamSachCovid và LamSachFood từ lam_sach.py nếu chưa có."""
        if "covid" in self._cac_bo_lam_sach and "food" in self._cac_bo_lam_sach:
            return self._cac_bo_lam_sach

        if "covid" not in self._cac_bo_lam_sach:
            bo_ls_covid = LamSachCovid(self._cau_hinh)
            self._cac_bo_lam_sach["covid"] = bo_ls_covid
            logger.info("Khoi tao bo lam sach COVID: %r", bo_ls_covid)

        if "food" not in self._cac_bo_lam_sach:
            bo_ls_food = LamSachFood(self._cau_hinh)
            self._cac_bo_lam_sach["food"] = bo_ls_food
            logger.info("Khoi tao bo lam sach Food: %r", bo_ls_food)

        return self._cac_bo_lam_sach

    def _dam_bao_bo_ve_bieu_do(self) -> BoVeBieuDo:
        """Khởi tạo BoVeBieuDo từ bieu_do.py nếu chưa có."""
        if self._bo_ve_bieu_do is None:
            self._bo_ve_bieu_do = BoVeBieuDo(self._cau_hinh)
            logger.info("Khoi tao bo ve bieu do: %r", self._bo_ve_bieu_do)
        return self._bo_ve_bieu_do

    def _doc_du_lieu_sach(self) -> pd.DataFrame:
        """Đọc bảng dữ liệu sạch từ đĩa khi chạy lẻ giai đoạn phan-tich hoặc bieu-do."""
        duong_dan_sach = self._cau_hinh.duong_dan_sach
        if not duong_dan_sach.is_file():
            raise LoiNapDuLieuError(
                f"Chua co tep du lieu sach tai '{duong_dan_sach}'. "
                "Hay chay giai doan lam-sach truoc."
            )

        du_lieu = self._cau_hinh.du_lieu_goc
        ma_hoa = du_lieu["doc_du_lieu"]["ma_hoa"]
        cot_ngay = du_lieu["cot_va_khoa_ghep"]["cot_nghiep_vu"].get("ngay", "date")

        try:
            df_sach = pd.read_csv(duong_dan_sach, encoding=ma_hoa)
        except (
            OSError,
            LookupError,
            UnicodeDecodeError,
            pd.errors.EmptyDataError,
            pd.errors.ParserError,
        ) as exc:
            raise LoiNapDuLieuError(
                f"Loi khi doc tep du lieu sach '{duong_dan_sach}': {exc}"
            ) from exc

        if cot_ngay in df_sach.columns:
            df_sach[cot_ngay] = pd.to_datetime(df_sach[cot_ngay], errors="coerce")

        logger.info(
            "Da doc du lieu sach tu '%s': %d dong, %d cot.",
            duong_dan_sach,
            len(df_sach),
            len(df_sach.columns),
        )
        return df_sach

    def chay_nap(self) -> dict[str, pd.DataFrame]:
        """Chạy giai đoạn nạp hai nguồn dữ liệu thô COVID và Food.

        Trả về:
            Từ điển chứa hai bảng dữ liệu thô với khóa 'covid' và 'food'.

        Ngoại lệ:
            LoiNapDuLieuError: Khi không tìm thấy hoặc không đọc được tệp nguồn.
            ThieuCotError: Khi tệp nguồn thiếu cột bắt buộc trong cấu hình.
        """
        logger.info("Bat dau giai doan nap du lieu tho.")
        cac_bo_nap = self._dam_bao_bo_nap()

        df_covid = cac_bo_nap["covid"].nap()
        df_food = cac_bo_nap["food"].nap()

        self._so_dong_tho = len(df_covid) + len(df_food)
        logger.info(
            "Hoan tat nap du lieu: COVID=%d dong (%s), Food=%d dong (%s) | "
            "so_dong_vao=%d, so_dong_ra=%d, so_dong_bi_loai=0 (chi doc nguyen ban).",
            len(df_covid),
            cac_bo_nap["covid"].ten_nguon,
            len(df_food),
            cac_bo_nap["food"].ten_nguon,
            self._so_dong_tho,
            self._so_dong_tho,
        )
        return {"covid": df_covid, "food": df_food}

    def chay_lam_sach(
        self,
        du_lieu_tho: dict[str, pd.DataFrame] | None = None,
    ) -> pd.DataFrame:
        """Chạy giai đoạn làm sạch từng nguồn, hợp nhất và lưu bảng sạch.

        Tham số:
            du_lieu_tho: Từ điển dữ liệu thô tùy chọn; nếu None sẽ tự gọi chay_nap().

        Trả về:
            Bảng dữ liệu sau khi làm sạch và hợp nhất hai nguồn.

        Ngoại lệ:
            DuLieuRongError: Khi bảng dữ liệu đầu vào bị rỗng.
            ThieuCotError: Khi thiếu cột bắt buộc hoặc cột khóa ghép.
        """
        logger.info("Bat dau giai doan lam sach du lieu.")
        if du_lieu_tho is None:
            du_lieu_tho = self.chay_nap()
        elif not isinstance(du_lieu_tho, dict) or not {"covid", "food"}.issubset(
            du_lieu_tho
        ):
            raise LoiDuAn(
                "Tham so 'du_lieu_tho' phai la dict gom du hai khoa 'covid' va 'food'."
            )

        cac_bo_ls = self._dam_bao_bo_lam_sach()
        df_covid_tho = du_lieu_tho["covid"]
        df_food_tho = du_lieu_tho["food"]
        if df_covid_tho is None or df_food_tho is None:
            raise DuLieuRongError(
                "Bang du lieu tho 'covid' hoac 'food' khong duoc la None."
            )
        self._so_dong_tho = len(df_covid_tho) + len(df_food_tho)

        df_covid_sach = cac_bo_ls["covid"].lam_sach(df_covid_tho)
        df_food_sach = cac_bo_ls["food"].lam_sach(df_food_tho)

        cac_bo_ls["covid"].thong_ke_lam_sach(df_covid_tho, df_covid_sach)
        cac_bo_ls["food"].thong_ke_lam_sach(df_food_tho, df_food_sach)
        tk_covid = cac_bo_ls["covid"].thong_ke_gan_nhat
        tk_food = cac_bo_ls["food"].thong_ke_gan_nhat
        self._thong_ke_lam_sach = {
            k: int(tk_covid.get(k, 0)) + int(tk_food.get(k, 0)) for k in KHOA_THONG_KE
        }

        loai_covid = len(df_covid_tho) - len(df_covid_sach)
        loai_food = len(df_food_tho) - len(df_food_sach)
        logger.info(
            "Lam sach COVID: vao=%d, ra=%d, bi_loai=%d (khu trung/loc ngay/ngoai lai) | %r",
            len(df_covid_tho),
            len(df_covid_sach),
            loai_covid,
            cac_bo_ls["covid"],
        )
        logger.info(
            "Lam sach Food: vao=%d, ra=%d, bi_loai=%d (khu trung lap) | %r",
            len(df_food_tho),
            len(df_food_sach),
            loai_food,
            cac_bo_ls["food"],
        )

        df_ghep = BoLamSachCoSo.hop_nhat_nguon(
            df_covid_sach, df_food_sach, self._cau_hinh
        )

        duong_dan = self._cau_hinh.du_lieu_goc["duong_dan"]
        tep_tam = Path(duong_dan["tep_da_hop_nhat_tam"])
        tep_sach = self._cau_hinh.duong_dan_sach

        _luu_csv(df_ghep, tep_sach)
        if tep_tam.resolve() != tep_sach.resolve():
            try:
                tep_tam.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(tep_sach, tep_tam)
            except OSError as exc:
                raise LoiDuAn(
                    f"Khong the luu ban sao trung gian tai '{tep_tam}': {exc}"
                ) from exc

        self._so_dong_sach = len(df_ghep)
        logger.info(
            "Hoan tat lam sach va luu '%s' (ban sao trung gian '%s'): "
            "so_dong_tho=%d (COVID=%d + Food=%d), so_dong_sach=%d, thong_ke=%s.",
            tep_sach,
            tep_tam,
            self._so_dong_tho,
            len(df_covid_tho),
            len(df_food_tho),
            self._so_dong_sach,
            self._thong_ke_lam_sach,
        )
        return df_ghep

    def chay_phan_tich(
        self,
        df_sach: pd.DataFrame | None = None,
    ) -> dict[str, object]:
        """Chạy giai đoạn tổng hợp bảng kết quả CSV và trả lời câu hỏi phân tích.

        Tham số:
            df_sach: Bảng dữ liệu sạch tùy chọn; nếu None sẽ đọc từ duong_dan_sach.

        Trả về:
            Từ điển kết quả trả lời câu hỏi phân tích (từ 3 khóa trở lên).

        Ngoại lệ:
            LoiNapDuLieuError: Khi chạy lẻ mà chưa có tệp dữ liệu sạch.
            ThieuCotError: Khi bảng dữ liệu sạch thiếu cột cần phân tích.
        """
        logger.info("Bat dau giai doan phan tich du lieu.")
        if df_sach is None:
            df_sach = self._doc_du_lieu_sach()

        bo_pt = BoPhanTichCovid(df_sach, self._cau_hinh)
        logger.info(
            "Khoi tao phan tich: %r | so_dong=%d | so_quoc_gia=%d.",
            bo_pt,
            len(bo_pt),
            bo_pt.so_quoc_gia,
        )

        du_lieu = self._cau_hinh.du_lieu_goc
        duong_dan = du_lieu["duong_dan"]
        thu_muc_bang = Path(duong_dan["thu_muc_bang"])

        cot_nhom = du_lieu["cot_va_khoa_ghep"]["cot_tao_moi"]["nhom_thieu_dinh_duong"]
        bang_1 = Path(
            duong_dan.get(
                "tep_bang_tong_hop_nhom",
                thu_muc_bang / "b1_tong_hop_theo_nhom_dinh_duong.csv",
            )
        )
        bang_2 = Path(
            duong_dan.get(
                "tep_bang_ton_thuong_kep",
                thu_muc_bang / "b2_nhom_ton_thuong_kep.csv",
            )
        )

        df_bang_1 = bo_pt.tong_hop([cot_nhom])
        df_bang_2 = bo_pt.xac_dinh_nhom_ton_thuong_kep()
        _luu_csv(df_bang_1, bang_1)
        _luu_csv(df_bang_2, bang_2)
        self._danh_sach_bang = [bang_1, bang_2]

        ket_qua = bo_pt.tra_loi_cau_hoi()
        logger.info(
            "Hoan tat phan tich: so_dong_vao=%d, so_dong_ra_b1=%d, so_dong_ra_b2=%d, "
            "so_dong_bi_loai=0 (tong hop tu %d quoc gia); da luu %d bang CSV vao '%s'.",
            len(bo_pt),
            len(df_bang_1),
            len(df_bang_2),
            bo_pt.so_quoc_gia,
            len(self._danh_sach_bang),
            thu_muc_bang,
        )
        return ket_qua

    def chay_bieu_do(
        self,
        df_sach: pd.DataFrame | None = None,
    ) -> list[Path]:
        """Chạy giai đoạn vẽ và lưu các biểu đồ PNG vào thư mục đầu ra.

        Tham số:
            df_sach: Bảng dữ liệu sạch tùy chọn; nếu None sẽ đọc từ duong_dan_sach.

        Trả về:
            Danh sách đường dẫn các tệp hình PNG đã được xuất ra.

        Ngoại lệ:
            LoiNapDuLieuError: Khi chạy lẻ mà chưa có tệp dữ liệu sạch.
        """
        logger.info("Bat dau giai doan ve bieu do.")
        if df_sach is None:
            df_sach = self._doc_du_lieu_sach()

        thu_muc_hinh = Path(self._cau_hinh.du_lieu_goc["duong_dan"]["thu_muc_hinh"])
        thu_muc_hinh.mkdir(parents=True, exist_ok=True)

        bo_ve = self._dam_bao_bo_ve_bieu_do()
        danh_sach_hinh = bo_ve.ve_tat_ca(df_sach, thu_muc_hinh)
        self._danh_sach_hinh = [Path(p) for p in danh_sach_hinh]
        logger.info(
            "Hoan tat ve bieu do: so_dong_vao=%d, so_dong_ra=%d bieu do, "
            "so_dong_bi_loai=0 (xuat PNG vao '%s').",
            len(df_sach),
            len(self._danh_sach_hinh),
            thu_muc_hinh,
        )
        return list(self._danh_sach_hinh)

    def _ghi_tom_tat_json(
        self,
        ket_qua: dict[str, object],
        thoi_gian_chay_giay: float,
    ) -> Path:
        """Ghi tệp ket_qua/tom_tat.json đủ 13 khóa ngoài cùng theo Mục 5.4."""
        du_lieu = self._cau_hinh.du_lieu_goc
        du_an = du_lieu["du_an"]
        tep_tom_tat = Path(du_lieu["duong_dan"]["tep_tom_tat"])
        tep_tom_tat.parent.mkdir(parents=True, exist_ok=True)

        tom_tat: dict[str, Any] = {
            "nhom": du_an["nhom"],
            "thanh_vien": list(du_an["thanh_vien"]),
            "cau_hoi": du_an["cau_hoi"],
            "nguon_du_lieu": list(du_lieu["doc_du_lieu"]["nguon_du_lieu"]),
            "so_dong_tho": int(self._so_dong_tho),
            "so_dong_sach": int(self._so_dong_sach),
            "thong_ke_lam_sach": dict(self._thong_ke_lam_sach),
            "ket_qua": ket_qua,
            "hinh": [p.as_posix() for p in self._danh_sach_hinh],
            "bang": [p.as_posix() for p in self._danh_sach_bang],
            "seed": self._cau_hinh.seed,
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(thoi_gian_chay_giay, 2),
        }

        try:
            tep_tom_tat.parent.mkdir(parents=True, exist_ok=True)
            with tep_tom_tat.open("w", encoding="utf-8") as f:
                json.dump(
                    _lam_sach_json(tom_tat),
                    f,
                    ensure_ascii=False,
                    indent=2,
                    default=_chuyen_doi_json,
                    allow_nan=False,
                )
                f.write("\n")
        except OSError as exc:
            raise LoiDuAn(
                f"Khong the ghi tep tom tat JSON tai '{tep_tom_tat}': {exc}"
            ) from exc

        logger.info(
            "Da ghi tep tom tat JSON tai '%s' (thu muc ket qua: '%s').",
            tep_tom_tat,
            self._cau_hinh.duong_dan_ket_qua,
        )
        return tep_tom_tat

    def chay_tat_ca(
        self,
        bao_cao_giai_doan: Callable[[str], None] | None = None,
    ) -> dict[str, object]:
        """Chạy trọn bộ 4 giai đoạn theo thứ tự và xuất ket_qua/tom_tat.json.

        Tham số:
            bao_cao_giai_doan: Hàm gọi lại tùy chọn nhận tên giai đoạn sau mỗi bước
                hoàn tất (dùng cho tầng CLI in tiến độ, mặc định None không in stdout).

        Trả về:
            Từ điển kết quả trả lời câu hỏi phân tích.

        Ngoại lệ:
            LoiDuAn: Khi bất kỳ giai đoạn nào phát sinh lỗi dữ liệu, cấu hình hoặc I/O.
        """
        bat_dau = time.perf_counter()

        du_lieu_tho = self.chay_nap()
        if bao_cao_giai_doan is not None:
            bao_cao_giai_doan("nap")

        df_sach = self.chay_lam_sach(du_lieu_tho)
        if bao_cao_giai_doan is not None:
            bao_cao_giai_doan("lam-sach")

        ket_qua = self.chay_phan_tich(df_sach)
        if bao_cao_giai_doan is not None:
            bao_cao_giai_doan("phan-tich")

        self.chay_bieu_do(df_sach)
        if bao_cao_giai_doan is not None:
            bao_cao_giai_doan("bieu-do")

        thoi_gian = time.perf_counter() - bat_dau
        self._ghi_tom_tat_json(ket_qua, thoi_gian)
        logger.info("Hoan tat toan bo quy trinh trong %.2f giay.", thoi_gian)
        return ket_qua


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Tạo bộ phân tích tham số dòng lệnh cho điểm vào chay.py.

    Trả về:
        Đối tượng ArgumentParser nhận hai tham số --giai-doan và --cau-hinh.
    """
    parser = argparse.ArgumentParser(
        description="Chay quy trinh phan tich du lieu COVID-19 va an ninh luong thuc."
    )
    parser.add_argument(
        "--giai-doan",
        required=True,
        choices=CAC_GIAI_DOAN_HOP_LE,
        help="Giai doan can thuc thi trong quy trinh.",
    )
    parser.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
        help="Duong dan toi tep cau hinh YAML (mac dinh: cau_hinh.yaml).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Điểm vào chính điều phối thực thi CLI và xử lý mã thoát an toàn.

    Tham số:
        argv: Danh sách đối số dòng lệnh tùy chọn (mặc định lấy từ sys.argv).

    Trả về:
        Mã thoát 0 nếu chạy thành công, khác 0 nếu phát sinh lỗi.
    """
    parser = tao_bo_phan_tich_tham_so()
    args = parser.parse_args(argv)

    try:
        cau_hinh = CauHinhDuAn.tu_tep_yaml(Path(args.cau_hinh))
        cau_hinh.duong_dan_ket_qua.mkdir(parents=True, exist_ok=True)
        tep_log = Path(cau_hinh.du_lieu_goc["duong_dan"]["tep_nhat_ky"])
        thiet_lap_nhat_ky(tep_log)
        co_dinh_hat_giong(cau_hinh.seed)

        quy_trinh = QuyTrinhPhanTich(cau_hinh)
        logger.info(
            "Bat dau chay giai doan '%s' voi %r.",
            args.giai_doan,
            quy_trinh,
        )

        if args.giai_doan == "nap":
            quy_trinh.chay_nap()
            print("[xong] nap")
        elif args.giai_doan == "lam-sach":
            quy_trinh.chay_lam_sach()
            print("[xong] lam-sach")
        elif args.giai_doan == "phan-tich":
            quy_trinh.chay_phan_tich()
            print("[xong] phan-tich")
        elif args.giai_doan == "bieu-do":
            quy_trinh.chay_bieu_do()
            print("[xong] bieu-do")
        elif args.giai_doan == "tat-ca":
            quy_trinh.chay_tat_ca(bao_cao_giai_doan=lambda gd: print(f"[xong] {gd}"))
            print("[xong] tat-ca")

        return 0
    except LoiDuAn as loi:
        if logging.getLogger().handlers:
            logger.error("Loi nghiep vu o giai doan '%s': %s", args.giai_doan, loi)
        print(f"[loi] {loi}", file=sys.stderr)
        return 1
    except Exception as loi:
        if logging.getLogger().handlers:
            logger.exception("Loi he thong khong mong muon")
        print(f"[loi] Loi khong mong muon: {loi}", file=sys.stderr)
        return 1
    finally:
        _dong_nhat_ky()


if __name__ == "__main__":
    sys.exit(main())
