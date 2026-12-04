"""Điểm vào dòng lệnh (CLI) và lớp điều phối toàn bộ quy trình phân tích."""

from __future__ import annotations

import argparse
import importlib
import json
import logging
import platform
import random
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pandas as pd

# Bo sung thu muc src/ vao sys.path theo duong dan tuong doi de import goi covid_19
THU_MUC_GOC = Path(__file__).resolve().parent
THU_MUC_SRC = THU_MUC_GOC / 'src'
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from covid_19.cau_hinh import CauHinhDuAn
from covid_19.lop_co_so import (
    KHOA_THONG_KE,
    BoLamSachCoSo,
    LoiDuAn,
    LoiNapDuLieuError,
)

if TYPE_CHECKING:
    from covid_19.bieu_do import BoVeBieuDo
    from covid_19.nap import NapCsv

logger = logging.getLogger('covid_19.chay')

CAC_GIAI_DOAN_HOP_LE: tuple[str, ...] = (
    'nap',
    'lam-sach',
    'phan-tich',
    'bieu-do',
    'tat-ca',
)


def _nap_lop_tu_goi(ten_module: str, ten_lop: str) -> Any:
    """Nạp động một lớp từ gói covid_19 khi chạy giai đoạn tương ứng.

    Tham số:
        ten_module: Đường dẫn mô-đun đầy đủ (ví dụ 'covid_19.nap').
        ten_lop: Tên lớp cần lấy trong mô-đun đó.

    Trả về:
        Đối tượng lớp Python tương ứng.

    Ngoại lệ:
        LoiDuAn: Khi mô-đun hoặc lớp của thành viên khác chưa được tích hợp.
    """
    try:
        module = importlib.import_module(ten_module)
        return getattr(module, ten_lop)
    except (ImportError, AttributeError) as exc:
        raise LoiDuAn(
            f"Mo-dun '{ten_module}' hoac lop '{ten_lop}' chua san sang: {exc}"
        ) from exc


def _chuyen_doi_json(gia_tri: Any) -> Any:
    """Chuyển đổi các kiểu mở rộng (Path, kiểu số NumPy) sang kiểu thuần Python cho JSON.

    Tham số:
        gia_tri: Đối tượng cần tuần tự hóa khi ghi tệp tom_tat.json.

    Trả về:
        Giá trị tương ứng có thể ghi bằng json.dump.

    Ngoại lệ:
        TypeError: Khi không hỗ trợ tuần tự hóa kiểu dữ liệu đầu vào.
    """
    if isinstance(gia_tri, Path):
        return gia_tri.as_posix()
    if hasattr(gia_tri, 'item'):
        return gia_tri.item()
    raise TypeError(f"Khong the tuan tu hoa kieu {type(gia_tri).__name__} sang JSON.")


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
        mode='w',
        encoding='utf-8',
    )
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)s | %(name)s | %(message)s'
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)


def co_dinh_hat_giong(seed: int) -> None:
    """Cố định hạt giống ngẫu nhiên cho thư viện chuẩn và NumPy (nếu có).

    Tham số:
        seed: Giá trị số nguyên seed đọc từ cau_hinh.yaml.
    """
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass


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
        nhom = self._cau_hinh.du_lieu_goc['du_an']['nhom']
        return (
            f"{self.__class__.__name__}("
            f"nhom={nhom!r}, seed={self._cau_hinh.seed!r}, "
            f"so_bo_nap={len(self._cac_bo_nap)}, "
            f"so_bo_lam_sach={len(self._cac_bo_lam_sach)})"
        )

    def _dam_bao_bo_nap(self) -> dict[str, NapCsv]:
        """Khởi tạo 2 bộ nạp COVID và Food từ nap.py nếu chưa có."""
        if 'covid' in self._cac_bo_nap and 'food' in self._cac_bo_nap:
            return self._cac_bo_nap

        lop_nap = _nap_lop_tu_goi('covid_19.nap', 'NapCsv')
        du_lieu = self._cau_hinh.du_lieu_goc
        duong_dan = du_lieu['duong_dan']
        ma_hoa = du_lieu['doc_du_lieu']['ma_hoa']
        cot_va_khoa = du_lieu['cot_va_khoa_ghep']

        if 'covid' not in self._cac_bo_nap:
            bo_nap_covid = lop_nap(
                duong_dan=Path(duong_dan['tep_covid_tho']),
                cot_bat_buoc=list(cot_va_khoa['cot_bat_buoc_covid']),
                ma_hoa=ma_hoa,
            )
            self._cac_bo_nap['covid'] = bo_nap_covid
            logger.info('Khoi tao bo nap COVID: %r', bo_nap_covid)

        if 'food' not in self._cac_bo_nap:
            bo_nap_food = lop_nap(
                duong_dan=Path(duong_dan['tep_food_tho']),
                cot_bat_buoc=list(cot_va_khoa['cot_bat_buoc_food']),
                ma_hoa=ma_hoa,
            )
            self._cac_bo_nap['food'] = bo_nap_food
            logger.info('Khoi tao bo nap Food: %r', bo_nap_food)

        return self._cac_bo_nap

    def _dam_bao_bo_lam_sach(self) -> dict[str, BoLamSachCoSo]:
        """Khởi tạo LamSachCovid và LamSachFood từ lam_sach.py nếu chưa có."""
        if 'covid' in self._cac_bo_lam_sach and 'food' in self._cac_bo_lam_sach:
            return self._cac_bo_lam_sach

        if 'covid' not in self._cac_bo_lam_sach:
            lop_ls_covid = _nap_lop_tu_goi('covid_19.lam_sach', 'LamSachCovid')
            bo_ls_covid = lop_ls_covid(self._cau_hinh)
            self._cac_bo_lam_sach['covid'] = bo_ls_covid
            logger.info('Khoi tao bo lam sach COVID: %r', bo_ls_covid)

        if 'food' not in self._cac_bo_lam_sach:
            lop_ls_food = _nap_lop_tu_goi('covid_19.lam_sach', 'LamSachFood')
            bo_ls_food = lop_ls_food(self._cau_hinh)
            self._cac_bo_lam_sach['food'] = bo_ls_food
            logger.info('Khoi tao bo lam sach Food: %r', bo_ls_food)

        return self._cac_bo_lam_sach

    def _dam_bao_bo_ve_bieu_do(self) -> BoVeBieuDo:
        """Khởi tạo BoVeBieuDo từ bieu_do.py nếu chưa có."""
        if self._bo_ve_bieu_do is None:
            lop_ve = _nap_lop_tu_goi('covid_19.bieu_do', 'BoVeBieuDo')
            self._bo_ve_bieu_do = lop_ve(self._cau_hinh)
            logger.info('Khoi tao bo ve bieu do: %r', self._bo_ve_bieu_do)
        return self._bo_ve_bieu_do

    def _doc_du_lieu_sach(self) -> pd.DataFrame:
        """Đọc bảng dữ liệu sạch từ đĩa khi chạy lẻ giai đoạn phan-tich hoặc bieu-do."""
        duong_dan_sach = self._cau_hinh.duong_dan_sach
        if not duong_dan_sach.is_file():
            raise LoiNapDuLieuError(
                f"Chua co tep du lieu sach tai '{duong_dan_sach}'. "
                'Hay chay giai doan lam-sach truoc.'
            )

        du_lieu = self._cau_hinh.du_lieu_goc
        ma_hoa = du_lieu['doc_du_lieu']['ma_hoa']
        cot_ngay = du_lieu['cot_va_khoa_ghep']['cot_nghiep_vu'].get('ngay', 'date')

        try:
            df_sach = pd.read_csv(duong_dan_sach, encoding=ma_hoa)
        except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
            raise LoiNapDuLieuError(
                f"Loi khi doc tep du lieu sach '{duong_dan_sach}': {exc}"
            ) from exc

        if cot_ngay in df_sach.columns:
            df_sach[cot_ngay] = pd.to_datetime(df_sach[cot_ngay], errors='coerce')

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
        logger.info('Bat dau giai doan nap du lieu tho.')
        cac_bo_nap = self._dam_bao_bo_nap()

        df_covid = cac_bo_nap['covid'].nap()
        df_food = cac_bo_nap['food'].nap()

        self._so_dong_tho = len(df_covid) + len(df_food)
        logger.info(
            'Hoan tat nap du lieu: COVID=%d dong (%s), Food=%d dong (%s), tong=%d dong.',
            len(df_covid),
            cac_bo_nap['covid'].ten_nguon,
            len(df_food),
            cac_bo_nap['food'].ten_nguon,
            self._so_dong_tho,
        )
        return {'covid': df_covid, 'food': df_food}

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
        logger.info('Bat dau giai doan lam sach du lieu.')
        if du_lieu_tho is None:
            du_lieu_tho = self.chay_nap()
        elif self._so_dong_tho == 0:
            self._so_dong_tho = len(du_lieu_tho['covid']) + len(du_lieu_tho['food'])

        cac_bo_ls = self._dam_bao_bo_lam_sach()
        df_covid_tho = du_lieu_tho['covid']
        df_food_tho = du_lieu_tho['food']

        df_covid_sach = cac_bo_ls['covid'].lam_sach(df_covid_tho)
        df_food_sach = cac_bo_ls['food'].lam_sach(df_food_tho)

        cac_bo_ls['covid'].thong_ke_lam_sach(df_covid_tho, df_covid_sach)
        cac_bo_ls['food'].thong_ke_lam_sach(df_food_tho, df_food_sach)
        tk_covid = cac_bo_ls['covid'].thong_ke_gan_nhat
        tk_food = cac_bo_ls['food'].thong_ke_gan_nhat
        self._thong_ke_lam_sach = {
            k: int(tk_covid.get(k, 0)) + int(tk_food.get(k, 0))
            for k in KHOA_THONG_KE
        }

        loai_covid = len(df_covid_tho) - len(df_covid_sach)
        loai_food = len(df_food_tho) - len(df_food_sach)
        logger.info(
            'Lam sach COVID: vao=%d, ra=%d, bi_loai=%d (khu trung/loc ngay/ngoai lai) | %r',
            len(df_covid_tho),
            len(df_covid_sach),
            loai_covid,
            cac_bo_ls['covid'],
        )
        logger.info(
            'Lam sach Food: vao=%d, ra=%d, bi_loai=%d (khu trung/thieu dinh duong) | %r',
            len(df_food_tho),
            len(df_food_sach),
            loai_food,
            cac_bo_ls['food'],
        )

        df_ghep = BoLamSachCoSo.hop_nhat_nguon(
            df_covid_sach, df_food_sach, self._cau_hinh
        )

        duong_dan = self._cau_hinh.du_lieu_goc['duong_dan']
        tep_tam = Path(duong_dan['tep_da_hop_nhat_tam'])
        tep_sach = self._cau_hinh.duong_dan_sach

        tep_tam.parent.mkdir(parents=True, exist_ok=True)
        tep_sach.parent.mkdir(parents=True, exist_ok=True)
        df_ghep.to_csv(tep_tam, index=False, encoding='utf-8')
        df_ghep.to_csv(tep_sach, index=False, encoding='utf-8')

        self._so_dong_sach = len(df_ghep)
        logger.info(
            "Hoan tat lam sach va luu '%s': so_dong_tho=%d, so_dong_sach=%d, thong_ke=%s.",
            tep_sach,
            self._so_dong_tho,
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
        logger.info('Bat dau giai doan phan tich du lieu.')
        if df_sach is None:
            df_sach = self._doc_du_lieu_sach()

        lop_phan_tich = _nap_lop_tu_goi('covid_19.phan_tich', 'BoPhanTichCovid')
        bo_pt = lop_phan_tich(df_sach, self._cau_hinh)
        logger.info(
            'Khoi tao phan tich: %r | so_dong=%d | so_quoc_gia=%d.',
            bo_pt,
            len(bo_pt),
            bo_pt.so_quoc_gia,
        )

        du_lieu = self._cau_hinh.du_lieu_goc
        thu_muc_bang = Path(du_lieu['duong_dan']['thu_muc_bang'])
        thu_muc_bang.mkdir(parents=True, exist_ok=True)

        cot_nhom = du_lieu['cot_va_khoa_ghep']['cot_tao_moi'][
            'nhom_thieu_dinh_duong'
        ]
        bang_1 = thu_muc_bang / 'b1_tong_hop_theo_nhom_dinh_duong.csv'
        bang_2 = thu_muc_bang / 'b2_nhom_ton_thuong_kep.csv'

        bo_pt.tong_hop([cot_nhom]).to_csv(bang_1, index=False, encoding='utf-8')
        bo_pt.xac_dinh_nhom_ton_thuong_kep().to_csv(
            bang_2, index=False, encoding='utf-8'
        )
        self._danh_sach_bang = [bang_1, bang_2]

        ket_qua = bo_pt.tra_loi_cau_hoi()
        logger.info(
            "Hoan tat phan tich: da luu %d bang CSV vao '%s'.",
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
        logger.info('Bat dau giai doan ve bieu do.')
        if df_sach is None:
            df_sach = self._doc_du_lieu_sach()

        thu_muc_hinh = Path(self._cau_hinh.du_lieu_goc['duong_dan']['thu_muc_hinh'])
        thu_muc_hinh.mkdir(parents=True, exist_ok=True)

        bo_ve = self._dam_bao_bo_ve_bieu_do()
        danh_sach_hinh = bo_ve.ve_tat_ca(df_sach, thu_muc_hinh)
        self._danh_sach_hinh = [Path(p) for p in danh_sach_hinh]
        logger.info(
            "Hoan tat ve %d bieu do vao '%s'.",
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
        du_an = du_lieu['du_an']
        tep_tom_tat = Path(du_lieu['duong_dan']['tep_tom_tat'])
        tep_tom_tat.parent.mkdir(parents=True, exist_ok=True)

        tom_tat: dict[str, Any] = {
            'nhom': du_an['nhom'],
            'thanh_vien': list(du_an['thanh_vien']),
            'cau_hoi': du_an['cau_hoi'],
            'nguon_du_lieu': list(du_lieu['doc_du_lieu']['nguon_du_lieu']),
            'so_dong_tho': int(self._so_dong_tho),
            'so_dong_sach': int(self._so_dong_sach),
            'thong_ke_lam_sach': dict(self._thong_ke_lam_sach),
            'ket_qua': ket_qua,
            'hinh': [p.as_posix() for p in self._danh_sach_hinh],
            'bang': [p.as_posix() for p in self._danh_sach_bang],
            'seed': self._cau_hinh.seed,
            'phien_ban_python': platform.python_version(),
            'thoi_gian_chay_giay': round(thoi_gian_chay_giay, 2),
        }

        with tep_tom_tat.open('w', encoding='utf-8') as f:
            json.dump(
                tom_tat,
                f,
                ensure_ascii=False,
                indent=2,
                default=_chuyen_doi_json,
            )

        logger.info("Da ghi tep tom tat JSON tai '%s'.", tep_tom_tat)
        return tep_tom_tat

    def chay_tat_ca(self) -> dict[str, object]:
        """Chạy trọn bộ 4 giai đoạn theo thứ tự và xuất ket_qua/tom_tat.json.

        Trả về:
            Từ điển kết quả trả lời câu hỏi phân tích.
        """
        bat_dau = time.perf_counter()

        du_lieu_tho = self.chay_nap()
        print('[xong] nap')

        df_sach = self.chay_lam_sach(du_lieu_tho)
        print('[xong] lam-sach')

        ket_qua = self.chay_phan_tich(df_sach)
        print('[xong] phan-tich')

        self.chay_bieu_do(df_sach)
        print('[xong] bieu-do')

        thoi_gian = time.perf_counter() - bat_dau
        self._ghi_tom_tat_json(ket_qua, thoi_gian)
        logger.info('Hoan tat toan bo quy trinh trong %.2f giay.', thoi_gian)
        return ket_qua


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Tạo bộ phân tích tham số dòng lệnh cho điểm vào chay.py.

    Trả về:
        Đối tượng ArgumentParser nhận hai tham số --giai-doan và --cau-hinh.
    """
    parser = argparse.ArgumentParser(
        description='Chay quy trinh phan tich du lieu COVID-19 va an ninh luong thuc.'
    )
    parser.add_argument(
        '--giai-doan',
        required=True,
        choices=CAC_GIAI_DOAN_HOP_LE,
        help='Giai doan can thuc thi trong quy trinh.',
    )
    parser.add_argument(
        '--cau-hinh',
        default='cau_hinh.yaml',
        help='Duong dan toi tep cau hinh YAML (mac dinh: cau_hinh.yaml).',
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
        tep_log = Path(cau_hinh.du_lieu_goc['duong_dan']['tep_nhat_ky'])
        thiet_lap_nhat_ky(tep_log)
        co_dinh_hat_giong(cau_hinh.seed)

        quy_trinh = QuyTrinhPhanTich(cau_hinh)
        logger.info(
            "Bat dau chay giai doan '%s' voi %r.",
            args.giai_doan,
            quy_trinh,
        )

        if args.giai_doan == 'nap':
            quy_trinh.chay_nap()
            print('[xong] nap')
        elif args.giai_doan == 'lam-sach':
            quy_trinh.chay_lam_sach()
            print('[xong] lam-sach')
        elif args.giai_doan == 'phan-tich':
            quy_trinh.chay_phan_tich()
            print('[xong] phan-tich')
        elif args.giai_doan == 'bieu-do':
            quy_trinh.chay_bieu_do()
            print('[xong] bieu-do')
        elif args.giai_doan == 'tat-ca':
            quy_trinh.chay_tat_ca()
            print('[xong] tat-ca')

        return 0
    except LoiDuAn as loi:
        if logging.getLogger().handlers:
            logger.error("Loi nghiep vu o giai doan '%s': %s", args.giai_doan, loi)
        print(f"[loi] {loi}", file=sys.stderr)
        return 1
    except Exception as loi:
        if logging.getLogger().handlers:
            logger.exception('Loi he thong khong mong muon')
        print(f"[loi] Loi khong mong muon: {loi}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())