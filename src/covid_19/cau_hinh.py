"""Quản lý đọc, kiểm tra và cung cấp cấu hình dự án từ tệp YAML."""

from __future__ import annotations

import copy
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from .lop_co_so import LoiCauHinhError

logger = logging.getLogger(__name__)

KHOI_BAT_BUOC: tuple[str, ...] = (
    "du_an",
    "duong_dan",
    "doc_du_lieu",
    "cot_va_khoa_ghep",
    "chuan_hoa_danh_muc",
    "lam_sach_covid",
    "lam_sach_food",
    "phan_tich",
    "bieu_do",
)

KHOA_DUONG_DAN_BAT_BUOC: tuple[str, ...] = (
    "raw_dir",
    "tep_covid_tho",
    "tep_food_tho",
    "tep_du_lieu_sach",
    "ket_qua_dir",
    "thu_muc_hinh",
    "thu_muc_bang",
    "tep_tom_tat",
    "tep_nhat_ky",
)

KIEU_GHEP_HOP_LE: frozenset[str] = frozenset({"left", "inner", "right", "outer"})
QUAN_HE_GHEP_HOP_LE: frozenset[str] = frozenset(
    {"one_to_one", "one_to_many", "many_to_one", "many_to_many"}
)
NHAN_NHOM_BAT_BUOC: tuple[str, ...] = ("thap", "trung_binh", "cao", "khong_ro")
COT_NGHIEP_VU_BAT_BUOC: tuple[str, ...] = (
    "ngay",
    "ma_iso",
    "tiem_du_lieu",
    "tu_vong_moi",
    "dan_so",
    "ty_le_1_mui_goc",
    "thieu_dinh_duong",
)
COT_TAO_MOI_BAT_BUOC: tuple[str, ...] = (
    "ty_le_tiem_du_lieu",
    "nhom_thieu_dinh_duong",
    "thang",
    "dat_moc_50pct",
    "ty_le_tu_vong_tren_100k",
)
DPI_TOI_THIEU: int = 150


class CauHinhDuAn:
    """Lớp quản lý đọc, kiểm tra và cung cấp tham số cấu hình từ cau_hinh.yaml."""

    def __init__(self, du_lieu_goc: dict[str, Any]) -> None:
        """Khởi tạo và kiểm tra tính hợp lệ của từ điển cấu hình.

        Tham số:
            du_lieu_goc: Từ điển cấu hình đọc từ tệp YAML hoặc dữ liệu kiểm thử.

        Ngoại lệ:
            LoiCauHinhError: Khi dữ liệu đầu vào không phải dict hoặc sai quy tắc.
        """
        if not isinstance(du_lieu_goc, dict):
            raise LoiCauHinhError("Du lieu cau hinh dau vao phai la kieu dict.")
        self.du_lieu_goc: dict[str, Any] = copy.deepcopy(du_lieu_goc)
        self.kiem_tra_hop_le()
        self.seed: int = int(self.du_lieu_goc["du_an"]["seed"])

    @classmethod
    def tu_tep_yaml(cls, duong_dan: str | Path) -> CauHinhDuAn:
        """Đọc tệp cấu hình YAML và khởi tạo đối tượng CauHinhDuAn.

        Tham số:
            duong_dan: Đường dẫn tới tệp cau_hinh.yaml.

        Trả về:
            Đối tượng CauHinhDuAn đã được kiểm tra hợp lệ.

        Ngoại lệ:
            LoiCauHinhError: Khi tệp không tồn tại, lỗi đọc hoặc sai cú pháp YAML.
        """
        if not isinstance(duong_dan, (str, Path)):
            raise LoiCauHinhError("Duong dan tep cau hinh phai la kieu str hoac Path.")
        path = Path(duong_dan)
        if not path.is_file():
            raise LoiCauHinhError(f"Khong tim thay tep cau hinh: '{path}'.")
        try:
            with path.open("r", encoding="utf-8-sig") as tep:
                du_lieu = yaml.safe_load(tep)
        except (OSError, yaml.YAMLError) as exc:
            raise LoiCauHinhError(
                f"Loi khi doc hoac phan tich tep YAML '{path}': {exc}"
            ) from exc
        if not isinstance(du_lieu, dict) or not du_lieu:
            raise LoiCauHinhError(
                f"Tep cau hinh '{path}' rong hoac khong phai tu dien hop le."
            )
        doi_tuong = cls(du_lieu)
        logger.info("Da nap tep cau hinh '%s': %r", path, doi_tuong)
        return doi_tuong

    def __repr__(self) -> str:
        """Trả về chuỗi mô tả ngắn gọn trạng thái cấu hình để ghi nhật ký.

        Trả về:
            Chuỗi chứa mã nhóm, giá trị seed và thư mục dữ liệu thô.
        """
        nhom = self.du_lieu_goc["du_an"]["nhom"]
        return (
            f"CauHinhDuAn(nhom={nhom!r}, seed={self.seed}, "
            f"duong_dan_tho={str(self.duong_dan_tho)!r})"
        )

    @property
    def duong_dan_tho(self) -> Path:
        """Trả về đường dẫn thư mục chứa dữ liệu thô.

        Trả về:
            Đối tượng Path trỏ tới thư mục dữ liệu thô trong cấu hình.
        """
        return Path(self.du_lieu_goc["duong_dan"]["raw_dir"])

    @property
    def duong_dan_sach(self) -> Path:
        """Trả về đường dẫn tệp dữ liệu sạch sau xử lý.

        Trả về:
            Đối tượng Path trỏ tới tệp dữ liệu sạch trong cấu hình.
        """
        return Path(self.du_lieu_goc["duong_dan"]["tep_du_lieu_sach"])

    @property
    def duong_dan_ket_qua(self) -> Path:
        """Trả về đường dẫn thư mục gốc chứa các kết quả đầu ra.

        Trả về:
            Đối tượng Path trỏ tới thư mục kết quả trong cấu hình.
        """
        return Path(self.du_lieu_goc["duong_dan"]["ket_qua_dir"])

    @property
    def anh_xa_quoc_gia(self) -> dict[str, str]:
        """Trả về bản sao bảng ánh xạ chuẩn hóa tên quốc gia.

        Trả về:
            Từ điển bản sao ánh xạ tên quốc gia từ nguồn COVID sang nguồn Food.
        """
        return dict(self.du_lieu_goc["chuan_hoa_danh_muc"]["anh_xa_ten_quoc_gia"])

    @staticmethod
    def _la_so(gia_tri: Any) -> bool:
        """Kiểm tra giá trị có phải số int hoặc float hợp lệ (loại trừ bool)."""
        return isinstance(gia_tri, (int, float)) and not isinstance(gia_tri, bool)

    @staticmethod
    def _kiem_tra_chuoi_khong_rong(ten_khoa: str, gia_tri: Any) -> str:
        """Kiểm tra giá trị là chuỗi không rỗng và trả về chuỗi đã cắt khoảng trắng."""
        if not isinstance(gia_tri, str) or not gia_tri.strip():
            raise LoiCauHinhError(f"Khoa '{ten_khoa}' phai la chuoi khong rong.")
        return gia_tri.strip()

    @classmethod
    def _kiem_tra_duong_dan_tuong_doi(cls, ten_khoa: str, gia_tri: Any) -> None:
        """Kiểm tra đường dẫn là chuỗi tương đối hợp lệ, không leo thư mục."""
        chuoi = cls._kiem_tra_chuoi_khong_rong(ten_khoa, gia_tri)
        path = Path(chuoi)
        if (
            path.is_absolute()
            or chuoi.startswith(("/", "\\"))
            or chuoi[1:2] == ":"
            or ".." in path.parts
        ):
            raise LoiCauHinhError(
                f"Duong dan '{ten_khoa}' phai la duong dan tuong doi an toan: '{gia_tri}'."
            )

    def _kiem_tra_du_an(self) -> None:
        """Kiểm tra khối thông tin dự án và tham số seed."""
        du_an = self.du_lieu_goc["du_an"]
        self._kiem_tra_chuoi_khong_rong("du_an.nhom", du_an.get("nhom"))
        self._kiem_tra_chuoi_khong_rong("du_an.cau_hoi", du_an.get("cau_hoi"))

        thanh_vien = du_an.get("thanh_vien")
        if not isinstance(thanh_vien, list) or not thanh_vien:
            raise LoiCauHinhError("Khoa 'du_an.thanh_vien' phai la list khong rong.")
        for chi_so, tv in enumerate(thanh_vien):
            self._kiem_tra_chuoi_khong_rong(f"du_an.thanh_vien[{chi_so}]", tv)

        seed = du_an.get("seed")
        if not isinstance(seed, int) or isinstance(seed, bool):
            raise LoiCauHinhError(
                "Khoa 'du_an.seed' phai la so nguyen (int) va khong phai bool."
            )

    def _kiem_tra_duong_dan(self) -> None:
        """Kiểm tra đủ các khóa đường dẫn bắt buộc và tính tương đối của đường dẫn."""
        duong_dan = self.du_lieu_goc["duong_dan"]
        for khoa in KHOA_DUONG_DAN_BAT_BUOC:
            if khoa not in duong_dan:
                raise LoiCauHinhError(f"Khoi 'duong_dan' thieu khoa bat buoc '{khoa}'.")
        for khoa, gia_tri in duong_dan.items():
            self._kiem_tra_duong_dan_tuong_doi(f"duong_dan.{khoa}", gia_tri)

    def _kiem_tra_doc_du_lieu(self) -> None:
        """Kiểm tra bảng mã đọc tệp và danh sách nguồn dữ liệu đầu vào."""
        doc_du_lieu = self.du_lieu_goc["doc_du_lieu"]
        self._kiem_tra_chuoi_khong_rong("doc_du_lieu.ma_hoa", doc_du_lieu.get("ma_hoa"))

        nguon_du_lieu = doc_du_lieu.get("nguon_du_lieu")
        if not isinstance(nguon_du_lieu, list) or not nguon_du_lieu:
            raise LoiCauHinhError(
                "Khoa 'doc_du_lieu.nguon_du_lieu' phai la list khong rong."
            )
        for chi_so, nguon in enumerate(nguon_du_lieu):
            if not isinstance(nguon, dict):
                raise LoiCauHinhError(
                    f"Phan tu thu {chi_so} trong 'nguon_du_lieu' phai la dict."
                )
            for truong in ("ten", "loai", "duong_dan"):
                if truong not in nguon:
                    raise LoiCauHinhError(
                        f"Phan tu thu {chi_so} trong 'nguon_du_lieu' thieu '{truong}'."
                    )
                self._kiem_tra_chuoi_khong_rong(
                    f"doc_du_lieu.nguon_du_lieu[{chi_so}].{truong}",
                    nguon[truong],
                )
            self._kiem_tra_duong_dan_tuong_doi(
                f"doc_du_lieu.nguon_du_lieu[{chi_so}].duong_dan",
                nguon["duong_dan"],
            )

    def _kiem_tra_cot_va_khoa(self) -> None:
        """Kiểm tra khóa ghép, kiểu ghép, danh sách cột và quy tắc chuẩn hóa tên."""
        cot_va_khoa = self.du_lieu_goc["cot_va_khoa_ghep"]
        self._kiem_tra_chuoi_khong_rong(
            "cot_va_khoa_ghep.khoa_trai_covid",
            cot_va_khoa.get("khoa_trai_covid"),
        )
        self._kiem_tra_chuoi_khong_rong(
            "cot_va_khoa_ghep.khoa_phai_food",
            cot_va_khoa.get("khoa_phai_food"),
        )

        kieu_ghep = cot_va_khoa.get("kieu_ghep")
        if kieu_ghep not in KIEU_GHEP_HOP_LE:
            raise LoiCauHinhError(
                f"Khoa 'kieu_ghep' khong hop le: '{kieu_ghep}'. "
                f"Chi chap nhan: {sorted(KIEU_GHEP_HOP_LE)}."
            )
        quan_he = cot_va_khoa.get("kiem_tra_quan_he")
        if quan_he not in QUAN_HE_GHEP_HOP_LE:
            raise LoiCauHinhError(
                f"Khoa 'kiem_tra_quan_he' khong hop le: '{quan_he}'. "
                f"Chi chap nhan: {sorted(QUAN_HE_GHEP_HOP_LE)}."
            )

        for khoa_list in (
            "cot_bat_buoc_covid",
            "cot_bat_buoc_food",
            "khoa_khu_trung_covid",
            "khoa_khu_trung_food",
        ):
            gia_tri_list = cot_va_khoa.get(khoa_list)
            if not isinstance(gia_tri_list, list) or not gia_tri_list:
                raise LoiCauHinhError(
                    f"Khoa 'cot_va_khoa_ghep.{khoa_list}' phai la list khong rong."
                )
            for chi_so, ten_cot in enumerate(gia_tri_list):
                self._kiem_tra_chuoi_khong_rong(
                    f"cot_va_khoa_ghep.{khoa_list}[{chi_so}]", ten_cot
                )

        for khoa_bo in ("cot_loai_bo_covid", "cot_loai_bo_food"):
            if khoa_bo in cot_va_khoa:
                if not isinstance(cot_va_khoa[khoa_bo], list):
                    raise LoiCauHinhError(
                        f"Khoa 'cot_va_khoa_ghep.{khoa_bo}' phai la kieu list."
                    )
                for chi_so, ten_cot in enumerate(cot_va_khoa[khoa_bo]):
                    self._kiem_tra_chuoi_khong_rong(
                        f"cot_va_khoa_ghep.{khoa_bo}[{chi_so}]", ten_cot
                    )

        for khoa_dict, khoa_con_bat_buoc in (
            ("cot_nghiep_vu", COT_NGHIEP_VU_BAT_BUOC),
            ("cot_tao_moi", COT_TAO_MOI_BAT_BUOC),
        ):
            gia_tri_dict = cot_va_khoa.get(khoa_dict)
            if not isinstance(gia_tri_dict, dict) or not gia_tri_dict:
                raise LoiCauHinhError(
                    f"Khoa 'cot_va_khoa_ghep.{khoa_dict}' phai la dict khong rong."
                )
            for khoa_con in khoa_con_bat_buoc:
                if khoa_con not in gia_tri_dict:
                    raise LoiCauHinhError(
                        f"Khoa 'cot_va_khoa_ghep.{khoa_dict}' thieu '{khoa_con}'."
                    )
                self._kiem_tra_chuoi_khong_rong(
                    f"cot_va_khoa_ghep.{khoa_dict}.{khoa_con}",
                    gia_tri_dict[khoa_con],
                )

        chuan_hoa = self.du_lieu_goc["chuan_hoa_danh_muc"]
        if not isinstance(chuan_hoa.get("anh_xa_ten_quoc_gia"), dict):
            raise LoiCauHinhError(
                "Khoa 'chuan_hoa_danh_muc.anh_xa_ten_quoc_gia' phai la dict."
            )
        if not isinstance(chuan_hoa.get("ky_tu_nhieu_can_xoa"), list):
            raise LoiCauHinhError(
                "Khoa 'chuan_hoa_danh_muc.ky_tu_nhieu_can_xoa' phai la list."
            )

    def _kiem_tra_lam_sach(self) -> dict[str, str]:
        """Kiểm tra khối ngưỡng làm sạch COVID và Food, trả về từ điển nhãn nhóm."""
        lam_sach_covid = self.du_lieu_goc["lam_sach_covid"]
        ngay_bd_raw = lam_sach_covid.get("ngay_bat_dau")
        ngay_kt_raw = lam_sach_covid.get("ngay_ket_thuc")
        if ngay_bd_raw is None or ngay_kt_raw is None:
            raise LoiCauHinhError(
                "Khoi 'lam_sach_covid' thieu 'ngay_bat_dau' hoac 'ngay_ket_thuc'."
            )
        try:
            ngay_bd = datetime.strptime(str(ngay_bd_raw).strip(), "%Y-%m-%d")
            ngay_kt = datetime.strptime(str(ngay_kt_raw).strip(), "%Y-%m-%d")
        except ValueError as exc:
            raise LoiCauHinhError(
                "Ngay trong 'lam_sach_covid' phai dung dinh dang YYYY-MM-DD."
            ) from exc
        if ngay_bd > ngay_kt:
            raise LoiCauHinhError(
                f"ngay_bat_dau ({ngay_bd_raw}) khong duoc lon hon "
                f"ngay_ket_thuc ({ngay_kt_raw})."
            )
        for khoa_so in (
            "new_deaths_toi_thieu",
            "ty_le_tiem_toi_thieu",
            "ty_le_tiem_toi_da",
        ):
            if not self._la_so(lam_sach_covid.get(khoa_so)):
                raise LoiCauHinhError(
                    f"Khoa 'lam_sach_covid.{khoa_so}' phai la so (int/float)."
                )
        ty_le_min = lam_sach_covid["ty_le_tiem_toi_thieu"]
        ty_le_max = lam_sach_covid["ty_le_tiem_toi_da"]
        if not (0 <= ty_le_min < ty_le_max <= 100):
            raise LoiCauHinhError(
                "'ty_le_tiem_toi_thieu' va 'ty_le_tiem_toi_da' phai thuoc [0, 100] "
                "va toi thieu < toi da."
            )

        lam_sach_food = self.du_lieu_goc["lam_sach_food"]
        self._kiem_tra_chuoi_khong_rong(
            "lam_sach_food.chuoi_nguong_thap",
            lam_sach_food.get("chuoi_nguong_thap"),
        )
        gt_thay_the = lam_sach_food.get("gia_tri_thay_the_nguong_thap")
        if not self._la_so(gt_thay_the) or not (0 <= gt_thay_the <= 100):
            raise LoiCauHinhError(
                "Khoa 'lam_sach_food.gia_tri_thay_the_nguong_thap' phai la so trong [0, 100]."
            )
        if not isinstance(
            lam_sach_food.get("loai_thieu_dinh_duong_null_khi_phan_nhom"), bool
        ):
            raise LoiCauHinhError(
                "Khoa 'loai_thieu_dinh_duong_null_khi_phan_nhom' phai la bool."
            )
        nguong_thap = lam_sach_food.get("nguong_dinh_duong_thap")
        nguong_cao = lam_sach_food.get("nguong_dinh_duong_cao")
        if not self._la_so(nguong_thap) or not self._la_so(nguong_cao):
            raise LoiCauHinhError(
                "'nguong_dinh_duong_thap' va 'nguong_dinh_duong_cao' phai la so."
            )
        if not (0 <= nguong_thap < nguong_cao <= 100):
            raise LoiCauHinhError(
                "'nguong_dinh_duong_thap' va 'nguong_dinh_duong_cao' phai thuoc [0, 100] "
                "va nguong thap < nguong cao."
            )
        nhan_nhom = lam_sach_food.get("nhan_nhom")
        if not isinstance(nhan_nhom, dict):
            raise LoiCauHinhError("Khoa 'lam_sach_food.nhan_nhom' phai la dict.")
        for khoa_nhan in NHAN_NHOM_BAT_BUOC:
            if khoa_nhan not in nhan_nhom:
                raise LoiCauHinhError(
                    f"Khoa 'lam_sach_food.nhan_nhom' thieu '{khoa_nhan}'."
                )
            self._kiem_tra_chuoi_khong_rong(
                f"lam_sach_food.nhan_nhom.{khoa_nhan}",
                nhan_nhom[khoa_nhan],
            )
        return nhan_nhom

    def _kiem_tra_phan_tich_va_bieu_do(self, nhan_nhom: dict[str, str]) -> None:
        """Kiểm tra khối tham số phân tích và khối cấu hình vẽ biểu đồ."""
        phan_tich = self.du_lieu_goc["phan_tich"]
        moc_bao_phu = phan_tich.get("moc_bao_phu_muc_tieu_pct")
        if not self._la_so(moc_bao_phu) or not (0 < moc_bao_phu <= 100):
            raise LoiCauHinhError(
                "'moc_bao_phu_muc_tieu_pct' phai la so trong khoang (0, 100]."
            )
        he_so_tu_vong = phan_tich.get("he_so_tu_vong_dan_so")
        if not self._la_so(he_so_tu_vong) or he_so_tu_vong <= 0:
            raise LoiCauHinhError("'he_so_tu_vong_dan_so' phai la so duong (> 0).")

        bieu_do = self.du_lieu_goc["bieu_do"]
        dpi = bieu_do.get("dpi")
        if not isinstance(dpi, int) or isinstance(dpi, bool) or dpi < DPI_TOI_THIEU:
            raise LoiCauHinhError(
                f"Khoa 'bieu_do.dpi' phai la so nguyen >= {DPI_TOI_THIEU}."
            )
        dinh_dang = self._kiem_tra_chuoi_khong_rong(
            "bieu_do.dinh_dang", bieu_do.get("dinh_dang")
        )
        if dinh_dang.lstrip(".").lower() != "png":
            raise LoiCauHinhError(
                f"Khoa 'bieu_do.dinh_dang' phai la 'png' theo Muc 5.7: '{dinh_dang}'."
            )
        if "top_n_ton_thuong_kep" in bieu_do:
            top_n = bieu_do["top_n_ton_thuong_kep"]
            if not isinstance(top_n, int) or isinstance(top_n, bool) or top_n <= 0:
                raise LoiCauHinhError(
                    "Khoa 'bieu_do.top_n_ton_thuong_kep' phai la so nguyen duong (> 0)."
                )
        if "ten_tep_bieu_do" in bieu_do:
            ten_tep = bieu_do["ten_tep_bieu_do"]
            if not isinstance(ten_tep, dict) or not ten_tep:
                raise LoiCauHinhError(
                    "Khoa 'bieu_do.ten_tep_bieu_do' phai la dict khong rong."
                )
            for k_ten, v_ten in ten_tep.items():
                self._kiem_tra_chuoi_khong_rong(
                    f"bieu_do.ten_tep_bieu_do.{k_ten}", v_ten
                )
        kich_thuoc = bieu_do.get("kich_thuoc_mac_dinh")
        if (
            not isinstance(kich_thuoc, list)
            or len(kich_thuoc) != 2
            or not all(self._la_so(gt) and gt > 0 for gt in kich_thuoc)
        ):
            raise LoiCauHinhError(
                "'bieu_do.kich_thuoc_mac_dinh' phai la list gom dung 2 so duong."
            )
        phong_chu = bieu_do.get("phong_chu_co")
        if not self._la_so(phong_chu) or phong_chu <= 0:
            raise LoiCauHinhError("'bieu_do.phong_chu_co' phai la so duong (> 0).")

        bang_mau = bieu_do.get("bang_mau_nhom")
        if not isinstance(bang_mau, dict):
            raise LoiCauHinhError("Khoa 'bieu_do.bang_mau_nhom' phai la dict.")
        for nhan in nhan_nhom.values():
            if nhan not in bang_mau:
                raise LoiCauHinhError(
                    f"'bieu_do.bang_mau_nhom' thieu mau cho nhan '{nhan}'."
                )
            self._kiem_tra_chuoi_khong_rong(
                f"bieu_do.bang_mau_nhom.{nhan}",
                bang_mau[nhan],
            )

    def kiem_tra_hop_le(self) -> None:
        """Kiểm tra đầy đủ cấu trúc khóa, đường dẫn tương đối và ngưỡng cấu hình.

        Ngoại lệ:
            LoiCauHinhError: Khi thiếu khóa bắt buộc, sai kiểu, dùng đường dẫn
                tuyệt đối hoặc các ngưỡng cấu hình mâu thuẫn nhau.
        """
        for khoi in KHOI_BAT_BUOC:
            if khoi not in self.du_lieu_goc or not isinstance(
                self.du_lieu_goc[khoi], dict
            ):
                raise LoiCauHinhError(
                    f"Thieu hoac sai dinh dang khoi bat buoc '{khoi}' (phai la dict)."
                )
        self._kiem_tra_du_an()
        self._kiem_tra_duong_dan()
        self._kiem_tra_doc_du_lieu()
        self._kiem_tra_cot_va_khoa()
        nhan_nhom = self._kiem_tra_lam_sach()
        self._kiem_tra_phan_tich_va_bieu_do(nhan_nhom)


def tai_cau_hinh_mac_dinh() -> CauHinhDuAn:
    """Đọc đối tượng CauHinhDuAn từ cau_hinh.yaml tại thư mục làm việc hoặc gốc dự án.

    Trả về:
        Đối tượng CauHinhDuAn đã được kiểm tra tính hợp lệ.

    Ngoại lệ:
        LoiCauHinhError: Khi không tìm thấy hoặc tệp cấu hình không hợp lệ.
    """
    duong_dan = Path("cau_hinh.yaml")
    if not duong_dan.is_file():
        duong_dan = Path(__file__).resolve().parents[2] / "cau_hinh.yaml"
    return CauHinhDuAn.tu_tep_yaml(duong_dan)

