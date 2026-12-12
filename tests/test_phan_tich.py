"""Kiểm thử đơn vị offline cho tong_hop, tra_loi_cau_hoi và BoPhanTichCovid."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from covid_19 import tong_hop, tra_loi_cau_hoi
from covid_19.cau_hinh import CauHinhDuAn
from covid_19.lop_co_so import DuLieuRongError, LoiDuAn, ThieuCotError
from covid_19.phan_tich import BoPhanTichCovid

TEP_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"


@pytest.fixture
def cau_hinh() -> CauHinhDuAn:
    """Nạp cấu hình chuẩn từ cau_hinh.yaml."""
    return CauHinhDuAn.tu_tep_yaml(TEP_CAU_HINH)


@pytest.fixture
def df_sach_mau() -> pd.DataFrame:
    """Tạo bảng dữ liệu sạch mẫu gọn nhẹ, tính tay được kết quả chính xác."""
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
            "Undernourished": [2.4, 2.4, 3.0, 18.0, 25.0],
            "nhom_thieu_dinh_duong": [
                "Thap (<5%)",
                "Thap (<5%)",
                "Thap (<5%)",
                "Cao (>=15%)",
                "Cao (>=15%)",
            ],
        }
    )


def test_tong_hop_theo_nhom_dinh_duong_thuong(df_sach_mau: pd.DataFrame) -> None:
    """Kiểm tra tong_hop() tính đúng chỉ số theo nhóm và không sửa df gốc."""
    ban_sao_goc = df_sach_mau.copy(deep=True)
    bang = tong_hop(df_sach_mau, ["nhom_thieu_dinh_duong"])

    pd.testing.assert_frame_equal(df_sach_mau, ban_sao_goc)
    assert len(bang) == 2

    dong_thap = bang.loc[bang["nhom_thieu_dinh_duong"] == "Thap (<5%)"].iloc[0]
    dong_cao = bang.loc[bang["nhom_thieu_dinh_duong"] == "Cao (>=15%)"].iloc[0]

    assert dong_thap["so_quoc_gia"] == 2
    assert dong_thap["ty_le_tiem_du_lieu_trung_binh"] == pytest.approx(62.5)
    assert dong_thap["ty_le_dat_moc_50pct"] == pytest.approx(100.0)
    assert dong_thap["ty_le_tu_vong_tren_100k_trung_binh"] == pytest.approx(70.0)

    assert dong_cao["so_quoc_gia"] == 2
    assert dong_cao["ty_le_tiem_du_lieu_trung_binh"] == pytest.approx(7.5)
    assert dong_cao["ty_le_dat_moc_50pct"] == pytest.approx(0.0)
    assert dong_cao["ty_le_tu_vong_tren_100k_trung_binh"] == pytest.approx(15.0)


def test_tong_hop_theo_quoc_gia_va_theo_thang(df_sach_mau: pd.DataFrame) -> None:
    """Kiểm tra tong_hop() chạy đúng cả cấp quốc gia lẫn phân nhóm theo tháng."""
    bang_qg = tong_hop(df_sach_mau, ["country"])
    assert len(bang_qg) == 4
    assert list(bang_qg["country"]) == ["Alpha", "Beta", "Gamma", "Delta"]

    bang_thang = tong_hop(df_sach_mau, ["thang"])
    assert len(bang_thang) == 2
    assert "ty_le_ban_ghi_dat_moc_50pct" in bang_thang.columns
    assert "ty_le_tu_vong_ngay_tren_100k_trung_binh" in bang_thang.columns


def test_tong_hop_bang_rong_phat_loi() -> None:
    """Kiểm tra tong_hop() phát DuLieuRongError khi đầu vào rỗng, None hoặc toàn NaN."""
    with pytest.raises(DuLieuRongError) as loi_rong:
        tong_hop(pd.DataFrame(), ["nhom_thieu_dinh_duong"])
    assert isinstance(loi_rong.value, LoiDuAn)

    with pytest.raises(DuLieuRongError):
        tong_hop(None, ["nhom_thieu_dinh_duong"])  # type: ignore[arg-type]

    df_nan = pd.DataFrame({"country": [np.nan], "nhom_thieu_dinh_duong": [np.nan]})
    with pytest.raises(DuLieuRongError):
        tong_hop(df_nan, ["nhom_thieu_dinh_duong"])


def test_tong_hop_thieu_cot_phat_loi(df_sach_mau: pd.DataFrame) -> None:
    """Kiểm tra tong_hop() phát ThieuCotError khi cột gom nhóm sai, rỗng hoặc sai kiểu."""
    with pytest.raises(ThieuCotError) as loi_cot:
        tong_hop(df_sach_mau, ["cot_khong_ton_tai"])
    assert isinstance(loi_cot.value, LoiDuAn)

    with pytest.raises(ThieuCotError):
        tong_hop(df_sach_mau, [])

    with pytest.raises(ThieuCotError):
        tong_hop(df_sach_mau, "nhom_thieu_dinh_duong")  # type: ignore[arg-type]


def test_tong_hop_cot_bat_buoc_toan_nan_phat_loi(
    df_sach_mau: pd.DataFrame,
) -> None:
    """Kiểm tra tong_hop() phát DuLieuRongError khi cột bắt buộc toàn NaN."""
    df_nan = df_sach_mau.copy()
    df_nan["ty_le_tiem_du_lieu"] = np.nan

    with pytest.raises(DuLieuRongError):
        tong_hop(df_nan, ["nhom_thieu_dinh_duong"])


def test_tong_hop_dan_so_bang_khong_tra_nan_tu_vong(
    df_sach_mau: pd.DataFrame,
) -> None:
    """Kiểm tra tong_hop() xử lý an toàn dân số bằng 0 mà không lỗi chia cho 0."""
    df_bien = df_sach_mau.copy()
    df_bien["population"] = 0

    bang = tong_hop(df_bien, ["nhom_thieu_dinh_duong"])
    assert len(bang) == 2
    assert bang["ty_le_tu_vong_tren_100k_trung_binh"].isna().all()


def test_tra_loi_cau_hoi_binh_thuong(df_sach_mau: pd.DataFrame) -> None:
    """Kiểm tra tra_loi_cau_hoi() trả về dict >= 3 khóa khớp số liệu tính tay."""
    ket_qua = tra_loi_cau_hoi(df_sach_mau)

    assert isinstance(ket_qua, dict)
    assert len(ket_qua) >= 3
    assert ket_qua["so_quoc_gia_nhom_thap"] == 2
    assert ket_qua["so_quoc_gia_nhom_cao"] == 2
    assert ket_qua["ty_le_bao_phu_vac_xin_nhom_thap_pct"] == pytest.approx(62.5)
    assert ket_qua["ty_le_bao_phu_vac_xin_nhom_cao_pct"] == pytest.approx(7.5)
    assert ket_qua["chenh_lech_bao_phu_vac_xin_lan"] == pytest.approx(8.33)
    assert ket_qua["chenh_lech_dat_moc_50pct_lan"] is None
    assert ket_qua["chenh_lech_tu_vong_lan"] == pytest.approx(4.67)
    assert ket_qua["so_quoc_gia_ton_thuong_kep"] == 2


def test_tra_loi_cau_hoi_ca_bien_bang_rong_thieu_cot_toan_nan(
    df_sach_mau: pd.DataFrame,
) -> None:
    """Kiểm tra tra_loi_cau_hoi() phát đúng ngoại lệ với 3 ca biên bắt buộc."""
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(pd.DataFrame())

    df_thieu = df_sach_mau.drop(columns=["ty_le_tiem_du_lieu"])
    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(df_thieu)

    df_toan_nan = df_sach_mau.copy()
    df_toan_nan["New_deaths"] = np.nan
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(df_toan_nan)


def test_tra_loi_cau_hoi_thuoc_tinh_oop_va_ton_thuong_kep(
    df_sach_mau: pd.DataFrame,
    cau_hinh: CauHinhDuAn,
) -> None:
    """Kiểm tra __len__, __repr__, so_quoc_gia, ton thuong kep và khớp tra_loi_cau_hoi()."""
    bo_pt = BoPhanTichCovid(df_sach_mau, cau_hinh)
    assert len(bo_pt) == 5
    assert bo_pt.so_quoc_gia == 4
    assert "BoPhanTichCovid" in repr(bo_pt)

    bang_kep = bo_pt.xac_dinh_nhom_ton_thuong_kep()
    assert list(bang_kep["country"]) == ["Delta", "Gamma"]

    ket_qua = tra_loi_cau_hoi(df_sach_mau)
    assert ket_qua["so_quoc_gia_ton_thuong_kep"] == len(bang_kep)


def test_tra_loi_cau_hoi_ty_so_dat_moc_50pct_khac_none(
    df_sach_mau: pd.DataFrame,
) -> None:
    """Kiểm tra chenh_lech_dat_moc_50pct_lan khi cả hai nhóm đều có nước đạt mốc 50%."""
    df_dat_moc = df_sach_mau.copy()
    df_dat_moc.loc[df_dat_moc["country"] == "Gamma", "ty_le_tiem_du_lieu"] = 60.0

    ket_qua = tra_loi_cau_hoi(df_dat_moc)

    # Nhóm Thấp: 2/2 = 100%, nhóm Cao: 1/2 = 50% -> chênh lệch đúng 2.0 lần.
    assert ket_qua["ty_le_dat_moc_50pct_nhom_thap_pct"] == pytest.approx(100.0)
    assert ket_qua["ty_le_dat_moc_50pct_nhom_cao_pct"] == pytest.approx(50.0)
    assert ket_qua["chenh_lech_dat_moc_50pct_lan"] == pytest.approx(2.0)
    assert ket_qua["so_quoc_gia_ton_thuong_kep"] == 1


def test_tra_loi_cau_hoi_ton_thuong_kep_loai_quoc_gia_thieu_tiem(
    df_sach_mau: pd.DataFrame,
    cau_hinh: CauHinhDuAn,
) -> None:
    """Kiểm tra quốc gia nhóm Cao bị NaN tỷ lệ tiêm không bị liệt kê vào tổn thương kép."""
    dong_nan = pd.DataFrame(
        {
            "country": ["Epsilon"],
            "iso_code": ["EPS"],
            "date": pd.to_datetime(["2022-01-01"]),
            "people_vaccinated": [10000],
            "people_fully_vaccinated": [np.nan],
            "New_deaths": [5],
            "population": [100000],
            "ratio": [10.0],
            "ty_le_tiem_du_lieu": [np.nan],
            "thang": ["2022-01"],
            "Undernourished": [30.0],
            "nhom_thieu_dinh_duong": ["Cao (>=15%)"],
        }
    )
    df_mo_rong = pd.concat([df_sach_mau, dong_nan], ignore_index=True)

    bang_kep = BoPhanTichCovid(df_mo_rong, cau_hinh).xac_dinh_nhom_ton_thuong_kep()
    assert list(bang_kep["country"]) == ["Delta", "Gamma"]
    assert tra_loi_cau_hoi(df_mo_rong)["so_quoc_gia_ton_thuong_kep"] == 2
