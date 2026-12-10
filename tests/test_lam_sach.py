"""Kiểm thử cho khâu làm sạch dữ liệu"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest 
import yaml

from covid_19.cau_hinh import CauHinhDuAn
from covid_19.lam_sach import (
    LamSachCovid,
    LamSachFood,
    lam_sach,
    thong_ke_lam_sach,
)
from covid_19.lop_co_so import BoLamSachCoSo, DuLieuRongError, ThieuCotError

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"
TEP_CAU_HINH = Path(__file__).resolve().parents[1] / "cau_hinh.yaml"

COT_BAT_BUOC_COVID = [
    "country",
    "iso_code",
    "date",
    "people_vaccinated",
    "people_fully_vaccinated",
    "New_deaths",
    "population",
    "ratio",
]
COT_BAT_BUOC_FOOD = [
    "Country",
    "Undernourished",
    "Obesity",
    "Animal Products",
    "Vegetal Products"
]

@pytest.fixture
def food_tho():
    return pd.read_csv(THU_MUC_MAU / "lam_sach_food_mau.csv")

@pytest.fixture
def covid_tho():
    return pd.read_csv(THU_MUC_MAU / "lam_sach_covid_mau.csv")

@pytest.fixture
def cau_hinh():
    return CauHinhDuAn.tu_tep_yaml(TEP_CAU_HINH)

#lam_sach: trường hợp thường

def test_lam_sach_bang_covid(covid_tho):
    sach = lam_sach(covid_tho)

    assert list(sach["country"]) == ["Vietnam", "Gibraltar", "Albania"]
    assert "Unnamed: 0" not in sach.columns
    assert pd.api.types.is_datetime64_any_dtype(sach["date"])
    assert list(sach["New_deaths"]) == [0, 3, 1]
    assert list(sach["ratio"]) == [80.0, 100.0, 50.0]
    assert list(sach["ty_le_tiem_du_lieu"]) == [60.0, 100.0, 40.0]
    assert list(sach["thang"]) == ["2021-05", "2021-06", "2021-06"]

def test_lam_sach_bang_food(food_tho):
    sach = lam_sach(food_tho)

    assert list(sach["Country"]) == ["Vietnam", "Taiwan", "Albania", "Angola"]
    assert sach["Undernourished"].iloc[0] == 2.4
    assert np.isnan(sach["Undernourished"].iloc[1])
    assert list(sach["nhom_thieu_dinh_duong"]) == [
        "Thap (<5%)",
        "Khong ro",
        "Trung binh (5-<15%)",
        "Cao (>=15%)",
    ]
    assert "Confirmed" not in sach.columns and "Population" not in sach.columns

def test_lam_sach_bang_da_ghep_khong_mat_dong(covid_tho, food_tho, cau_hinh):
    covid_sach = LamSachCovid(cau_hinh).lam_sach(covid_tho)
    food_sach = LamSachFood(cau_hinh).lam_sach(food_tho)
    bang_ghep = BoLamSachCoSo.hop_nhat_nguon(covid_sach, food_sach, cau_hinh)

    assert len(bang_ghep) == len(covid_sach)
    assert list(bang_ghep["nhom_thieu_dinh_duong"]) == [
        "Thap (<5%)",
        "Khong ro",
        "Trung binh (5-<15%)",
    ]
    pd.testing.assert_frame_equal(lam_sach(bang_ghep), bang_ghep)

def test_lam_sach_khong_sua_bang_goc_va_lap_lai(covid_tho, food_tho):
    for tho in (covid_tho, food_tho):
        ban_goc = tho.copy()
        lan_mot = lam_sach(tho)
        lan_hai = lam_sach(tho)

        pd.testing.assert_frame_equal(tho, ban_goc)
        pd.testing.assert_frame_equal(lan_mot, lan_hai)

def test_lam_sach_khong_ghi_tep(covid_tho, food_tho, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    lam_sach(covid_tho)
    lam_sach(covid_tho)

    assert list(tmp_path.iterdir()) == []

def test_lam_sach_loai_ngay_ngoai_ky_va_sai_ngay(covid_tho):
    covid_tho.loc[2, "date"] = "2019-01-01"
    covid_tho.loc[3, "date"] = "khong phai ngay"

    sach = lam_sach(covid_tho)

    assert list(sach["country"]) == ["Vietnam"]


def test_lam_sach_nguong_lay_tu_cau_hinh(food_tho, tmp_path):
    du_lieu = yaml.safe_load(TEP_CAU_HINH.read_text(encoding="utf-8"))
    du_lieu["lam_sach_food"]["nguong_dinh_duong_cao"] = 30.0
    tep_thu = tmp_path / "cau_hinh_thu.yaml"
    tep_thu.write_text(yaml.safe_dump(du_lieu, allow_unicode=True), encoding="utf-8")

    sach = LamSachFood(CauHinhDuAn.tu_tep_yaml(tep_thu)).lam_sach(food_tho)

    # Angola có 25% thiếu dinh dưỡng: trên ngưỡng 15% cũ nhưng dưới ngưỡng 30% mới.
    nhom_angola = sach.loc[sach["Country"] == "Angola", "nhom_thieu_dinh_duong"]
    assert nhom_angola.item() == "Trung binh (5-<15%)"


def test_lam_sach_cot_khong_bat_buoc_toan_thieu_van_chay(covid_tho):
    covid_tho["total_vaccinations"] = np.nan

    sach = lam_sach(covid_tho)

    assert len(sach) == 3
    assert sach["total_vaccinations"].isna().all()


# lam_sach: ba ca biên bắt buộc (bảng rỗng, thiếu cột, cột toàn giá trị thiếu)


@pytest.mark.parametrize(
    "bang",
    [
        pd.DataFrame(),
        pd.DataFrame(columns=["country", "date"]),
        pd.DataFrame({"country": [np.nan, np.nan]}),
        None,
    ],
    ids=["khong_cot_khong_dong", "chi_co_tieu_de", "toan_nan", "none"],
)
def test_lam_sach_bang_rong(bang):
    with pytest.raises(DuLieuRongError):
        lam_sach(bang)


@pytest.mark.parametrize("cot_bo", COT_BAT_BUOC_COVID)
def test_lam_sach_thieu_cot_covid(covid_tho, cot_bo):
    with pytest.raises(ThieuCotError, match=cot_bo):
        lam_sach(covid_tho.drop(columns=[cot_bo]))


@pytest.mark.parametrize("cot_bo", COT_BAT_BUOC_FOOD)
def test_lam_sach_thieu_cot_food(food_tho, cot_bo):
    with pytest.raises(ThieuCotError, match=cot_bo):
        lam_sach(food_tho.drop(columns=[cot_bo]))


@pytest.mark.parametrize("cot_thieu", COT_BAT_BUOC_COVID)
def test_lam_sach_cot_toan_gia_tri_thieu_covid(covid_tho, cot_thieu):
    covid_tho[cot_thieu] = np.nan

    with pytest.raises(DuLieuRongError, match=cot_thieu):
        lam_sach(covid_tho)


@pytest.mark.parametrize("cot_thieu", COT_BAT_BUOC_FOOD)
def test_lam_sach_cot_toan_gia_tri_thieu_food(food_tho, cot_thieu):
    food_tho[cot_thieu] = np.nan

    with pytest.raises(DuLieuRongError, match=cot_thieu):
        lam_sach(food_tho)


# Lớp con làm sạch và hàm tĩnh


def test_lop_lam_sach_ke_thua_lop_truu_tuong(cau_hinh):
    with pytest.raises(TypeError):
        BoLamSachCoSo(cau_hinh)

    for lop in (LamSachCovid, LamSachFood):
        assert issubclass(lop, BoLamSachCoSo)
        assert lop.lam_sach is not BoLamSachCoSo.lam_sach
        assert "thong_ke_gan_nhat" in repr(lop(cau_hinh))


@pytest.mark.parametrize(
    ("gia_tri", "ket_qua"),
    [("<2.5", 2.4), (" <2.5 ", 2.4), ("7.5", 7.5), (12, 12.0)],
)
def test_chuan_hoa_gia_tri_nguong_hop_le(gia_tri, ket_qua):
    assert LamSachFood.chuan_hoa_gia_tri_nguong(gia_tri, 2.4) == ket_qua


@pytest.mark.parametrize("gia_tri", [None, np.nan, "abc"])
def test_chuan_hoa_gia_tri_nguong_khong_doi_duoc(gia_tri):
    assert np.isnan(LamSachFood.chuan_hoa_gia_tri_nguong(gia_tri, 2.4))


#thống kê làm sạch


def test_thong_ke_lam_sach_bat_bien_covid(covid_tho):
    """Đối chiếu số liệu tính tay trên lam_sach_covid_mau.csv (4 dòng).

    - gia_tri_thieu: duy nhất ô total_vaccinations của dòng Albania bị trống -> 1.
    - ban_ghi_trung: dòng 2 lặp lại dòng 1 theo khóa (country, date) -> 1.
    - kieu_sai: cột date đổi từ chuỗi sang ngày, 4 ô đều có giá trị -> 4.
    - danh_muc_chuan_hoa: hai dòng "Viet Nam" phải đổi thành "Vietnam" -> 2.
    """
    sach = lam_sach(covid_tho)

    ket_qua = thong_ke_lam_sach(covid_tho, sach)

    assert ket_qua == {
        "gia_tri_thieu": 1,
        "ban_ghi_trung": 1,
        "kieu_sai": 4,
        "danh_muc_chuan_hoa": 2,
    }
    # Mọi dòng đều nằm trong kỳ nên số dòng mất đi đúng bằng số bản ghi trùng.
    assert len(covid_tho) - ket_qua["ban_ghi_trung"] == len(sach)


def test_thong_ke_lam_sach_bat_bien_food(food_tho):
    """Đối chiếu số liệu tính tay trên lam_sach_food_mau.csv (4 dòng).

    - gia_tri_thieu: ô Undernourished của Taiwan* bị trống -> 1.
    - ban_ghi_trung: 4 tên nước khác nhau -> 0.
    - kieu_sai: một ô chuỗi "<2.5" ở cột Undernourished -> 1.
    - danh_muc_chuan_hoa: tên "Taiwan*" còn ký tự nhiễu -> 1.
    """
    sach = lam_sach(food_tho)

    ket_qua = thong_ke_lam_sach(food_tho, sach)

    assert ket_qua == {
        "gia_tri_thieu": 1,
        "ban_ghi_trung": 0,
        "kieu_sai": 1,
        "danh_muc_chuan_hoa": 1,
    }
    assert len(food_tho) - ket_qua["ban_ghi_trung"] == len(sach)


def test_thong_ke_lam_sach_tra_ve_dung_bon_khoa_so_nguyen(covid_tho):
    ket_qua = thong_ke_lam_sach(covid_tho, lam_sach(covid_tho))

    assert list(ket_qua) == [
        "gia_tri_thieu",
        "ban_ghi_trung",
        "kieu_sai",
        "danh_muc_chuan_hoa",
    ]
    assert all(type(gia_tri) is int for gia_tri in ket_qua.values())


def test_thong_ke_lam_sach_bang_rong():
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(pd.DataFrame(), pd.DataFrame())


def test_thong_ke_lam_sach_thieu_bang_sau(covid_tho):
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(covid_tho, None)


