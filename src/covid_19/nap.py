"""Lớp và hàm nạp dữ liệu thô từ tệp CSV."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinhDuAn, tai_cau_hinh_mac_dinh
from .lop_co_so import LoiNapDuLieuError, ThieuCotError

logger = logging.getLogger(__name__)


class NapCsv:
    """Nạp và kiểm tra tính hợp lệ ban đầu của tệp dữ liệu CSV.

    Thuộc tính:
        duong_dan: Đường dẫn tới tệp CSV nguồn.
        cot_bat_buoc: Danh sách tên cột bắt buộc sau chuẩn hóa.
        ma_hoa: Bảng mã ký tự khi đọc tệp CSV (mặc định 'utf-8-sig').
    """

    def __init__(
        self,
        duong_dan: Path | str,
        cot_bat_buoc: list[str] | None = None,
        ma_hoa: str = "utf-8-sig",
    ) -> None:
        """Khởi tạo bộ nạp cho một tệp CSV.

        Tham số:
            duong_dan: Đường dẫn tới tệp CSV nguồn.
            cot_bat_buoc: Danh sách tên cột bắt buộc phải có sau chuẩn hóa,
                None nghĩa là không yêu cầu cột nào.
            ma_hoa: Bảng mã ký tự khi đọc tệp CSV (mặc định 'utf-8-sig').

        Ngoại lệ:
            LoiNapDuLieuError: Khi đường dẫn, bảng mã hoặc danh sách cột bắt buộc
                không đúng kiểu hoặc rỗng.
        """
        if not isinstance(duong_dan, (str, Path)) or not str(duong_dan).strip():
            raise LoiNapDuLieuError(
                "Duong dan tep nguon phai la chuoi hoac Path hop le."
            )
        if not isinstance(ma_hoa, str) or not ma_hoa.strip():
            raise LoiNapDuLieuError(
                "Bang ma ky tu (ma_hoa) phai la chuoi khong rong."
            )
        if cot_bat_buoc is None:
            cot_da_kiem: list[str] = []
        else:
            if not isinstance(cot_bat_buoc, (list, tuple)):
                raise LoiNapDuLieuError(
                    "Danh sach cot bat buoc (cot_bat_buoc) phai la list hoac tuple."
                )
            cot_da_kiem = []
            for ten_cot in cot_bat_buoc:
                if not isinstance(ten_cot, str) or not ten_cot.strip():
                    raise LoiNapDuLieuError(
                        "Moi ten cot trong cot_bat_buoc phai la chuoi khong rong."
                    )
                cot_da_kiem.append(ten_cot)

        duong_dan_chuan = duong_dan.strip() if isinstance(duong_dan, str) else duong_dan
        self._duong_dan = Path(duong_dan_chuan)
        self._cot_bat_buoc = self.chuan_hoa_ten_cot(cot_da_kiem)
        self.ma_hoa = ma_hoa.strip()

    def __repr__(self) -> str:
        """Trả về chuỗi biểu diễn bộ nạp để ghi nhật ký.

        Trả về:
            Chuỗi gồm đường dẫn, danh sách cột bắt buộc và bảng mã.
        """
        return (
            f"NapCsv(duong_dan={self._duong_dan.as_posix()}, "
            f"cot_bat_buoc={self._cot_bat_buoc}, "
            f"ma_hoa={self.ma_hoa})"
        )

    @property
    def ten_nguon(self) -> str:
        """Tên nguồn dữ liệu, lấy từ tên tệp bỏ phần mở rộng.

        Trả về:
            Chuỗi tên nguồn.
        """
        return self._duong_dan.stem

    @property
    def duong_dan(self) -> Path:
        """Đường dẫn tới tệp nguồn (chỉ đọc).

        Trả về:
            Đối tượng Path.
        """
        return self._duong_dan

    @staticmethod
    def chuan_hoa_ten_cot(cot: list[str]) -> list[str]:
        """Chuẩn hóa tên cột: loại bỏ khoảng trắng đầu/cuối và gộp khoảng trắng liên tiếp.

        Tham số:
            cot: Danh sách tên cột cần chuẩn hóa.

        Trả về:
            Danh sách tên cột đã chuẩn hóa theo thứ tự cũ.

        Ngoại lệ:
            LoiNapDuLieuError: Khi đầu vào là chuỗi đơn hoặc không thể lặp.
        """
        if isinstance(cot, (str, bytes)):
            raise LoiNapDuLieuError(
                "Danh sach ten cot can chuan hoa phai la tap hop chuoi, khong phai chuoi don."
            )
        try:
            danh_sach = list(cot)
        except TypeError as loi:
            raise LoiNapDuLieuError(
                "Danh sach ten cot can chuan hoa phai la doi tuong lap hop le."
            ) from loi
        return [" ".join(str(ten).split()) for ten in danh_sach]

    def kiem_tra_tep_ton_tai(self) -> None:
        """Kiểm tra xem tệp CSV có tồn tại hay không.

        Ngoại lệ:
            LoiNapDuLieuError: Nếu tệp không tồn tại hoặc đường dẫn là thư mục.
        """
        try:
            la_tep = self._duong_dan.is_file()
        except (OSError, ValueError) as loi:
            raise LoiNapDuLieuError(
                f"Duong dan tep nguon khong hop le '{self._duong_dan}': {loi}"
            ) from loi
        if not la_tep:
            raise LoiNapDuLieuError(f"Khong tim thay tep nguon: '{self._duong_dan}'.")

    def kiem_tra_cot_bat_buoc(self, df: pd.DataFrame) -> None:
        """Kiểm tra bảng có đủ các cột bắt buộc.

        Tham số:
            df: Bảng dữ liệu vừa đọc.

        Ngoại lệ:
            LoiNapDuLieuError: Khi đầu vào không phải pandas DataFrame.
            ThieuCotError: Khi thiếu ít nhất 1 cột bắt buộc.
        """
        if not isinstance(df, pd.DataFrame):
            raise LoiNapDuLieuError(
                "Du lieu kiem tra cot bat buoc phai la pandas DataFrame."
            )
        cot_thieu = [cot for cot in self._cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise ThieuCotError(
                f"Tep '{self._duong_dan}' thieu cot bat buoc: {cot_thieu}."
            )

    def _doc_bang_tho(self) -> pd.DataFrame:
        """Đọc tệp CSV thô, chuẩn hóa tên cột và kiểm tra trùng tên cột."""
        self.kiem_tra_tep_ton_tai()
        try:
            df = pd.read_csv(self._duong_dan, encoding=self.ma_hoa)
        except (
            OSError,
            LookupError,
            UnicodeError,
            TypeError,
            ValueError,
            pd.errors.EmptyDataError,
            pd.errors.ParserError,
        ) as loi:
            raise LoiNapDuLieuError(
                f"Khong doc duoc tep '{self._duong_dan}': {loi}"
            ) from loi

        cot_chuan = self.chuan_hoa_ten_cot(list(df.columns))
        if len(cot_chuan) != len(set(cot_chuan)):
            cot_trung = sorted({ten for ten in cot_chuan if cot_chuan.count(ten) > 1})
            raise LoiNapDuLieuError(
                f"Tep '{self._duong_dan}' co ten cot bi trung sau chuan hoa: {cot_trung}."
            )
        df.columns = cot_chuan
        return df

    def nap(self) -> pd.DataFrame:
        """Đọc tệp CSV, chuẩn hóa tên cột và kiểm tra cột bắt buộc.

        Trả về:
            Bảng dữ liệu thô; giá trị trong các ô được giữ nguyên.

        Ngoại lệ:
            LoiNapDuLieuError: Khi không tìm thấy, không đọc được tệp hoặc trùng tên cột.
            ThieuCotError: Khi thiếu cột bắt buộc.
        """
        df = self._doc_bang_tho()
        self.kiem_tra_cot_bat_buoc(df)
        logger.info("%r: nap %d dong, %d cot", self, len(df), len(df.columns))
        return df


def _chon_cot_bat_buoc(
    cot_hien_co: list[str],
    cau_hinh: CauHinhDuAn,
) -> list[str]:
    """Chọn danh sách cột bắt buộc (COVID hoặc Food) theo mức độ trùng khớp tên cột."""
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
    """Nạp một tệp CSV thành bảng dữ liệu, kiểm tra cột bắt buộc và không ghi tệp nào.

    Tham số:
        duong_dan: Đường dẫn tới tệp CSV nguồn.

    Trả về:
        Bảng dữ liệu thô với tên cột đã chuẩn hóa khoảng trắng.

    Ngoại lệ:
        LoiNapDuLieuError: Khi không tìm thấy hoặc không đọc được tệp.
        ThieuCotError: Khi tệp thiếu cột bắt buộc theo cấu hình.
        LoiCauHinhError: Khi không nạp được cau_hinh.yaml.
    """
    cau_hinh = tai_cau_hinh_mac_dinh()
    ma_hoa = cau_hinh.du_lieu_goc["doc_du_lieu"]["ma_hoa"]
    bo_nap = NapCsv(duong_dan=duong_dan, ma_hoa=ma_hoa)
    df = bo_nap._doc_bang_tho()
    cot_bat_buoc = _chon_cot_bat_buoc(list(df.columns), cau_hinh)
    bo_nap._cot_bat_buoc = bo_nap.chuan_hoa_ten_cot(cot_bat_buoc)
    bo_nap.kiem_tra_cot_bat_buoc(df)
    logger.info("%r: nap %d dong, %d cot", bo_nap, len(df), len(df.columns))
    return df

