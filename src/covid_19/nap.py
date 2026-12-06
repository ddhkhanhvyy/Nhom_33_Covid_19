"""Lớp và hàm nạp dữ liệu thô từ tệp CSV."""


from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from .lop_co_so import LoiNapDuLieuError, ThieuCotError

logger = logging.getLogger(__name__)


class NapCsv:
    """Nạp và kiểm tra tính hợp lệ ban đầu của tệp dữ liệu CSV.

    Thuộc tính:
        duong_dan: Đường dẫn tới tệp CSV nguồn.
        cot_bat_buoc: Danh sách tên cột bắt buộc sau chuẩn hóa.
        ma_hoa: Bảng mã ký tự khi đọc tệp CSV (mặc định 'utf-8-sig').
    """
    def __init__(self, 
                 duong_dan: Path | str, 
                 cot_bat_buoc: list[str] | None = None, 
                 ma_hoa: str = 'utf-8-sig') -> None:
        """Khởi tạo bộ nạp cho một tệp CSV.

        Tham số:
            duong_dan: Đường dẫn tới tệp CSV nguồn.
            cot_bat_buoc: Danh sách tên cột bắt buộc phải có sau chuẩn hóa, 
            None nghĩa là không yêu cầu cột nào.
            ma_hoa: Bảng mã ký tự khi đọc tệp CSV (mặc định 'utf-8-sig').
        """
        self._duong_dan = Path(duong_dan)
        self._cot_bat_buoc = cot_bat_buoc or []
        self.ma_hoa = ma_hoa

    def __repr__(self) ->str:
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
        """Chuẩn hóa tên cột: loại bỏ khoảng trắng đầu/cuối.

        Tham số:
            cot: Danh sách tên cột cần chuẩn hóa.

        Trả về:
            Danh sách tên cột đã chuẩn hóa theo thứ tự cũ.
        """
        return [" ".join(str(ten).split()) for ten in cot]

    def kiem_tra_tep_ton_tai(self) -> None:
        """Kiểm tra xem tệp CSV có tồn tại hay không.

        Ngoại lệ:
            LoiNapDuLieuError: Nếu tệp không tồn tại hoặc đường dẫn là thư mục.
        """
        if not self._duong_dan.is_file():
            raise LoiNapDuLieuError(f"Khong tim thay tep nguon: '{self._duong_dan}'.")

    def kiem_tra_cot_bat_buoc(self, df: pd.DataFrame) -> None:
        """Kiểm tra bảng có đủ các cột bắt buộc.
        
        Tham số:
            df: Bảng dữ liệu vừa đọc.
        
        Ngoại lệ:
            ThieuCotError: Khi thiếu ít nhất 1 cột bắt buộc.
        """
        cot_thieu = [cot for cot in self._cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise ThieuCotError(f"Tep '{self._duong_dan}' thieu cot bat buoc: {cot_thieu}.")

    def nap(self) -> pd.DataFrame:
        """Đọc tệp CSV, chuẩn hóa tên cột và kiểm tra cột bắt buộc.
            
        Trả về:
            Bảng dữ liệu thô; giá trị trong các ô được giữ nguyên.
            
        Ngoại lệ:
            LoiNapDuLieuError: Khi không tìm thấy hoặc không đọc được tệp.
            ThieuCotError: Khi thiếu cột bắt buộc.
        """
        self.kiem_tra_tep_ton_tai()
        try:
            df = pd.read_csv(self._duong_dan, encoding=self.ma_hoa)
        except (
            OSError,
            LookupError,
            UnicodeDecodeError,
            pd.errors.EmptyDataError,
            pd.errors.ParserError,
        ) as loi:
            raise LoiNapDuLieuError(f"Khong doc duoc tep '{self._duong_dan}': {loi}") from loi

        df.columns = self.chuan_hoa_ten_cot(list(df.columns))
        self.kiem_tra_cot_bat_buoc(df)
        logger.info("%r: nap %d dong, %d cot", self, len(df), len(df.columns))
        return df
    
def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nạp một tệp CSV thành bảng dữ liệu, không ghi tệp nào.

    Tham số:
        duong_dan: Đường dẫn tới tệp CSV nguồn.
        
    Trả về:
        Bảng dữ liệu thô với tên cột đã bỏ khoảng trắng thừa.
        
    Ngoại lệ:
        LoiNapDuLieuError: Khi không tìm thấy hoặc không đọc được tệp.
    """
    return NapCsv(duong_dan).nap()
