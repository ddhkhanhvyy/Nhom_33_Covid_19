"""Lớp phân tích mối tương quan giữa tiêm chủng COVID-19 và thiếu dinh dưỡng."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import CauHinhDuAn, tai_cau_hinh_mac_dinh
from .lop_co_so import DuLieuRongError, ThieuCotError

logger = logging.getLogger(__name__)


class BoPhanTichCovid:
    """Lớp phân tích dữ liệu sạch COVID-19 kết hợp chỉ số an ninh lương thực."""

    def __init__(self, df: pd.DataFrame, cau_hinh: CauHinhDuAn) -> None:
        """Khởi tạo bộ phân tích trên bản sao dữ liệu sạch.

        Tham số:
            df: Bảng dữ liệu đã làm sạch và hợp nhất hai nguồn COVID và Food.
            cau_hinh: Đối tượng CauHinhDuAn chứa tên cột và ngưỡng phân tích.

        Ngoại lệ:
            DuLieuRongError: Khi bảng dữ liệu là None, rỗng hoặc toàn NaN.
            ThieuCotError: Khi bảng thiếu cột khóa quốc gia.
        """
        if df is None or df.empty or bool(df.isna().all().all()):
            raise DuLieuRongError("Bang du lieu phan tich rong hoac toan NaN.")

        self._cau_hinh = cau_hinh
        self._df = df.copy()

        ghep = self._cau_hinh.du_lieu_goc["cot_va_khoa_ghep"]
        self._khoa_quoc_gia: str = ghep["khoa_trai_covid"]
        self._cot_nv: dict[str, str] = ghep["cot_nghiep_vu"]
        self._cot_moi: dict[str, str] = ghep["cot_tao_moi"]

        lam_sach_food = self._cau_hinh.du_lieu_goc["lam_sach_food"]
        self._nhan_nhom: dict[str, str] = lam_sach_food["nhan_nhom"]

        phan_tich_cfg = self._cau_hinh.du_lieu_goc["phan_tich"]
        self._moc_bao_phu: float = float(phan_tich_cfg["moc_bao_phu_muc_tieu_pct"])
        self._he_so_tu_vong: float = float(phan_tich_cfg["he_so_tu_vong_dan_so"])

        if self._khoa_quoc_gia not in self._df.columns:
            raise ThieuCotError(
                f"Bang du lieu thieu cot khoa quoc gia: '{self._khoa_quoc_gia}'."
            )

        cot_nhom = self._cot_moi["nhom_thieu_dinh_duong"]
        if cot_nhom in self._df.columns:
            nhan_kr = self._nhan_nhom["khong_ro"]
            if (
                isinstance(self._df[cot_nhom].dtype, pd.CategoricalDtype)
                and nhan_kr not in self._df[cot_nhom].cat.categories
            ):
                self._df[cot_nhom] = self._df[cot_nhom].cat.add_categories([nhan_kr])
            self._df[cot_nhom] = self._df[cot_nhom].fillna(nhan_kr)

        self._bang_cap_quoc_gia: pd.DataFrame | None = None

    def __len__(self) -> int:
        """Trả về tổng số bản ghi trong bảng dữ liệu sạch.

        Trả về:
            Số dòng hiện có của bảng dữ liệu đầu vào.
        """
        return len(self._df)

    def __repr__(self) -> str:
        """Trả về chuỗi mô tả trạng thái đối tượng phục vụ ghi nhật ký.

        Trả về:
            Chuỗi gồm tên lớp, số dòng dữ liệu và số quốc gia duy nhất.
        """
        return (
            f"{self.__class__.__name__}("
            f"so_dong={len(self._df)}, so_quoc_gia={self.so_quoc_gia})"
        )

    @property
    def so_quoc_gia(self) -> int:
        """Trả về số lượng quốc gia duy nhất trong bảng dữ liệu.

        Trả về:
            Số nguyên là số quốc gia/vùng lãnh thổ khác nhau (bỏ qua NaN).
        """
        return int(self._df[self._khoa_quoc_gia].nunique(dropna=True))

    def _kiem_tra_cot(self, danh_sach_cot: list[str]) -> None:
        """Kiểm tra bảng dữ liệu có đủ các cột cần thiết và không toàn NaN."""
        cot_thieu = [cot for cot in danh_sach_cot if cot not in self._df.columns]
        if cot_thieu:
            raise ThieuCotError(
                f"Bang du lieu phan tich thieu cac cot bat buoc: {cot_thieu}."
            )
        cot_toan_nan = [
            cot for cot in danh_sach_cot if bool(self._df[cot].isna().all())
        ]
        if cot_toan_nan:
            raise DuLieuRongError(
                f"Bang du lieu phan tich co cot bat buoc toan NaN: {cot_toan_nan}."
            )

    def _tao_bang_cap_quoc_gia(self) -> pd.DataFrame:
        """Tổng hợp chỉ số đại diện ở cấp quốc gia bằng tính toán vector hóa.

        Trả về:
            Bảng mỗi dòng là một quốc gia kèm tỷ lệ tiêm đủ liều cao nhất trong kỳ,
            cờ đạt mốc mục tiêu và tỷ lệ tử vong trên hệ số dân số cấu hình.
        """
        if self._bang_cap_quoc_gia is not None:
            return self._bang_cap_quoc_gia.copy()

        cot_tiem_du = self._cot_moi["ty_le_tiem_du_lieu"]
        cot_tu_vong = self._cot_nv["tu_vong_moi"]
        cot_dan_so = self._cot_nv["dan_so"]
        cot_thieu_dd = self._cot_nv["thieu_dinh_duong"]
        cot_nhom = self._cot_moi["nhom_thieu_dinh_duong"]
        cot_dat_moc = self._cot_moi["dat_moc_50pct"]
        cot_tv_100k = self._cot_moi["ty_le_tu_vong_tren_100k"]

        self._kiem_tra_cot(
            [
                self._khoa_quoc_gia,
                cot_tiem_du,
                cot_tu_vong,
                cot_dan_so,
                cot_nhom,
            ]
        )

        phep_gop: dict[str, Any] = {
            cot_nhom: "first",
            cot_tiem_du: "max",
            cot_tu_vong: "sum",
            cot_dan_so: "max",
        }
        if cot_thieu_dd in self._df.columns:
            phep_gop[cot_thieu_dd] = "first"

        bang_qg = self._df.groupby(self._khoa_quoc_gia, as_index=False).agg(phep_gop)
        bang_qg = bang_qg.rename(columns={cot_tu_vong: "tong_ca_tu_vong"})

        ty_le_tiem = pd.to_numeric(bang_qg[cot_tiem_du], errors="coerce")
        tong_tv = pd.to_numeric(bang_qg["tong_ca_tu_vong"], errors="coerce")
        dan_so = pd.to_numeric(bang_qg[cot_dan_so], errors="coerce")

        bang_qg[cot_dat_moc] = (ty_le_tiem >= self._moc_bao_phu).fillna(False)
        bang_qg[cot_tv_100k] = np.where(
            dan_so > 0,
            tong_tv / dan_so * self._he_so_tu_vong,
            np.nan,
        )
        self._bang_cap_quoc_gia = bang_qg
        return bang_qg.copy()

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tổng hợp các chỉ số COVID-19 theo danh sách cột phân nhóm.

        Tham số:
            theo: Danh sách tên cột dùng để gom nhóm (ví dụ ['nhom_thieu_dinh_duong']).

        Trả về:
            Bảng tổng hợp mới, mỗi dòng ứng với một nhóm kèm các chỉ số thống kê.

        Ngoại lệ:
            ThieuCotError: Khi danh sách cột rỗng hoặc có cột không tồn tại trong bảng.
        """
        if not isinstance(theo, list) or not theo:
            raise ThieuCotError("Tham so 'theo' phai la list khong rong cac ten cot.")
        self._kiem_tra_cot(theo)

        cot_tiem_du = self._cot_moi["ty_le_tiem_du_lieu"]
        cot_nhom = self._cot_moi["nhom_thieu_dinh_duong"]
        cot_dat_moc = self._cot_moi["dat_moc_50pct"]
        cot_tv_100k = self._cot_moi["ty_le_tu_vong_tren_100k"]
        cot_tu_vong = self._cot_nv["tu_vong_moi"]
        cot_dan_so = self._cot_nv["dan_so"]

        if theo == [self._khoa_quoc_gia]:
            bang_qg = self._tao_bang_cap_quoc_gia()
            ket_qua = bang_qg.sort_values(
                by=cot_tiem_du, ascending=False, na_position="last"
            ).reset_index(drop=True)
            logger.info("%r: tong hop cap quoc gia (%d dong).", self, len(ket_qua))
            return ket_qua

        if theo == [cot_nhom]:
            bang_qg = self._tao_bang_cap_quoc_gia()
            ket_qua = bang_qg.groupby(cot_nhom, as_index=False, observed=False).agg(
                so_quoc_gia=(self._khoa_quoc_gia, "nunique"),
                ty_le_tiem_du_lieu_trung_binh=(cot_tiem_du, "mean"),
                ty_le_tiem_du_lieu_trung_vi=(cot_tiem_du, "median"),
                so_quoc_gia_dat_moc_50pct=(cot_dat_moc, "sum"),
                ty_le_dat_moc_50pct=(
                    cot_dat_moc,
                    lambda s: float(s.mean() * 100.0),
                ),
                ty_le_tu_vong_tren_100k_trung_binh=(cot_tv_100k, "mean"),
                ty_le_tu_vong_tren_100k_trung_vi=(cot_tv_100k, "median"),
                tong_ca_tu_vong=("tong_ca_tu_vong", "sum"),
            )
            thu_tu = [
                self._nhan_nhom["thap"],
                self._nhan_nhom["trung_binh"],
                self._nhan_nhom["cao"],
                self._nhan_nhom["khong_ro"],
            ]
            thu_tu_map = {nhan: idx for idx, nhan in enumerate(thu_tu)}
            ket_qua["_thu_tu"] = (
                ket_qua[cot_nhom].astype(str).map(thu_tu_map).fillna(len(thu_tu))
            )
            ket_qua = (
                ket_qua.sort_values("_thu_tu")
                .drop(columns=["_thu_tu"])
                .reset_index(drop=True)
            )
            logger.info(
                "%r: tong hop theo '%s' (%d nhom).", self, cot_nhom, len(ket_qua)
            )
            return ket_qua

        self._kiem_tra_cot([cot_tiem_du, cot_tu_vong, cot_dan_so])
        tam = self._df.copy()
        ty_le_tiem = pd.to_numeric(tam[cot_tiem_du], errors="coerce")
        tu_vong = pd.to_numeric(tam[cot_tu_vong], errors="coerce")
        dan_so = pd.to_numeric(tam[cot_dan_so], errors="coerce")

        tam[cot_dat_moc] = (ty_le_tiem >= self._moc_bao_phu).fillna(False)
        tam[cot_tv_100k] = np.where(
            dan_so > 0,
            tu_vong / dan_so * self._he_so_tu_vong,
            np.nan,
        )

        ket_qua = (
            tam.groupby(theo, as_index=False, observed=False)
            .agg(
                so_ban_ghi=(self._khoa_quoc_gia, "size"),
                so_quoc_gia=(self._khoa_quoc_gia, "nunique"),
                ty_le_tiem_du_lieu_trung_binh=(cot_tiem_du, "mean"),
                ty_le_ban_ghi_dat_moc_50pct=(
                    cot_dat_moc,
                    lambda s: float(s.mean() * 100.0),
                ),
                ty_le_tu_vong_ngay_tren_100k_trung_binh=(cot_tv_100k, "mean"),
                tong_ca_tu_vong=(cot_tu_vong, "sum"),
            )
            .reset_index(drop=True)
        )
        logger.info("%r: tong hop theo %s (%d dong).", self, theo, len(ket_qua))
        return ket_qua

    def xac_dinh_nhom_ton_thuong_kep(self) -> pd.DataFrame:
        """Xác định nhóm quốc gia tổn thương kép.

        Trả về:
            Bảng danh sách các quốc gia thuộc nhóm thiếu dinh dưỡng cao (>= ngưỡng cao)
            đồng thời chưa đạt mốc bao phủ tiêm đủ liều mục tiêu (mặc định 50%).

        Ngoại lệ:
            ThieuCotError: Khi bảng thiếu các cột bắt buộc để tính chỉ số cấp quốc gia.
            DuLieuRongError: Khi có cột bắt buộc toàn giá trị thiếu (NaN).
        """
        cot_nhom = self._cot_moi["nhom_thieu_dinh_duong"]
        cot_tiem_du = self._cot_moi["ty_le_tiem_du_lieu"]
        cot_dat_moc = self._cot_moi["dat_moc_50pct"]
        cot_tv_100k = self._cot_moi["ty_le_tu_vong_tren_100k"]
        nhan_cao = self._nhan_nhom["cao"]

        bang_qg = self._tao_bang_cap_quoc_gia()
        dieu_kien = (
            (bang_qg[cot_nhom] == nhan_cao)
            & bang_qg[cot_tiem_du].notna()
            & (~bang_qg[cot_dat_moc])
        )
        ton_thuong_kep = (
            bang_qg.loc[dieu_kien]
            .sort_values(
                by=[cot_tiem_du, cot_tv_100k],
                ascending=[True, False],
                na_position="last",
            )
            .reset_index(drop=True)
        )
        logger.info(
            "%r: xac dinh %d quoc gia ton thuong kep.", self, len(ton_thuong_kep)
        )
        return ton_thuong_kep

    @staticmethod
    def _tinh_ti_so(tu_so: float | None, mau_so: float | None) -> float | None:
        """Tính tỷ số an toàn giữa hai giá trị, trả về None nếu mẫu bằng 0/NaN/inf."""
        if tu_so is None or mau_so is None or pd.isna(tu_so) or pd.isna(mau_so):
            return None
        tu_f = float(tu_so)
        mau_f = float(mau_so)
        if not np.isfinite(tu_f) or not np.isfinite(mau_f) or mau_f == 0:
            return None
        return round(tu_f / mau_f, 2)

    @staticmethod
    def _lam_tron(gia_tri: Any) -> float | None:
        """Làm tròn số thực về 2 chữ số thập phân, trả về None nếu NaN."""
        if gia_tri is None or pd.isna(gia_tri):
            return None
        return round(float(gia_tri), 2)

    def tra_loi_cau_hoi(self) -> dict[str, object]:
        """Tính toán bộ chỉ số trả lời trực tiếp câu hỏi nghiên cứu của dự án.

        Trả về:
            Từ điển kết quả gồm các chỉ số so sánh giữa nhóm thiếu dinh dưỡng thấp
            và nhóm thiếu dinh dưỡng cao (tỷ lệ bao phủ tiêm đủ liều, tỷ lệ đạt mốc
            mục tiêu, tỷ lệ tử vong trên 100.000 dân và số lần chênh lệch).

        Ngoại lệ:
            ThieuCotError: Khi bảng thiếu các cột bắt buộc để tổng hợp kết quả.
            DuLieuRongError: Khi có cột bắt buộc toàn giá trị thiếu (NaN).
        """
        cot_nhom = self._cot_moi["nhom_thieu_dinh_duong"]
        bang_nhom = self.tong_hop([cot_nhom])
        ton_thuong_kep = self.xac_dinh_nhom_ton_thuong_kep()

        nhan_thap = self._nhan_nhom["thap"]
        nhan_cao = self._nhan_nhom["cao"]

        def _lay_dong(nhan: str) -> pd.Series | None:
            loc = bang_nhom.loc[bang_nhom[cot_nhom] == nhan]
            return loc.iloc[0] if not loc.empty else None

        dong_thap = _lay_dong(nhan_thap)
        dong_cao = _lay_dong(nhan_cao)

        so_qg_thap = int(dong_thap["so_quoc_gia"]) if dong_thap is not None else 0
        so_qg_cao = int(dong_cao["so_quoc_gia"]) if dong_cao is not None else 0

        bao_phu_thap_goc = (
            dong_thap["ty_le_tiem_du_lieu_trung_binh"]
            if dong_thap is not None
            else None
        )
        bao_phu_cao_goc = (
            dong_cao["ty_le_tiem_du_lieu_trung_binh"] if dong_cao is not None else None
        )
        dat_moc_thap_goc = (
            dong_thap["ty_le_dat_moc_50pct"] if dong_thap is not None else None
        )
        dat_moc_cao_goc = (
            dong_cao["ty_le_dat_moc_50pct"] if dong_cao is not None else None
        )
        tu_vong_thap_goc = (
            dong_thap["ty_le_tu_vong_tren_100k_trung_binh"]
            if dong_thap is not None
            else None
        )
        tu_vong_cao_goc = (
            dong_cao["ty_le_tu_vong_tren_100k_trung_binh"]
            if dong_cao is not None
            else None
        )

        bao_phu_thap = self._lam_tron(bao_phu_thap_goc)
        bao_phu_cao = self._lam_tron(bao_phu_cao_goc)
        dat_moc_thap = self._lam_tron(dat_moc_thap_goc)
        dat_moc_cao = self._lam_tron(dat_moc_cao_goc)
        tu_vong_thap = self._lam_tron(tu_vong_thap_goc)
        tu_vong_cao = self._lam_tron(tu_vong_cao_goc)

        chenh_bao_phu = self._tinh_ti_so(bao_phu_thap_goc, bao_phu_cao_goc)
        chenh_dat_moc = self._tinh_ti_so(dat_moc_thap_goc, dat_moc_cao_goc)
        chenh_tu_vong = self._tinh_ti_so(tu_vong_thap_goc, tu_vong_cao_goc)

        ket_qua: dict[str, object] = {
            "so_quoc_gia_nhom_thap": so_qg_thap,
            "so_quoc_gia_nhom_cao": so_qg_cao,
            "ty_le_bao_phu_vac_xin_nhom_thap_pct": bao_phu_thap,
            "ty_le_bao_phu_vac_xin_nhom_cao_pct": bao_phu_cao,
            "chenh_lech_bao_phu_vac_xin_lan": chenh_bao_phu,
            "ty_le_dat_moc_50pct_nhom_thap_pct": dat_moc_thap,
            "ty_le_dat_moc_50pct_nhom_cao_pct": dat_moc_cao,
            "chenh_lech_dat_moc_50pct_lan": chenh_dat_moc,
            "ty_le_tu_vong_tren_100k_nhom_thap": tu_vong_thap,
            "ty_le_tu_vong_tren_100k_nhom_cao": tu_vong_cao,
            "chenh_lech_tu_vong_lan": chenh_tu_vong,
            "so_quoc_gia_ton_thuong_kep": len(ton_thuong_kep),
        }
        logger.info("%r: hoan tat tra loi cau hoi phan tich.", self)
        return ket_qua


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tổng hợp số liệu theo các cột phân nhóm được chỉ định.

    Tham số:
        df: Bảng dữ liệu đã làm sạch.
        theo: Danh sách tên cột dùng để nhóm.

    Trả về:
        Bảng mới, mỗi dòng là một nhóm kèm các cột thống kê mô tả.

    Ngoại lệ:
        DuLieuRongError: Khi bảng dữ liệu rỗng hoặc cột bắt buộc toàn NaN.
        ThieuCotError: Khi một tên cột trong `theo` không có trong df.
        LoiCauHinhError: Khi không nạp được cau_hinh.yaml.
    """
    cau_hinh = tai_cau_hinh_mac_dinh()
    return BoPhanTichCovid(df, cau_hinh).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tính toán bộ chỉ số trả lời trực tiếp câu hỏi phân tích của dự án.

    Tham số:
        df: Bảng dữ liệu đã làm sạch.

    Trả về:
        Từ điển chứa các chỉ số trả lời câu hỏi phân tích.

    Ngoại lệ:
        DuLieuRongError: Khi bảng dữ liệu rỗng hoặc cột bắt buộc toàn NaN.
        ThieuCotError: Khi bảng thiếu các cột bắt buộc để phân tích.
        LoiCauHinhError: Khi không nạp được cau_hinh.yaml.
    """
    cau_hinh = tai_cau_hinh_mac_dinh()
    return BoPhanTichCovid(df, cau_hinh).tra_loi_cau_hoi()
