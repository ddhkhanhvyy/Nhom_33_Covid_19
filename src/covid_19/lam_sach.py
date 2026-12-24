"""Lớp và hàm làm sạch dữ liệu COVID-19 và nguồn cung thực phẩm."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import tai_cau_hinh_mac_dinh
from .lop_co_so import BoLamSachCoSo, DuLieuRongError, ThieuCotError

logger = logging.getLogger(__name__)


def _kiem_tra_cot(df: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
    """Phát ThieuCotError nếu df thiếu một trong các cột bắt buộc."""
    cot_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
    if cot_thieu:
        raise ThieuCotError(f"Bang du lieu thieu cot bat buoc: {cot_thieu}.")


def _chuan_hoa_quoc_gia(
    cot: pd.Series,
    ky_tu_nhieu: list[str],
    anh_xa: dict[str, str],
) -> pd.Series:
    """Xóa ký tự nhiễu, khoảng trắng thừa rồi ánh xạ tên quốc gia; ô thiếu giữ nguyên."""
    ket_qua = cot.astype(str).mask(cot.isna())
    for ky_tu in ky_tu_nhieu:
        if ky_tu:
            ket_qua = ket_qua.str.replace(str(ky_tu), "", regex=False)
    ket_qua = ket_qua.str.strip()
    if anh_xa:
        ket_qua = ket_qua.replace(anh_xa)
    return ket_qua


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
        self.kiem_tra_cot_toan_thieu(df, ghep["cot_bat_buoc_covid"])

        sach = df.copy()
        sach = sach.drop(columns=ghep.get("cot_loai_bo_covid", []), errors="ignore")
        sach[quoc_gia] = _chuan_hoa_quoc_gia(
            sach[quoc_gia],
            du_lieu_goc["chuan_hoa_danh_muc"]["ky_tu_nhieu_can_xoa"],
            self._cau_hinh.anh_xa_quoc_gia,
        )
        sach[ma_iso] = sach[ma_iso].astype(str).mask(sach[ma_iso].isna()).str.strip()

        sach[ngay] = pd.to_datetime(
            sach[ngay],
            format="ISO8601",
            errors="coerce",
        ).astype("datetime64[ns]")
        trong_ky = sach[ngay].between(
            pd.to_datetime(nguong["ngay_bat_dau"]),
            pd.to_datetime(nguong["ngay_ket_thuc"]),
        )
        so_ngoai_ky = int((~trong_ky).sum())
        sach = sach[trong_ky]
        so_trong_ky = len(sach)
        sach = sach.drop_duplicates(subset=ghep["khoa_khu_trung_covid"]).reset_index(
            drop=True
        )
        so_trung = so_trong_ky - len(sach)

        san_tu_vong = nguong["new_deaths_toi_thieu"]
        tu_vong_so = pd.to_numeric(sach[tu_vong], errors="coerce")
        so_am = int((tu_vong_so < san_tu_vong).sum())
        tu_vong_sach = tu_vong_so.clip(lower=san_tu_vong)
        sach[tu_vong] = (
            tu_vong_sach.astype("int64")
            if tu_vong_sach.notna().all() and bool((tu_vong_sach % 1 == 0).all())
            else tu_vong_sach
        )

        san = nguong["ty_le_tiem_toi_thieu"]
        tran = nguong["ty_le_tiem_toi_da"]
        ty_le_goc_so = pd.to_numeric(sach[ty_le_goc], errors="coerce")
        so_vuot_tran = int((ty_le_goc_so > tran).sum())
        sach[ty_le_goc] = ty_le_goc_so.clip(san, tran)

        dan_so_so = pd.to_numeric(sach[cot["dan_so"]], errors="coerce")
        sach[cot["dan_so"]] = dan_so_so
        tiem_du_so = pd.to_numeric(sach[cot["tiem_du_lieu"]], errors="coerce")
        sach[cot["tiem_du_lieu"]] = tiem_du_so
        dan_so = dan_so_so.where(dan_so_so > 0)
        ty_le = tiem_du_so / dan_so * 100
        sach[cot_moi["ty_le_tiem_du_lieu"]] = ty_le.clip(san, tran)
        sach[cot_moi["thang"]] = sach[ngay].dt.to_period("M").astype(str)

        logger.info(
            "%r: vao %d dong, ra %d dong; loai %d dong ngoai ky hoac sai ngay, %d dong trung; "
            "cat %d gia tri tu vong am, %d gia tri ty le vuot tran.",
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
    def chuan_hoa_gia_tri_nguong(
        gia_tri: Any,
        thay_the: float,
        chuoi_nguong: str | None = None,
    ) -> float:
        """Đổi một ô tỷ lệ thiếu dinh dưỡng về số thực hợp lệ trong [0, 100].

        Tham số:
            gia_tri: Giá trị gốc, có thể là số, chuỗi số, chuỗi ngưỡng hoặc ô thiếu.
            thay_the: Số dùng thay cho chuỗi ngưỡng thấp (ví dụ 2.4 cho '<2.5').
            chuoi_nguong: Chuỗi ngưỡng cấu hình (nếu None sẽ nhận mọi chuỗi bắt đầu '<').

        Trả về:
            Số thực thuộc [0, 100], hoặc NaN khi ô thiếu/bool/ngoài miền hợp lệ.
        """
        if isinstance(gia_tri, bool) or pd.isna(gia_tri):
            return float("nan")
        if isinstance(gia_tri, str):
            chuoi = gia_tri.strip()
            khop_nguong = (
                chuoi == chuoi_nguong.strip()
                if chuoi_nguong is not None
                else chuoi.startswith("<")
            )
            if khop_nguong:
                return float(thay_the)
        so = float(pd.to_numeric(gia_tri, errors="coerce"))
        if np.isnan(so) or not (0.0 <= so <= 100.0):
            return float("nan")
        return so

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
        cot_can_kiem = [
            c
            for c in ghep["cot_bat_buoc_food"]
            if not (la_bang_ghep and c == khoa_food)
        ]
        _kiem_tra_cot(df, cot_can_kiem)
        self.kiem_tra_cot_toan_thieu(df, cot_can_kiem)
        sach = df.copy()
        sach = sach.drop(columns=ghep.get("cot_loai_bo_food", []), errors="ignore")
        so_trung = 0
        if not la_bang_ghep:
            sach[khoa_food] = _chuan_hoa_quoc_gia(
                sach[khoa_food],
                du_lieu_goc["chuan_hoa_danh_muc"]["ky_tu_nhieu_can_xoa"],
                self._cau_hinh.anh_xa_quoc_gia,
            )
            sach = sach.drop_duplicates(subset=ghep["khoa_khu_trung_food"]).reset_index(
                drop=True
            )
            so_trung = len(df) - len(sach)

        chuoi_nguong = str(nguong["chuoi_nguong_thap"]).strip()
        thay_the = float(nguong["gia_tri_thay_the_nguong_thap"])
        cot_goc = sach[cot_thieu_dd]
        if pd.api.types.is_bool_dtype(cot_goc):
            ty_le = pd.Series(np.nan, index=cot_goc.index, dtype="float64")
        else:
            if cot_goc.dtype == object:
                la_bool = cot_goc.map(lambda gt: isinstance(gt, bool))
                cot_khong_bool = cot_goc.mask(la_bool)
            else:
                cot_khong_bool = cot_goc
            bang_quy_doi = {
                gt: self.chuan_hoa_gia_tri_nguong(gt, thay_the, chuoi_nguong)
                for gt in cot_khong_bool.dropna().unique()
            }
            ty_le = cot_khong_bool.map(bang_quy_doi).astype("float64")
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
        df: Bảng cần làm sạch; không bị sửa và không ghi tệp.

    Trả về:
        Bảng mới đã làm sạch.

    Ngoại lệ:
        DuLieuRongError: Khi bảng là None, rỗng hoặc cột bắt buộc toàn NaN.
        ThieuCotError: Khi thiếu cột bắt buộc.
        LoiCauHinhError: Khi không nạp được cau_hinh.yaml.
    """
    if df is None or df.empty or bool(df.isna().all().all()):
        raise DuLieuRongError("Bang du lieu dau vao rong hoac toan bo gia tri la NaN.")

    cau_hinh = tai_cau_hinh_mac_dinh()
    ghep = cau_hinh.du_lieu_goc["cot_va_khoa_ghep"]
    cot_covid = set(ghep["cot_bat_buoc_covid"])
    cot_food = set(ghep["cot_bat_buoc_food"])
    tap_cot = set(df.columns)

    giao_covid = tap_cot & cot_covid
    giao_food = tap_cot & cot_food
    if not giao_covid and not giao_food:
        raise ThieuCotError(
            "Bang du lieu khong khop voi bat ky cot bat buoc nao cua COVID hay Food."
        )
    if not giao_covid:
        return LamSachFood(cau_hinh).lam_sach(df)
    if not giao_food:
        return LamSachCovid(cau_hinh).lam_sach(df)

    ket_qua = LamSachCovid(cau_hinh).lam_sach(df)
    return LamSachFood(cau_hinh).lam_sach(ket_qua)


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
    cau_hinh = tai_cau_hinh_mac_dinh()
    return LamSachCovid(cau_hinh).thong_ke_lam_sach(truoc, sau)
