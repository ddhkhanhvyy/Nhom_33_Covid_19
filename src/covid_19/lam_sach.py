"""Lớp và hàm làm sạch dữ liệu COVID-19 và nguồn cung thực phẩm."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import BoLamSachCoSo, ThieuCotError

logger = logging.getLogger(__name__)

TEP_CAU_HINH = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"


def _kiem_tra_cot(df: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
    """Phát ThieuCotError nếu df thiếu một trong các cột bắt buộc."""
    cot_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
    if cot_thieu:
        raise ThieuCotError(f"Bang du lieu thieu cot bat buoc: {cot_thieu}.")


def _chuan_hoa_quoc_gia(cot: pd.Series, quy_tac: dict) -> pd.Series:
    """Xóa ký tự nhiễu, khoảng trắng thừa rồi ánh xạ tên quốc gia; ô thiếu giữ nguyên."""

    def chuan_hoa(ten: object) -> str:
        ten = str(ten)
        for ky_tu in quy_tac["ky_tu_nhieu_can_xoa"]:
            ten = ten.replace(ky_tu, "")
        ten = ten.strip()
        return quy_tac["anh_xa_ten_quoc_gia"].get(ten, ten)

    return cot.map(chuan_hoa, na_action="ignore")


class LamSachCovid(BoLamSachCoSo):
    """Lớp làm sạch bảng tiêm chủng và tử vong COVID-19."""

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch bảng COVID-19 trên bản sao.

        Tham số:
            df: Bảng Covid-19 thô.

        Trả về:
            Bảng mới đã ép kiểu ngày, lọc kỳ, khử trùng, cắt ngoại lai,
            thêm cột tỷ lệ tiêm đủ liều và cột tháng.

        Ngoại lệ:
            DuLieuRongError: Khi bảng rỗng hoặc toàn NaN.
            ThieuCotError: Khi bảng thiếu một trong các cột bắt buộc.
        """
        self.kiem_tra_du_lieu_rong(df)
        du_lieu_goc = self._cau_hinh.du_lieu_goc
        ghep = du_lieu_goc["cot_va_khoa_ghep"]
        nguong = du_lieu_goc["lam_sach_covid"]
        cot = ghep["cot_nghiep_vu"]
        cot_moi = ghep["cot_tao_moi"]
        quoc_gia = ghep["khoa_trai_covid"]
        ngay, ma_iso, tu_vong = cot["ngay"], cot["ma_iso"], cot["tu_vong_moi"]
        ty_le_goc = cot["ty_le_1_mui_goc"]
        _kiem_tra_cot(df, ghep["cot_bat_buoc_covid"])

        sach = df.copy()
        sach = sach.drop(columns=ghep.get("cot_loai_bo_covid", []), errors="ignore")
        sach[quoc_gia] = _chuan_hoa_quoc_gia(sach[quoc_gia], du_lieu_goc["chuan_hoa_danh_muc"])
        sach[ma_iso] = sach[ma_iso].map(str.strip, na_action="ignore")

        sach[ngay] = pd.to_datetime(
            sach[ngay],
            format="ISO8601",
            errors="coerce",
        ).astype("datetime64[ns]")
        trong_ky = sach[ngay].between(
            pd.to_datetime(nguong["ngay_bat_dau"]), pd.to_datetime(nguong["ngay_ket_thuc"])
        )
        so_ngoai_ky = int((~trong_ky).sum())
        sach = sach[trong_ky]
        so_trong_ky = len(sach)
        sach = sach.drop_duplicates(subset=ghep["khoa_khu_trung_covid"]).reset_index(drop=True)
        so_trung = so_trong_ky - len(sach)

        san_tu_vong = nguong["new_deaths_toi_thieu"]
        so_am = int((sach[tu_vong] < san_tu_vong).sum())
        sach[tu_vong] = sach[tu_vong].clip(lower=san_tu_vong)

        san = nguong["ty_le_tiem_toi_thieu"]
        tran = nguong["ty_le_tiem_toi_da"]
        so_vuot_tran = int((sach[ty_le_goc] > tran).sum())
        sach[ty_le_goc] = sach[ty_le_goc].clip(san, tran)

        dan_so = sach[cot["dan_so"]].where(sach[cot["dan_so"]] > 0)
        ty_le = sach[cot["tiem_du_lieu"]] / dan_so * 100
        sach[cot_moi["ty_le_tiem_du_lieu"]] = ty_le.clip(san, tran)
        sach[cot_moi["thang"]] = sach[ngay].dt.to_period("M").astype(str)

        logger.info(
            "%r: vao %d dong, ra %d dong; loại %d dong ngoai ky hoac sai ngay %d dong trung;"
            "cat %d gia tri tu vong am, %d gia tri ty le vuot tran",
            self,
            len(df),
            len(sach),
            so_ngoai_ky,
            so_trung,
            so_am,
            so_vuot_tran,
        )
        return sach


class LamSachFood(BoLamSachCoSo):
    """Làm sạch bảng nguồn cung thực phẩm và nhóm thiếu dinh dưỡng."""

    @staticmethod
    def chuan_hoa_gia_tri_nguong(gia_tri: Any, thay_the: float) -> float:
        """Đổi một ô tỷ lệ về số thực.

        Tham số:
            gia_tri = Giá trị gốc, có thể là số, chuỗi số, chuỗi '<...' hoặc ô thiếu.
            thay_the = Số dùng thay cho chuỗi ngưỡng bắt đầu bằng '<'.

        Trả về:
            Số thực: NaN khi ô thiếu hoặc không đổi được.
        """
        if pd.isna(gia_tri):
            return float("nan")
        if isinstance(gia_tri, str) and gia_tri.strip().startswith("<"):
            return float(thay_the)
        return float(pd.to_numeric(gia_tri, errors="coerce"))

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch bảng Food (hoặc phần Food của bảng đã ghép) trên bản sao.

        Tham số:
            df: Bảng Food thô, hoặc bảng đã ghép có cột khóa của Covid.

        Trả về:
            Bảng mới đã đổi tỷ lệ thiếu dinh dưỡng sang số và thêm cột nhóm thiếu dinh dưỡng.

        Ngoại lệ:
            DuLieuRongError: Khi bảng rỗng hoặc toàn NaN.
            ThieuCotError: Khi thiếu cột bắt buộc.
        """
        self.kiem_tra_du_lieu_rong(df)
        du_lieu_goc = self._cau_hinh.du_lieu_goc
        nguong = du_lieu_goc["lam_sach_food"]
        ghep = du_lieu_goc["cot_va_khoa_ghep"]
        khoa_food = ghep["khoa_phai_food"]
        cot_thieu_dd = ghep["cot_nghiep_vu"]["thieu_dinh_duong"]

        la_bang_ghep = ghep["khoa_trai_covid"] in df.columns
        _kiem_tra_cot(
            df,
            [c for c in ghep["cot_bat_buoc_food"] if not (la_bang_ghep and c == khoa_food)],
        )
        sach = df.copy()
        sach = sach.drop(columns=ghep.get("cot_loai_bo_food", []), errors="ignore")
        so_trung = 0
        if not la_bang_ghep:
            sach[khoa_food] = _chuan_hoa_quoc_gia(
                sach[khoa_food], du_lieu_goc["chuan_hoa_danh_muc"]
            )
            sach = sach.drop_duplicates(subset=ghep["khoa_khu_trung_food"]).reset_index(drop=True)
            so_trung = len(df) - len(sach)

        thay_the = nguong["gia_tri_thay_the_nguong_thap"]
        ty_le = (
            sach[cot_thieu_dd]
            .map(lambda gia_tri: self.chuan_hoa_gia_tri_nguong(gia_tri, thay_the))
            .astype("float64")
        )
        sach[cot_thieu_dd] = ty_le

        nhan = nguong["nhan_nhom"]
        sach[ghep["cot_tao_moi"]["nhom_thieu_dinh_duong"]] = np.select(
            [
                ty_le.isna(),
                ty_le < nguong["nguong_dinh_duong_thap"],
                ty_le < nguong["nguong_dinh_duong_cao"],
            ],
            [nhan["khong_ro"], nhan["thap"], nhan["trung_binh"]],
            default=nhan["cao"],
        )

        logger.info(
            "%r: vao %d dong, ra %d dong; loai %d dong trung; %d o thieu dinh duong con trong",
            self,
            len(df),
            len(sach),
            so_trung,
            int(ty_le.isna().sum()),
        )
        return sach


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch bảng COVID, bảng Food hoặc bảng đã ghép, tự nhận diện theo cột.

    Tham số:
        df: Bảng cần làm sạch; không bị sửa.

    Trả về:
        Bảng mới đã làm sạch.

    Ngoại lệ:
        DuLieuRongError: Khi bảng là None, rỗng hoặc NaN.
        ThieuCotError: Khi thiếu cột bắt buộc.
        LoiCauHinhError: Khi không nạp được cau_hinh.yaml.
    """
    cau_hinh = CauHinhDuAn.tu_tep_yaml(TEP_CAU_HINH)
    ghep = cau_hinh.du_lieu_goc["cot_va_khoa_ghep"]
    cot = set() if df is None else set(df.columns)
    if ghep["khoa_trai_covid"] not in cot and ghep["cot_nghiep_vu"]["ngay"] not in cot:
        return LamSachFood(cau_hinh).lam_sach(df)
    ket_qua = LamSachCovid(cau_hinh).lam_sach(df)
    if ghep["cot_nghiep_vu"]["thieu_dinh_duong"] in ket_qua.columns:
        ket_qua = LamSachFood(cau_hinh).lam_sach(ket_qua)

    return ket_qua


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Đếm khuyết tật theo 4 nhóm giữa bảng trước và sau làm sạch.

    Tham số:
        truoc: Bảng trước làm sạch.
        sau: Bảng sau làm sạch.

    Trả về:
        Từ điển có đúng 4 khóa, mỗi giá trị là số nguyên.

    Ngoại lệ:
        DuLieuRongError: Khi bảng truoc rỗng hoặc bảng sau là None.
        LoiCauHinhError: Khi không nạp được cau_hinh.yaml.
    """
    cau_hinh = CauHinhDuAn.tu_tep_yaml(TEP_CAU_HINH)

    return LamSachCovid(cau_hinh).thong_ke_lam_sach(truoc, sau)
