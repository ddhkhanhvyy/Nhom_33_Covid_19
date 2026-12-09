"""Định nghĩa hệ thống ngoại lệ và lớp trừu tượng làm sạch dữ liệu."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import pandas as pd

if TYPE_CHECKING:
    from .cau_hinh import CauHinhDuAn

logger = logging.getLogger(__name__)

KHOA_THONG_KE: tuple[str, ...] = (
    "gia_tri_thieu",
    "ban_ghi_trung",
    "kieu_sai",
    "danh_muc_chuan_hoa",
)


class LoiDuAn(Exception):
    """Ngoại lệ gốc cho toàn bộ lỗi nghiệp vụ trong dự án."""

    def __init__(self, thong_diep: str) -> None:
        """Khởi tạo ngoại lệ với thông điệp mô tả chi tiết.

        Tham số:
            thong_diep: Nội dung mô tả rõ tệp, cột hoặc nguyên nhân gây lỗi.
        """
        self.thong_diep = thong_diep
        super().__init__(thong_diep)


class LoiCauHinhError(LoiDuAn):
    """Phát ra khi tệp cau_hinh.yaml bị thiếu, sai cú pháp hoặc sai giá trị."""


class LoiNapDuLieuError(LoiDuAn):
    """Phát ra khi không tìm thấy tệp nguồn hoặc không thể đọc dữ liệu."""


class ThieuCotError(LoiDuAn):
    """Phát ra khi bảng dữ liệu thiếu cột bắt buộc hoặc cột khóa ghép."""


class DuLieuRongError(LoiDuAn):
    """Phát ra khi bảng dữ liệu là None, rỗng hoặc toàn bộ giá trị là NaN."""


class BoLamSachCoSo(ABC):
    """Lớp trừu tượng định nghĩa giao diện và tiện ích chung cho bộ làm sạch."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Khởi tạo bộ làm sạch với đối tượng cấu hình dùng chung.

        Tham số:
            cau_hinh: Đối tượng CauHinhDuAn được nạp từ tệp cau_hinh.yaml.
        """
        self._cau_hinh = cau_hinh
        self._thong_ke_gan_nhat: dict[str, int] = {khoa: 0 for khoa in KHOA_THONG_KE}

    @property
    def thong_ke_gan_nhat(self) -> dict[str, int]:
        """Trả về bản sao từ điển thống kê của lần làm sạch gần nhất.

        Trả về:
            Từ điển bản sao gồm 4 khóa thống kê làm sạch với giá trị kiểu int.
        """
        return dict(self._thong_ke_gan_nhat)

    @abstractmethod
    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch bảng dữ liệu trên bản sao và trả về bảng kết quả mới.

        Tham số:
            df: Bảng dữ liệu thô đầu vào cần làm sạch.

        Trả về:
            Bảng dữ liệu mới đã được làm sạch, không làm thay đổi df gốc.

        Ngoại lệ:
            DuLieuRongError: Khi bảng dữ liệu rỗng hoặc toàn bộ giá trị là NaN.
            ThieuCotError: Khi bảng dữ liệu thiếu các cột bắt buộc theo cấu hình.
        """

    def __repr__(self) -> str:
        """Trả về chuỗi biểu diễn trạng thái đối tượng để phục vụ ghi nhật ký.

        Trả về:
            Chuỗi gồm tên lớp thực thi và thống kê làm sạch gần nhất.
        """
        return f"{self.__class__.__name__}(thong_ke_gan_nhat={self._thong_ke_gan_nhat})"

    def kiem_tra_du_lieu_rong(self, df: pd.DataFrame) -> None:
        """Kiểm tra bảng dữ liệu có bị rỗng hoặc toàn giá trị thiếu hay không.

        Tham số:
            df: Bảng dữ liệu cần kiểm tra.

        Ngoại lệ:
            DuLieuRongError: Khi df là None, không có dữ liệu hoặc toàn bộ ô là NaN.
        """
        if df is None or df.empty:
            raise DuLieuRongError("Bang du lieu rong hoac khong ton tai (None).")
        if bool(df.isna().all().all()):
            raise DuLieuRongError("Toan bo gia tri trong bang deu la NaN.")

    def kiem_tra_cot_toan_thieu(
        self,
        df: pd.DataFrame,
        cot_bat_buoc: list[str],
    ) -> None:
        """Kiểm tra có cột bắt buộc nào toàn bộ giá trị bị thiếu (NaN) hay không.

        Tham số:
            df: Bảng dữ liệu cần kiểm tra.
            cot_bat_buoc: Danh sách tên cột bắt buộc phải có dữ liệu hợp lệ.

        Ngoại lệ:
            DuLieuRongError: Khi ít nhất một cột bắt buộc chứa 100% giá trị NaN.
        """
        cot_toan_nan = [
            cot
            for cot in cot_bat_buoc
            if cot in df.columns and bool(df[cot].isna().all())
        ]
        if cot_toan_nan:
            raise DuLieuRongError(
                f"Cac cot bat buoc toan gia tri thieu (NaN): {cot_toan_nan}."
            )

    def thong_ke_lam_sach(
        self,
        truoc: pd.DataFrame,
        sau: pd.DataFrame,
    ) -> dict[str, int]:
        """Thống kê số lượng khuyết tật theo 4 nhóm giữa bảng trước và sau làm sạch.

        Tham số:
            truoc: Bảng dữ liệu trước khi thực hiện làm sạch.
            sau: Bảng dữ liệu sau khi thực hiện làm sạch.

        Trả về:
            Từ điển gồm đúng 4 khóa kiểu int là 'gia_tri_thieu', 'ban_ghi_trung',
            'kieu_sai' và 'danh_muc_chuan_hoa'.

        Ngoại lệ:
            DuLieuRongError: Khi bảng truoc rỗng/toàn NaN hoặc bảng sau là None.
        """
        self.kiem_tra_du_lieu_rong(truoc)
        if sau is None:
            raise DuLieuRongError("Bang du lieu sau lam sach khong ton tai (None).")

        du_lieu_goc = (
            self._cau_hinh.du_lieu_goc
            if self._cau_hinh is not None and self._cau_hinh.du_lieu_goc
            else {}
        )
        cot_va_khoa = du_lieu_goc.get("cot_va_khoa_ghep") or {}
        chuan_hoa = du_lieu_goc.get("chuan_hoa_danh_muc") or {}

        if truoc.equals(sau):
            ket_qua = {khoa: 0 for khoa in KHOA_THONG_KE}
            self._thong_ke_gan_nhat = ket_qua
            return dict(ket_qua)

        gia_tri_thieu = int(truoc.isna().sum().sum())

        khoa_covid = cot_va_khoa.get("khoa_khu_trung_covid") or []
        khoa_food = cot_va_khoa.get("khoa_khu_trung_food") or []
        if khoa_covid and all(cot in truoc.columns for cot in khoa_covid):
            trung_truoc = int(truoc.duplicated(subset=khoa_covid).sum())
            trung_sau = (
                int(sau.duplicated(subset=khoa_covid).sum())
                if all(cot in sau.columns for cot in khoa_covid)
                else 0
            )
        elif khoa_food and all(cot in truoc.columns for cot in khoa_food):
            trung_truoc = int(truoc.duplicated(subset=khoa_food).sum())
            trung_sau = (
                int(sau.duplicated(subset=khoa_food).sum())
                if all(cot in sau.columns for cot in khoa_food)
                else 0
            )
        else:
            trung_truoc = int(truoc.duplicated().sum())
            trung_sau = int(sau.duplicated().sum())
        ban_ghi_trung = max(0, trung_truoc - trung_sau)

        kieu_sai = 0
        cot_chung = [cot for cot in truoc.columns if cot in sau.columns]
        for cot in cot_chung:
            if truoc[cot].dtype != sau[cot].dtype:
                la_so_truoc = pd.api.types.is_numeric_dtype(
                    truoc[cot]
                ) and not pd.api.types.is_bool_dtype(truoc[cot])
                la_so_sau = pd.api.types.is_numeric_dtype(
                    sau[cot]
                ) and not pd.api.types.is_bool_dtype(sau[cot])
                if la_so_truoc and la_so_sau:
                    continue
                if la_so_sau and not la_so_truoc:
                    ep_so = pd.to_numeric(truoc[cot], errors="coerce")
                    so_o_khong_so = int((truoc[cot].notna() & ep_so.isna()).sum())
                    kieu_sai += so_o_khong_so
                    continue
                kieu_sai += int(truoc[cot].notna().sum())

        anh_xa = chuan_hoa.get("anh_xa_ten_quoc_gia") or {}
        ky_tu_nhieu = chuan_hoa.get("ky_tu_nhieu_can_xoa") or []
        cot_quoc_gia = list(
            dict.fromkeys(
                [
                    cot_va_khoa.get("khoa_trai_covid", "country"),
                    cot_va_khoa.get("khoa_phai_food", "Country"),
                ]
            )
        )

        def _dem_danh_muc_ban(df_kiem: pd.DataFrame, ten_cot: str) -> int:
            if ten_cot not in df_kiem.columns:
                return 0
            chuoi = df_kiem[ten_cot].dropna().astype(str)
            if chuoi.empty:
                return 0
            co_khoang_trang_thua = chuoi != chuoi.str.strip()
            nam_trong_anh_xa = chuoi.isin(anh_xa) | chuoi.str.strip().isin(anh_xa)
            co_ky_tu_nhieu = pd.Series(False, index=chuoi.index)
            for ky_tu in ky_tu_nhieu:
                if ky_tu:
                    co_ky_tu_nhieu |= chuoi.str.contains(str(ky_tu), regex=False)
            return int(
                (co_khoang_trang_thua | nam_trong_anh_xa | co_ky_tu_nhieu).sum()
            )

        danh_muc_chuan_hoa = 0
        for cot in cot_quoc_gia:
            if cot not in truoc.columns:
                continue
            truoc_ban = _dem_danh_muc_ban(truoc, cot)
            sau_ban = _dem_danh_muc_ban(sau, cot) if cot in sau.columns else 0
            danh_muc_chuan_hoa += max(0, truoc_ban - sau_ban)

        ket_qua: dict[str, int] = {
            "gia_tri_thieu": gia_tri_thieu,
            "ban_ghi_trung": ban_ghi_trung,
            "kieu_sai": kieu_sai,
            "danh_muc_chuan_hoa": danh_muc_chuan_hoa,
        }
        self._thong_ke_gan_nhat = ket_qua
        return dict(ket_qua)

    @staticmethod
    def hop_nhat_nguon(
        df_covid: pd.DataFrame,
        df_food: pd.DataFrame,
        cau_hinh: CauHinhDuAn,
    ) -> pd.DataFrame:
        """Hợp nhất bảng COVID và bảng Food theo khóa quốc gia trong cấu hình.

        Tham số:
            df_covid: Bảng COVID-19 đã làm sạch đóng vai trò bảng bên trái.
            df_food: Bảng Food đã làm sạch đóng vai trò bảng bên phải.
            cau_hinh: Đối tượng CauHinhDuAn chứa thông số ghép bảng và nhãn nhóm.

        Trả về:
            Bảng dữ liệu mới sau khi ghép, đã xóa cột khóa trùng và điền nhãn
            nhóm mặc định cho các dòng không khớp.

        Ngoại lệ:
            DuLieuRongError: Khi một trong hai bảng đầu vào rỗng hoặc toàn NaN.
            ThieuCotError: Khi thiếu cột khóa ghép ở bảng trái hoặc bảng phải.
            LoiDuAn: Khi vi phạm ràng buộc quan hệ ghép (ví dụ khóa phải bị trùng).
        """
        if df_covid is None or df_covid.empty or bool(df_covid.isna().all().all()):
            raise DuLieuRongError("Bang du lieu COVID (df_covid) rong hoac toan NaN.")
        if df_food is None or df_food.empty or bool(df_food.isna().all().all()):
            raise DuLieuRongError("Bang du lieu Food (df_food) rong hoac toan NaN.")

        du_lieu_goc = (
            cau_hinh.du_lieu_goc
            if cau_hinh is not None and cau_hinh.du_lieu_goc
            else {}
        )
        cot_va_khoa = du_lieu_goc.get("cot_va_khoa_ghep") or {}
        lam_sach_food = du_lieu_goc.get("lam_sach_food") or {}

        khoa_trai = cot_va_khoa.get("khoa_trai_covid", "country")
        khoa_phai = cot_va_khoa.get("khoa_phai_food", "Country")
        kieu_ghep = cot_va_khoa.get("kieu_ghep", "left")
        quan_he = cot_va_khoa.get("kiem_tra_quan_he", "many_to_one")
        cot_nhom = (cot_va_khoa.get("cot_tao_moi") or {}).get(
            "nhom_thieu_dinh_duong", "nhom_thieu_dinh_duong"
        )
        nhan_kr = (lam_sach_food.get("nhan_nhom") or {}).get("khong_ro", "Khong ro")

        if khoa_trai not in df_covid.columns:
            raise ThieuCotError(
                f"Bang df_covid thieu cot khoa ghep bat buoc: '{khoa_trai}'."
            )
        if khoa_phai not in df_food.columns:
            raise ThieuCotError(
                f"Bang df_food thieu cot khoa ghep bat buoc: '{khoa_phai}'."
            )

        try:
            bang_ghep = pd.merge(
                df_covid,
                df_food,
                left_on=khoa_trai,
                right_on=khoa_phai,
                how=kieu_ghep,
                validate=quan_he,
            )
        except pd.errors.MergeError as exc:
            raise LoiDuAn(
                f"Vi pham rang buoc quan he '{quan_he}' khi ghep bang "
                f"theo '{khoa_trai}' va '{khoa_phai}': {exc}"
            ) from exc

        if khoa_phai != khoa_trai and khoa_phai in bang_ghep.columns:
            so_dong_khong_khop = int(bang_ghep[khoa_phai].isna().sum())
        else:
            so_dong_khong_khop = int(
                (~bang_ghep[khoa_trai].isin(df_food[khoa_phai])).sum()
            )

        if khoa_phai != khoa_trai and khoa_phai in bang_ghep.columns:
            bang_ghep = bang_ghep.drop(columns=[khoa_phai])

        if cot_nhom and cot_nhom in bang_ghep.columns:
            if (
                isinstance(bang_ghep[cot_nhom].dtype, pd.CategoricalDtype)
                and nhan_kr not in bang_ghep[cot_nhom].cat.categories
            ):
                bang_ghep[cot_nhom] = bang_ghep[cot_nhom].cat.add_categories([nhan_kr])
            bang_ghep[cot_nhom] = bang_ghep[cot_nhom].fillna(nhan_kr)

        logger.info(
            "Hop nhat nguon thanh cong: df_covid=%d dong, df_food=%d dong -> "
            "bang_ghep=%d dong (khong khop: %d dong).",
            len(df_covid),
            len(df_food),
            len(bang_ghep),
            so_dong_khong_khop,
        )
        return bang_ghep
