"""Kiểm thử đơn vị offline cho ve_bieu_do và lớp BoVeBieuDo."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from matplotlib.figure import Figure

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from covid_19 import ve_bieu_do
from covid_19.bieu_do import BoVeBieuDo
from covid_19.cau_hinh import CauHinhDuAn
from covid_19.lop_co_so import (
    DuLieuRongError,
    LoiDuAn,
    LoiNapDuLieuError,
    ThieuCotError,
)

TEP_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"


@pytest.fixture
def cau_hinh() -> CauHinhDuAn:
    """Nạp cấu hình chuẩn từ cau_hinh.yaml."""
    return CauHinhDuAn.tu_tep_yaml(TEP_CAU_HINH)


@pytest.fixture
def df_sach_mau() -> pd.DataFrame:
    """Tạo bảng dữ liệu sạch mẫu gọn nhẹ để kiểm thử xuất biểu đồ PNG."""
    return pd.DataFrame(
        {
            "country": ["Alpha", "Alpha", "Beta", "Gamma", "Delta"],
            "iso_code": ["ALP", "ALP", "BET", "GAM", "DEL"],
            "date": pd.to_datetime(
                [
                    "2021-06-01",
                    "2022-01-01",
                    "2022-01-01",
                    "2022-01-01",
                    "2022-01-01",
                ]
            ),
            "people_vaccinated": [40000, 80000, 60000, 20000, 15000],
            "people_fully_vaccinated": [30000, 70000, 55000, 10000, 5000],
            "New_deaths": [50, 50, 40, 20, 10],
            "population": [100000, 100000, 100000, 100000, 100000],
            "ratio": [40.0, 80.0, 60.0, 20.0, 15.0],
            "ty_le_tiem_du_lieu": [30.0, 70.0, 55.0, 10.0, 5.0],
            "thang": ["2021-06", "2022-01", "2022-01", "2022-01", "2022-01"],
            "Undernourished": [2.4, 2.4, 8.5, 18.0, 25.0],
            "nhom_thieu_dinh_duong": [
                "Thap (<5%)",
                "Thap (<5%)",
                "Trung binh (5-<15%)",
                "Cao (>=15%)",
                "Cao (>=15%)",
            ],
        }
    )


def _doc_dpi_png(duong_dan: Path) -> int:
    """Đọc mật độ điểm ảnh (DPI) từ chunk pHYs và xác nhận chữ ký PNG hợp lệ."""
    du_lieu = duong_dan.read_bytes()
    assert du_lieu.startswith(b"\x89PNG\r\n\x1a\n")
    vi_tri = 8
    while vi_tri + 8 <= len(du_lieu):
        do_dai = struct.unpack(">I", du_lieu[vi_tri : vi_tri + 4])[0]
        loai = du_lieu[vi_tri + 4 : vi_tri + 8]
        noi_dung = du_lieu[vi_tri + 8 : vi_tri + 8 + do_dai]
        if loai == b"pHYs" and len(noi_dung) == 9:
            px_tren_met_x, _, don_vi = struct.unpack(">IIB", noi_dung)
            if don_vi == 1:
                return round(px_tren_met_x * 0.0254)
        vi_tri += 12 + do_dai
    return 0


def test_ve_bieu_do_xuat_du_tep_png_vao_tmp_path(
    df_sach_mau: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """Kiểm tra ve_bieu_do() xuất đúng 4 PNG hợp lệ (DPI >= 150) và không sửa df gốc."""
    ban_sao_goc = df_sach_mau.copy(deep=True)
    cac_hinh = ve_bieu_do(df_sach_mau, tmp_path)

    pd.testing.assert_frame_equal(df_sach_mau, ban_sao_goc)
    assert len(cac_hinh) == 4
    assert sorted(tmp_path.iterdir()) == sorted(cac_hinh)
    for hinh in cac_hinh:
        assert hinh.parent == tmp_path
        assert hinh.is_file()
        assert hinh.suffix == ".png"
        assert hinh.stat().st_size > 0
        assert _doc_dpi_png(hinh) >= 150


def test_ve_bieu_do_bang_rong_va_cot_toan_nan_phat_loi(
    df_sach_mau: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """Kiểm tra ve_bieu_do() phát DuLieuRongError khi bảng rỗng, None hoặc cột toàn NaN."""
    with pytest.raises(DuLieuRongError) as loi_rong:
        ve_bieu_do(pd.DataFrame(), tmp_path)
    assert isinstance(loi_rong.value, LoiDuAn)

    with pytest.raises(DuLieuRongError):
        ve_bieu_do(None, tmp_path)  # type: ignore[arg-type]

    df_nan = pd.DataFrame({"country": [np.nan], "ty_le_tiem_du_lieu": [np.nan]})
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(df_nan, tmp_path)

    df_thang_nan = df_sach_mau.copy()
    df_thang_nan["thang"] = np.nan
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(df_thang_nan, tmp_path)


def test_ve_bieu_do_thieu_cot_phat_loi(
    df_sach_mau: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """Kiểm tra ve_bieu_do() phát ThieuCotError khi thiếu cột bắt buộc."""
    df_thieu_thang = df_sach_mau.drop(columns=["thang"])
    with pytest.raises(ThieuCotError) as loi_thang:
        ve_bieu_do(df_thieu_thang, tmp_path)
    assert isinstance(loi_thang.value, LoiDuAn)

    df_thieu_dd = df_sach_mau.drop(columns=["Undernourished"])
    with pytest.raises(ThieuCotError):
        ve_bieu_do(df_thieu_dd, tmp_path)


def test_ve_bieu_do_duong_dan_khong_hop_le(
    df_sach_mau: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """Kiểm tra ve_bieu_do() phát LoiNapDuLieuError khi đường dẫn rỗng/sai kiểu/là tệp."""
    with pytest.raises(LoiNapDuLieuError) as loi_rong:
        ve_bieu_do(df_sach_mau, "   ")
    assert isinstance(loi_rong.value, LoiDuAn)

    with pytest.raises(LoiNapDuLieuError):
        ve_bieu_do(df_sach_mau, None)  # type: ignore[arg-type]

    tep_ton_tai = tmp_path / "khong_phai_thu_muc.txt"
    tep_ton_tai.write_text("noi dung", encoding="utf-8")
    with pytest.raises(LoiNapDuLieuError) as loi_la_tep:
        ve_bieu_do(df_sach_mau, tep_ton_tai)
    assert isinstance(loi_la_tep.value, LoiDuAn)


def test_ve_bieu_do_categorical_va_khong_co_ton_thuong_kep(
    df_sach_mau: pd.DataFrame,
    cau_hinh: CauHinhDuAn,
    tmp_path: Path,
) -> None:
    """Kiểm tra BoVeBieuDo xử lý an toàn cột Categorical có NaN và bảng kép rỗng."""
    df_bien = df_sach_mau.copy()
    df_bien["ty_le_tiem_du_lieu"] = [60.0, 80.0, 70.0, 65.0, 55.0]
    df_bien["nhom_thieu_dinh_duong"] = pd.Categorical(
        ["Thap (<5%)", "Thap (<5%)", "Trung binh (5-<15%)", "Cao (>=15%)", np.nan]
    )

    bo_ve = BoVeBieuDo(cau_hinh)
    assert "BoVeBieuDo" in repr(bo_ve)

    cac_hinh = bo_ve.ve_tat_ca(df_bien, tmp_path)
    assert len(cac_hinh) == 4
    for hinh in cac_hinh:
        assert hinh.is_file()
        assert hinh.stat().st_size > 0


def test_ve_bieu_do_chi_co_nhom_khong_ro_khong_loi(
    df_sach_mau: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """Kiểm tra ve_bieu_do() vẫn xuất đủ 4 tệp PNG khi mọi dòng thuộc 'Khong ro'."""
    df_kr = df_sach_mau.copy()
    df_kr["nhom_thieu_dinh_duong"] = "Khong ro"

    cac_hinh = ve_bieu_do(df_kr, tmp_path)
    assert len(cac_hinh) == 4
    for hinh in cac_hinh:
        assert hinh.is_file()
        assert hinh.stat().st_size > 0


def test_ve_bieu_do_dien_bien_truc_thang_dung_thu_tu_thoi_gian(
    df_sach_mau: pd.DataFrame,
    cau_hinh: CauHinhDuAn,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiểm tra trục X diễn biến theo tháng luôn tăng dần khi nhóm Cao có tháng sớm hơn."""
    df_lech_thang = df_sach_mau.copy()
    df_lech_thang.loc[df_lech_thang["country"] == "Gamma", "date"] = pd.Timestamp(
        "2021-02-01"
    )
    df_lech_thang.loc[df_lech_thang["country"] == "Gamma", "thang"] = "2021-02"

    nhan_truc_x: list[str] = []
    savefig_goc = Figure.savefig

    def _bat_nhan_truc_x(
        fig: Figure,
        *args: object,
        **kwargs: object,
    ) -> object:
        nhan_truc_x.extend(lbl.get_text() for lbl in fig.axes[0].get_xticklabels())
        return savefig_goc(fig, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Figure, "savefig", _bat_nhan_truc_x)

    duong_dan = BoVeBieuDo(cau_hinh).ve_dien_bien_theo_thang(df_lech_thang, tmp_path)

    assert nhan_truc_x == ["2021-02", "2021-06", "2022-01"]
    assert duong_dan.is_file()
    assert _doc_dpi_png(duong_dan) >= 150
