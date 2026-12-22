"""Lớp trực quan hóa dữ liệu COVID-19 và an ninh lương thực toàn cầu."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .cau_hinh import CauHinhDuAn, tai_cau_hinh_mac_dinh
from .lop_co_so import DuLieuRongError, LoiNapDuLieuError, ThieuCotError
from .phan_tich import BoPhanTichCovid

logger = logging.getLogger(__name__)


class BoVeBieuDo:
    """Lớp dựng và xuất các biểu đồ phân tích ra tệp hình PNG độ phân giải cao."""

    def __init__(self, cau_hinh: CauHinhDuAn) -> None:
        """Khởi tạo bộ vẽ biểu đồ với cấu hình màu sắc, kích thước và DPI dùng chung.

        Tham số:
            cau_hinh: Đối tượng CauHinhDuAn đã kiểm tra hợp lệ.
        """
        self._cau_hinh = cau_hinh
        bd_cfg = self._cau_hinh.du_lieu_goc["bieu_do"]
        self._dpi: int = int(bd_cfg["dpi"])
        self._dinh_dang: str = str(bd_cfg["dinh_dang"]).lstrip(".")
        self._kich_thuoc: tuple[float, float] = (
            float(bd_cfg["kich_thuoc_mac_dinh"][0]),
            float(bd_cfg["kich_thuoc_mac_dinh"][1]),
        )
        self._co_chu: int = int(bd_cfg["phong_chu_co"])
        self._bang_mau: dict[str, str] = dict(bd_cfg["bang_mau_nhom"])
        self._top_n_kep: int = int(bd_cfg.get("top_n_ton_thuong_kep", 15))
        ten_tep_mac_dinh = {
            "so_sanh_bao_phu": "h1_so_sanh_bao_phu_vac_xin",
            "dien_bien_theo_thang": "h2_dien_bien_theo_thang",
            "tuong_quan_dinh_duong_tu_vong": "h3_tuong_quan_dinh_duong_tu_vong",
            "nhom_ton_thuong_kep": "h4_nhom_ton_thuong_kep",
        }
        ten_tep_cfg = bd_cfg.get("ten_tep_bieu_do") or {}
        self._ten_tep: dict[str, str] = {**ten_tep_mac_dinh, **ten_tep_cfg}

        ghep = self._cau_hinh.du_lieu_goc["cot_va_khoa_ghep"]
        self._khoa_quoc_gia: str = ghep["khoa_trai_covid"]
        self._cot_nv: dict[str, str] = ghep["cot_nghiep_vu"]
        self._cot_moi: dict[str, str] = ghep["cot_tao_moi"]

        food_cfg = self._cau_hinh.du_lieu_goc["lam_sach_food"]
        self._nhan_nhom: dict[str, str] = dict(food_cfg["nhan_nhom"])
        self._loai_khong_ro: bool = bool(
            food_cfg["loai_thieu_dinh_duong_null_khi_phan_nhom"]
        )
        self._nguong_thap: float = float(food_cfg["nguong_dinh_duong_thap"])
        self._nguong_cao: float = float(food_cfg["nguong_dinh_duong_cao"])

        pt_cfg = self._cau_hinh.du_lieu_goc["phan_tich"]
        self._moc_bao_phu: float = float(pt_cfg["moc_bao_phu_muc_tieu_pct"])
        self._he_so_tu_vong: float = float(pt_cfg["he_so_tu_vong_dan_so"])

    def __repr__(self) -> str:
        """Trả về chuỗi biểu diễn trạng thái bộ vẽ biểu đồ để ghi nhật ký.

        Trả về:
            Chuỗi gồm tên lớp, độ phân giải DPI, định dạng và kích thước mặc định.
        """
        return (
            f"{self.__class__.__name__}("
            f"dpi={self._dpi}, dinh_dang={self._dinh_dang!r}, "
            f"kich_thuoc={self._kich_thuoc})"
        )

    @staticmethod
    def _kiem_tra_dau_vao(df: pd.DataFrame, thu_muc_ra: Path) -> Path:
        """Kiểm tra bảng không rỗng, đường dẫn hợp lệ và tạo sẵn thư mục đầu ra."""
        if df is None or df.empty or bool(df.isna().all().all()):
            raise DuLieuRongError("Bang du lieu ve bieu do rong hoac toan NaN.")
        if not isinstance(thu_muc_ra, (str, Path)) or not str(thu_muc_ra).strip():
            raise LoiNapDuLieuError("Thu muc dau ra phai la chuoi hoac Path hop le.")
        duong_dan = Path(thu_muc_ra)
        try:
            duong_dan.mkdir(parents=True, exist_ok=True)
        except (OSError, ValueError) as exc:
            raise LoiNapDuLieuError(
                f"Khong the tao thu muc dau ra '{duong_dan}': {exc}"
            ) from exc
        return duong_dan

    def _danh_sach_nhom_hien_thi(self) -> list[str]:
        """Trả về thứ tự các nhóm thiếu dinh dưỡng cần vẽ theo cấu hình."""
        nhom = [
            self._nhan_nhom["thap"],
            self._nhan_nhom["trung_binh"],
            self._nhan_nhom["cao"],
        ]
        if not self._loai_khong_ro:
            nhom.append(self._nhan_nhom["khong_ro"])
        return nhom

    @staticmethod
    def _tao_figure(kich_thuoc: tuple[float, float]) -> Figure:
        """Tạo đối tượng Figure gắn FigureCanvasAgg mà không gây tác dụng phụ pyplot."""
        fig = Figure(figsize=kich_thuoc)
        FigureCanvasAgg(fig)
        return fig

    @staticmethod
    def _dinh_dang_khoang_thang(cac_thang: list[str]) -> str:
        """Tạo chuỗi khoảng thời gian (MM/YYYY - MM/YYYY) động từ danh sách tháng."""
        if not cac_thang:
            return ""

        def _doi_dinh_dang(thang_iso: str) -> str:
            phan = thang_iso.split("-")
            if len(phan) == 2:
                return f"{phan[1]}/{phan[0]}"
            return thang_iso

        return f" ({_doi_dinh_dang(cac_thang[0])} - {_doi_dinh_dang(cac_thang[-1])})"

    def _ve_so_sanh_tu_phan_tich(
        self,
        bo_pt: BoPhanTichCovid,
        thu_muc: Path,
    ) -> Path:
        """Dựng biểu đồ h1 từ đối tượng BoPhanTichCovid đã khởi tạo sẵn."""
        cot_nhom = self._cot_moi["nhom_thieu_dinh_duong"]
        bang = bo_pt.tong_hop([cot_nhom])

        nhom_ve = self._danh_sach_nhom_hien_thi()
        bang = bang[bang[cot_nhom].isin(nhom_ve)].reset_index(drop=True)

        duong_dan = thu_muc / f"{self._ten_tep['so_sanh_bao_phu']}.{self._dinh_dang}"
        with matplotlib.rc_context({"font.size": self._co_chu}):
            fig = self._tao_figure((self._kich_thuoc[0] * 1.2, self._kich_thuoc[1]))
            try:
                ax1, ax2 = fig.subplots(1, 2)
                if bang.empty:
                    for ax in (ax1, ax2):
                        ax.text(
                            0.5,
                            0.5,
                            "Khong co du lieu nhom de hien thi",
                            ha="center",
                            va="center",
                            transform=ax.transAxes,
                        )
                else:
                    nhan_truc = bang[cot_nhom].tolist()
                    mau_sac = [self._bang_mau.get(n, "#666666") for n in nhan_truc]
                    vi_tri = np.arange(len(nhan_truc))

                    gia_tri_1 = (
                        bang["ty_le_tiem_du_lieu_trung_binh"].fillna(0.0).to_numpy()
                    )
                    cot_1 = ax1.bar(
                        vi_tri, gia_tri_1, color=mau_sac, edgecolor="#333333"
                    )
                    ax1.axhline(
                        self._moc_bao_phu,
                        color="#333333",
                        linestyle="--",
                        linewidth=1.2,
                        label=f"Moc muc tieu ({self._moc_bao_phu:.0f}%)",
                    )
                    ax1.set_xticks(vi_tri)
                    ax1.set_xticklabels(nhan_truc, rotation=15, ha="right")
                    ax1.legend(loc="upper right")
                    for bar, val in zip(cot_1, gia_tri_1):
                        ax1.text(
                            bar.get_x() + bar.get_width() / 2,
                            val + 1.5,
                            f"{val:.1f}%",
                            ha="center",
                            va="bottom",
                        )

                    gia_tri_2 = bang["ty_le_dat_moc_50pct"].fillna(0.0).to_numpy()
                    cot_2 = ax2.bar(
                        vi_tri,
                        gia_tri_2,
                        color=mau_sac,
                        edgecolor="#333333",
                        label=nhan_truc,
                    )
                    ax2.set_xticks(vi_tri)
                    ax2.set_xticklabels(nhan_truc, rotation=15, ha="right")
                    ax2.legend(title="Nhom thieu dinh duong", loc="upper right")
                    for bar, val, n_qg in zip(cot_2, gia_tri_2, bang["so_quoc_gia"]):
                        ax2.text(
                            bar.get_x() + bar.get_width() / 2,
                            val + 1.5,
                            f"{val:.1f}%\n(n={int(n_qg)})",
                            ha="center",
                            va="bottom",
                        )

                ax1.set_title("Ty le tiem du lieu trung binh theo nhom")
                ax1.set_xlabel("Nhom ty le thieu dinh duong")
                ax1.set_ylabel("Ty le bao phu tiem du lieu (%)")
                ax1.set_ylim(0, 105)
                ax1.grid(axis="y", linestyle=":", alpha=0.6)

                ax2.set_title(
                    f"Ty le quoc gia dat moc {self._moc_bao_phu:.0f}% tiem du lieu"
                )
                ax2.set_xlabel("Nhom ty le thieu dinh duong")
                ax2.set_ylabel("Ty le quoc gia dat moc (%)")
                ax2.set_ylim(0, 115)
                ax2.grid(axis="y", linestyle=":", alpha=0.6)

                fig.suptitle(
                    "So sanh bao phu vac xin COVID-19 theo muc do thieu dinh duong",
                    fontweight="bold",
                )
                fig.tight_layout()
                fig.savefig(duong_dan, dpi=self._dpi, bbox_inches="tight")
            finally:
                fig.clear()

        logger.info("%r: da xuat bieu do '%s'.", self, duong_dan)
        return duong_dan

    def ve_so_sanh_bao_phu_vac_xin(
        self,
        df: pd.DataFrame,
        thu_muc_ra: Path,
    ) -> Path:
        """Vẽ biểu đồ cột so sánh tỷ lệ bao phủ tiêm đủ liều và tỷ lệ đạt mốc 50%.

        Tham số:
            df: Bảng dữ liệu sạch đã hợp nhất.
            thu_muc_ra: Thư mục lưu tệp ảnh PNG đầu ra.

        Trả về:
            Đường dẫn tệp PNG đã lưu.

        Ngoại lệ:
            LoiNapDuLieuError: Khi thư mục đầu ra không hợp lệ hoặc không thể tạo.
            DuLieuRongError: Khi bảng dữ liệu rỗng hoặc cột bắt buộc toàn NaN.
            ThieuCotError: Khi bảng thiếu các cột bắt buộc để tổng hợp và vẽ biểu đồ.
        """
        thu_muc = self._kiem_tra_dau_vao(df, thu_muc_ra)
        bo_pt = BoPhanTichCovid(df, self._cau_hinh)
        return self._ve_so_sanh_tu_phan_tich(bo_pt, thu_muc)

    def ve_dien_bien_theo_thang(
        self,
        df: pd.DataFrame,
        thu_muc_ra: Path,
    ) -> Path:
        """Vẽ biểu đồ đường diễn biến tỷ lệ tiêm đủ liều theo từng tháng của các nhóm.

        Tham số:
            df: Bảng dữ liệu sạch có cột tháng và nhóm thiếu dinh dưỡng.
            thu_muc_ra: Thư mục lưu tệp ảnh PNG đầu ra.

        Trả về:
            Đường dẫn tệp PNG đã lưu.

        Ngoại lệ:
            LoiNapDuLieuError: Khi thư mục đầu ra không hợp lệ hoặc không thể tạo.
            DuLieuRongError: Khi bảng rỗng hoặc cột bắt buộc (quốc gia, tháng, tỷ lệ tiêm) toàn NaN.
            ThieuCotError: Khi bảng thiếu cột cần thiết để vẽ diễn biến theo tháng.
        """
        thu_muc = self._kiem_tra_dau_vao(df, thu_muc_ra)

        cot_thang = self._cot_moi["thang"]
        cot_nhom = self._cot_moi["nhom_thieu_dinh_duong"]
        cot_tiem_du = self._cot_moi["ty_le_tiem_du_lieu"]

        cot_can = [self._khoa_quoc_gia, cot_thang, cot_nhom, cot_tiem_du]
        cot_thieu = [c for c in cot_can if c not in df.columns]
        if cot_thieu:
            raise ThieuCotError(
                f"Khong the ve dien bien theo thang vi thieu cot: {cot_thieu}."
            )
        cot_toan_nan = [
            c
            for c in [self._khoa_quoc_gia, cot_thang, cot_tiem_du]
            if bool(df[c].isna().all())
        ]
        if cot_toan_nan:
            raise DuLieuRongError(
                f"Khong the ve dien bien theo thang vi cot toan NaN: {cot_toan_nan}."
            )

        tam = df.copy()
        nhan_kr = self._nhan_nhom["khong_ro"]
        if (
            isinstance(tam[cot_nhom].dtype, pd.CategoricalDtype)
            and nhan_kr not in tam[cot_nhom].cat.categories
        ):
            tam[cot_nhom] = tam[cot_nhom].cat.add_categories([nhan_kr])
        tam[cot_nhom] = tam[cot_nhom].fillna(nhan_kr)

        theo_qg_thang = tam.groupby(
            [cot_thang, cot_nhom, self._khoa_quoc_gia],
            as_index=False,
            observed=False,
        )[cot_tiem_du].max()
        theo_thang = (
            theo_qg_thang.groupby(
                [cot_thang, cot_nhom],
                as_index=False,
                observed=False,
            )[cot_tiem_du]
            .mean()
            .sort_values(cot_thang)
        )

        nhom_ve = self._danh_sach_nhom_hien_thi()
        theo_thang_ve = theo_thang[theo_thang[cot_nhom].isin(nhom_ve)]
        cac_thang = sorted(
            theo_thang_ve[cot_thang].dropna().astype(str).unique().tolist()
        )
        chi_so_thang = {thang: idx for idx, thang in enumerate(cac_thang)}
        duong_dan = (
            thu_muc / f"{self._ten_tep['dien_bien_theo_thang']}.{self._dinh_dang}"
        )

        with matplotlib.rc_context({"font.size": self._co_chu}):
            fig = self._tao_figure(self._kich_thuoc)
            try:
                ax = fig.subplots()
                for nhom in nhom_ve:
                    du_lieu_nhom = theo_thang_ve[theo_thang_ve[cot_nhom] == nhom]
                    if du_lieu_nhom.empty:
                        continue
                    vi_tri_x = du_lieu_nhom[cot_thang].astype(str).map(chi_so_thang)
                    ax.plot(
                        vi_tri_x,
                        du_lieu_nhom[cot_tiem_du],
                        marker="o",
                        linewidth=2.2,
                        label=nhom,
                        color=self._bang_mau.get(nhom, "#666666"),
                    )

                ax.axhline(
                    self._moc_bao_phu,
                    color="#333333",
                    linestyle="--",
                    linewidth=1.2,
                    label=f"Moc muc tieu ({self._moc_bao_phu:.0f}%)",
                )
                khoang_thang = self._dinh_dang_khoang_thang(cac_thang)
                ax.set_title(
                    f"Dien bien ty le bao phu tiem du lieu theo thang{khoang_thang}",
                    fontweight="bold",
                )
                ax.set_xlabel("Thang (YYYY-MM)")
                ax.set_ylabel("Ty le bao phu tiem du lieu trung binh (%)")
                ax.set_ylim(0, 100)
                if cac_thang:
                    ax.set_xticks(range(len(cac_thang)))
                    ax.set_xticklabels(cac_thang, rotation=45, ha="right")
                ax.grid(True, linestyle=":", alpha=0.6)
                ax.legend(title="Nhom thieu dinh duong", loc="upper left")
                fig.tight_layout()
                fig.savefig(duong_dan, dpi=self._dpi, bbox_inches="tight")
            finally:
                fig.clear()

        logger.info("%r: da xuat bieu do '%s'.", self, duong_dan)
        return duong_dan

    def _ve_tuong_quan_tu_phan_tich(
        self,
        bo_pt: BoPhanTichCovid,
        df: pd.DataFrame,
        thu_muc: Path,
    ) -> Path:
        """Dựng biểu đồ h3 từ đối tượng BoPhanTichCovid đã khởi tạo sẵn."""
        cot_thieu_dd = self._cot_nv["thieu_dinh_duong"]
        cot_nhom = self._cot_moi["nhom_thieu_dinh_duong"]
        cot_tv_100k = self._cot_moi["ty_le_tu_vong_tren_100k"]

        if cot_thieu_dd not in df.columns:
            raise ThieuCotError(
                f"Khong the ve bieu do tuong quan vi thieu cot '{cot_thieu_dd}'."
            )

        bang_qg = bo_pt.tong_hop([self._khoa_quoc_gia])
        bang_ve = bang_qg.dropna(subset=[cot_thieu_dd, cot_tv_100k])

        nhom_ve = self._danh_sach_nhom_hien_thi()
        ten_tep = self._ten_tep["tuong_quan_dinh_duong_tu_vong"]
        duong_dan = thu_muc / f"{ten_tep}.{self._dinh_dang}"

        with matplotlib.rc_context({"font.size": self._co_chu}):
            fig = self._tao_figure(self._kich_thuoc)
            try:
                ax = fig.subplots()
                for nhom in nhom_ve:
                    du_lieu_nhom = bang_ve[bang_ve[cot_nhom] == nhom]
                    if du_lieu_nhom.empty:
                        continue
                    ax.scatter(
                        du_lieu_nhom[cot_thieu_dd],
                        du_lieu_nhom[cot_tv_100k],
                        label=f"{nhom} (n={len(du_lieu_nhom)})",
                        color=self._bang_mau.get(nhom, "#666666"),
                        alpha=0.78,
                        s=55,
                        edgecolors="#222222",
                        linewidths=0.5,
                    )

                mau_thap = self._bang_mau.get(self._nhan_nhom["thap"], "#2E86AB")
                mau_cao = self._bang_mau.get(self._nhan_nhom["cao"], "#D1495B")
                ax.axvline(
                    self._nguong_thap,
                    color=mau_thap,
                    linestyle="--",
                    linewidth=1.1,
                    label=f"Nguong thap ({self._nguong_thap:.0f}%)",
                )
                ax.axvline(
                    self._nguong_cao,
                    color=mau_cao,
                    linestyle="--",
                    linewidth=1.1,
                    label=f"Nguong cao ({self._nguong_cao:.0f}%)",
                )
                ax.set_title(
                    "Tuong quan giua ty le thieu dinh duong va ty le tu vong COVID-19",
                    fontweight="bold",
                )
                ax.set_xlabel("Ty le thieu dinh duong (%)")
                ax.set_ylabel(
                    f"Ty le tu vong COVID-19 (ca / {int(self._he_so_tu_vong):,} dan)"
                )
                ax.grid(True, linestyle=":", alpha=0.6)
                ax.legend(loc="upper right")
                fig.tight_layout()
                fig.savefig(duong_dan, dpi=self._dpi, bbox_inches="tight")
            finally:
                fig.clear()

        logger.info("%r: da xuat bieu do '%s'.", self, duong_dan)
        return duong_dan

    def ve_tuong_quan_dinh_duong_tu_vong(
        self,
        df: pd.DataFrame,
        thu_muc_ra: Path,
    ) -> Path:
        """Vẽ biểu đồ phân tán giữa tỷ lệ thiếu dinh dưỡng và tỷ lệ tử vong COVID-19.

        Tham số:
            df: Bảng dữ liệu sạch đã hợp nhất.
            thu_muc_ra: Thư mục lưu tệp ảnh PNG đầu ra.

        Trả về:
            Đường dẫn tệp PNG đã lưu.

        Ngoại lệ:
            LoiNapDuLieuError: Khi thư mục đầu ra không hợp lệ hoặc không thể tạo.
            DuLieuRongError: Khi bảng dữ liệu rỗng hoặc cột bắt buộc toàn NaN.
            ThieuCotError: Khi bảng thiếu cột thiếu dinh dưỡng hoặc cột bắt buộc.
        """
        thu_muc = self._kiem_tra_dau_vao(df, thu_muc_ra)
        bo_pt = BoPhanTichCovid(df, self._cau_hinh)
        return self._ve_tuong_quan_tu_phan_tich(bo_pt, df, thu_muc)

    def _ve_ton_thuong_kep_tu_phan_tich(
        self,
        bo_pt: BoPhanTichCovid,
        thu_muc: Path,
    ) -> Path:
        """Dựng biểu đồ h4 từ đối tượng BoPhanTichCovid đã khởi tạo sẵn."""
        cot_tiem_du = self._cot_moi["ty_le_tiem_du_lieu"]
        bang_kep = bo_pt.xac_dinh_nhom_ton_thuong_kep().head(self._top_n_kep)

        duong_dan = (
            thu_muc / f"{self._ten_tep['nhom_ton_thuong_kep']}.{self._dinh_dang}"
        )
        with matplotlib.rc_context({"font.size": self._co_chu}):
            fig = self._tao_figure(self._kich_thuoc)
            try:
                ax = fig.subplots()
                mau_cao = self._bang_mau.get(self._nhan_nhom["cao"], "#D1495B")
                if bang_kep.empty:
                    ax.text(
                        0.5,
                        0.5,
                        "Khong co quoc gia nao thuoc nhom ton thuong kep",
                        ha="center",
                        va="center",
                        transform=ax.transAxes,
                    )
                else:
                    du_lieu_ve = bang_kep.iloc[::-1]
                    gia_tri = du_lieu_ve[cot_tiem_du].fillna(0.0).to_numpy()
                    quoc_gia = du_lieu_ve[self._khoa_quoc_gia].astype(str).tolist()
                    cac_thanh = ax.barh(
                        quoc_gia, gia_tri, color=mau_cao, edgecolor="#333333"
                    )
                    ax.axvline(
                        self._moc_bao_phu,
                        color="#333333",
                        linestyle="--",
                        linewidth=1.2,
                        label=f"Moc muc tieu ({self._moc_bao_phu:.0f}%)",
                    )
                    for thanh, val in zip(cac_thanh, gia_tri):
                        ax.text(
                            val + 0.8,
                            thanh.get_y() + thanh.get_height() / 2,
                            f"{val:.1f}%",
                            va="center",
                        )
                    ax.set_xlim(
                        0, max(self._moc_bao_phu + 10, float(np.max(gia_tri)) + 10)
                    )
                    ax.legend(loc="lower right")

                ax.set_title(
                    "Top quoc gia ton thuong kep (thieu dinh duong cao, chua dat moc tiem)",
                    fontweight="bold",
                )
                ax.set_xlabel("Ty le bao phu tiem du lieu (%)")
                ax.set_ylabel("Quoc gia")
                ax.grid(axis="x", linestyle=":", alpha=0.6)
                fig.tight_layout()
                fig.savefig(duong_dan, dpi=self._dpi, bbox_inches="tight")
            finally:
                fig.clear()

        logger.info("%r: da xuat bieu do '%s'.", self, duong_dan)
        return duong_dan

    def ve_nhom_ton_thuong_kep(
        self,
        df: pd.DataFrame,
        thu_muc_ra: Path,
    ) -> Path:
        """Vẽ biểu đồ thanh ngang các quốc gia thuộc nhóm tổn thương kép.

        Tham số:
            df: Bảng dữ liệu sạch đã hợp nhất.
            thu_muc_ra: Thư mục lưu tệp ảnh PNG đầu ra.

        Trả về:
            Đường dẫn tệp PNG đã lưu.

        Ngoại lệ:
            LoiNapDuLieuError: Khi thư mục đầu ra không hợp lệ hoặc không thể tạo.
            DuLieuRongError: Khi bảng dữ liệu rỗng hoặc cột bắt buộc toàn NaN.
            ThieuCotError: Khi bảng thiếu các cột cần thiết để lọc nhóm tổn thương kép.
        """
        thu_muc = self._kiem_tra_dau_vao(df, thu_muc_ra)
        bo_pt = BoPhanTichCovid(df, self._cau_hinh)
        return self._ve_ton_thuong_kep_tu_phan_tich(bo_pt, thu_muc)

    def ve_tat_ca(self, df: pd.DataFrame, thu_muc_ra: Path) -> list[Path]:
        """Vẽ toàn bộ 4 biểu đồ phân tích cốt lõi và trả về danh sách đường dẫn PNG.

        Tham số:
            df: Bảng dữ liệu sạch đã hợp nhất.
            thu_muc_ra: Thư mục lưu các tệp ảnh PNG đầu ra.

        Trả về:
            Danh sách đối tượng Path trỏ tới các tệp PNG đã xuất.

        Ngoại lệ:
            LoiNapDuLieuError: Khi thư mục đầu ra không hợp lệ hoặc không thể tạo.
            DuLieuRongError: Khi bảng dữ liệu rỗng hoặc cột bắt buộc toàn NaN.
            ThieuCotError: Khi bảng thiếu các cột cần thiết để vẽ biểu đồ.
        """
        thu_muc = self._kiem_tra_dau_vao(df, thu_muc_ra)
        bo_pt = BoPhanTichCovid(df, self._cau_hinh)
        danh_sach = [
            self._ve_so_sanh_tu_phan_tich(bo_pt, thu_muc),
            self.ve_dien_bien_theo_thang(df, thu_muc),
            self._ve_tuong_quan_tu_phan_tich(bo_pt, df, thu_muc),
            self._ve_ton_thuong_kep_tu_phan_tich(bo_pt, thu_muc),
        ]
        logger.info("%r: da ve tong cong %d bieu do.", self, len(danh_sach))
        return danh_sach


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Vẽ toàn bộ biểu đồ phân tích và lưu tệp PNG vào thư mục đầu ra.

    Tham số:
        df: Bảng dữ liệu đã làm sạch.
        thu_muc_ra: Thư mục lưu các tệp ảnh PNG đầu ra.

    Trả về:
        Danh sách đối tượng Path trỏ tới các tệp biểu đồ đã xuất.

    Ngoại lệ:
        LoiNapDuLieuError: Khi đường dẫn thư mục đầu ra không hợp lệ.
        DuLieuRongError: Khi bảng dữ liệu rỗng hoặc cột bắt buộc toàn NaN.
        ThieuCotError: Khi bảng thiếu các cột cần thiết để vẽ biểu đồ.
        LoiCauHinhError: Khi không nạp được cau_hinh.yaml.
    """
    if not isinstance(thu_muc_ra, (str, Path)) or not str(thu_muc_ra).strip():
        raise LoiNapDuLieuError("Thu muc dau ra phai la chuoi hoac Path hop le.")
    cau_hinh = tai_cau_hinh_mac_dinh()
    return BoVeBieuDo(cau_hinh).ve_tat_ca(df, Path(thu_muc_ra))
