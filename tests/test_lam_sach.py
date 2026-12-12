"""Kiểm thử đơn vị offline cho khâu làm sạch và thống kê làm sạch dữ liệu."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from covid_19 import lam_sach, thong_ke_lam_sach
from covid_19.cau_hinh import CauHinhDuAn
from covid_19.lam_sach import LamSachCovid, LamSachFood
from covid_19.lop_co_so import BoLamSachCoSo, DuLieuRongError, ThieuCotError

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"
TEP_CAU_HINH = THU_MUC_GOC / "cau_hinh.yaml"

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
    "Vegetal Products",
]


@pytest.fixture
def food_tho() -> pd.DataFrame:
    """Đọc bảng Food thô mẫu từ tests/du_lieu_mau/."""
    return pd.read_csv(THU_MUC_MAU / "lam_sach_food_mau.csv", encoding="utf-8-sig")


@pytest.fixture
def covid_tho() -> pd.DataFrame:
    """Đọc bảng COVID thô mẫu từ tests/du_lieu_mau/."""
    return pd.read_csv(THU_MUC_MAU / "lam_sach_covid_mau.csv", encoding="utf-8-sig")


@pytest.fixture
def cau_hinh() -> CauHinhDuAn:
    """Nạp cấu hình chuẩn từ cau_hinh.yaml."""
    return CauHinhDuAn.tu_tep_yaml(TEP_CAU_HINH)


# lam_sach: trường hợp thường


def test_lam_sach_bang_covid(covid_tho: pd.DataFrame) -> None:
    """Kiểm tra lam_sach() làm sạch chuẩn bảng COVID và tạo các cột phái sinh."""
    sach = lam_sach(covid_tho)

    assert list(sach["country"]) == ["Vietnam", "Gibraltar", "Albania"]
    assert "Unnamed: 0" not in sach.columns
    assert pd.api.types.is_datetime64_any_dtype(sach["date"])
    assert list(sach["New_deaths"]) == [0, 3, 1]
    assert list(sach["ratio"]) == [80.0, 100.0, 50.0]
    assert list(sach["ty_le_tiem_du_lieu"]) == [60.0, 100.0, 40.0]
    assert list(sach["thang"]) == ["2021-05", "2021-06", "2021-06"]


def test_lam_sach_bang_food(food_tho: pd.DataFrame) -> None:
    """Kiểm tra lam_sach() chuẩn hóa bảng Food, xử lý '<2.5' và phân nhóm dinh dưỡng."""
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


def test_lam_sach_bang_da_ghep_khong_mat_dong(
    covid_tho: pd.DataFrame,
    food_tho: pd.DataFrame,
    cau_hinh: CauHinhDuAn,
) -> None:
    """Kiểm tra hợp nhất LEFT JOIN giữ đủ số dòng COVID và lam_sach() bất biến."""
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


def test_lam_sach_khong_sua_bang_goc_va_lap_lai(
    covid_tho: pd.DataFrame,
    food_tho: pd.DataFrame,
) -> None:
    """Kiểm tra lam_sach() không sửa DataFrame đầu vào và cho kết quả lặp lại."""
    for tho in (covid_tho, food_tho):
        ban_goc = tho.copy()
        lan_mot = lam_sach(tho)
        lan_hai = lam_sach(tho)

        pd.testing.assert_frame_equal(tho, ban_goc)
        pd.testing.assert_frame_equal(lan_mot, lan_hai)


def test_lam_sach_khong_ghi_tep(
    covid_tho: pd.DataFrame,
    food_tho: pd.DataFrame,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiểm tra lam_sach() trên cả hai nguồn không ghi bất kỳ tệp nào ra đĩa."""
    monkeypatch.chdir(tmp_path)

    lam_sach(covid_tho)
    lam_sach(food_tho)

    assert list(tmp_path.iterdir()) == []


def test_lam_sach_cat_so_tu_vong_am_ve_khong(covid_tho: pd.DataFrame) -> None:
    """Kiểm tra giá trị New_deaths âm bị cắt về 0 còn giá trị dương giữ nguyên."""
    covid_tho.loc[2, "New_deaths"] = -5

    sach = lam_sach(covid_tho)

    assert list(sach["New_deaths"]) == [0, 0, 1]
    assert (sach["New_deaths"] >= 0).all()


def test_lam_sach_loai_ngay_ngoai_ky_va_sai_ngay(covid_tho: pd.DataFrame) -> None:
    """Kiểm tra lam_sach() loại bỏ bản ghi ngoài kỳ nghiên cứu hoặc sai định dạng ngày."""
    covid_tho.loc[2, "date"] = "2019-01-01"
    covid_tho.loc[3, "date"] = "khong phai ngay"

    sach = lam_sach(covid_tho)

    assert list(sach["country"]) == ["Vietnam"]


def test_lam_sach_nguong_lay_tu_cau_hinh(
    food_tho: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """Kiểm tra ngưỡng phân nhóm thiếu dinh dưỡng được đọc từ cau_hinh.yaml."""
    du_lieu = yaml.safe_load(TEP_CAU_HINH.read_text(encoding="utf-8"))
    du_lieu["lam_sach_food"]["nguong_dinh_duong_cao"] = 30.0
    tep_thu = tmp_path / "cau_hinh_thu.yaml"
    tep_thu.write_text(yaml.safe_dump(du_lieu, allow_unicode=True), encoding="utf-8")

    sach = LamSachFood(CauHinhDuAn.tu_tep_yaml(tep_thu)).lam_sach(food_tho)

    # Angola có 25% thiếu dinh dưỡng: trên ngưỡng 15% cũ nhưng dưới ngưỡng 30% mới.
    nhom_angola = sach.loc[sach["Country"] == "Angola", "nhom_thieu_dinh_duong"]
    assert nhom_angola.item() == "Trung binh (5-<15%)"


def test_lam_sach_cot_khong_bat_buoc_toan_thieu_van_chay(
    covid_tho: pd.DataFrame,
) -> None:
    """Kiểm tra cột không bắt buộc toàn NaN vẫn được phép đi qua lam_sach()."""
    covid_tho["total_vaccinations"] = np.nan

    sach = lam_sach(covid_tho)

    assert len(sach) == 3
    assert sach["total_vaccinations"].isna().all()


def test_lam_sach_kieu_du_lieu_ban_covid(covid_tho: pd.DataFrame) -> None:
    """Kiểm tra lam_sach() xử lý an toàn iso_code dạng số và số liệu dạng chuỗi."""
    ban_ban = covid_tho.copy()
    ban_ban["iso_code"] = [101, 101, 202, 303]
    ban_ban["New_deaths"] = ["0", "0", "-3", "4"]
    ban_ban["ratio"] = ["80.0", "80.0", "125.5", "50.0"]

    sach = lam_sach(ban_ban)

    assert list(sach["New_deaths"]) == [0, 0, 4]
    assert list(sach["ratio"]) == [80.0, 100.0, 50.0]


def test_lam_sach_undernourished_ngoai_mien_va_sai_kieu(
    food_tho: pd.DataFrame,
) -> None:
    """Kiểm tra giá trị Undernourished ngoài [0, 100] hoặc ngưỡng lạ về NaN/'Khong ro'."""
    ban_ban = food_tho.copy()
    ban_ban["Undernourished"] = pd.Series(
        ["<2.5", "<10", -5, 150],
        dtype="object",
    )

    sach = lam_sach(ban_ban)

    assert sach["Undernourished"].iloc[0] == 2.4
    assert sach["Undernourished"].iloc[1:].isna().all()
    assert list(sach["nhom_thieu_dinh_duong"]) == [
        "Thap (<5%)",
        "Khong ro",
        "Khong ro",
        "Khong ro",
    ]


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
def test_lam_sach_bang_rong(bang: pd.DataFrame | None) -> None:
    """Phát DuLieuRongError khi đầu vào rỗng, chỉ có tiêu đề, toàn NaN hoặc None."""
    with pytest.raises(DuLieuRongError):
        lam_sach(bang)  # type: ignore[arg-type]


@pytest.mark.parametrize("cot_bo", COT_BAT_BUOC_COVID)
def test_lam_sach_thieu_cot_covid(covid_tho: pd.DataFrame, cot_bo: str) -> None:
    """Phát ThieuCotError nêu tên cột thiếu khi bảng COVID thiếu cột bắt buộc."""
    with pytest.raises(ThieuCotError, match=cot_bo):
        lam_sach(covid_tho.drop(columns=[cot_bo]))


@pytest.mark.parametrize("cot_bo", COT_BAT_BUOC_FOOD)
def test_lam_sach_thieu_cot_food(food_tho: pd.DataFrame, cot_bo: str) -> None:
    """Phát ThieuCotError nêu tên cột thiếu khi bảng Food thiếu cột bắt buộc."""
    with pytest.raises(ThieuCotError, match=cot_bo):
        lam_sach(food_tho.drop(columns=[cot_bo]))


@pytest.mark.parametrize("cot_thieu", COT_BAT_BUOC_COVID)
def test_lam_sach_cot_toan_gia_tri_thieu_covid(
    covid_tho: pd.DataFrame,
    cot_thieu: str,
) -> None:
    """Phát DuLieuRongError khi bất kỳ cột bắt buộc nào của bảng COVID toàn NaN."""
    covid_tho[cot_thieu] = np.nan

    with pytest.raises(DuLieuRongError, match=cot_thieu):
        lam_sach(covid_tho)


@pytest.mark.parametrize("cot_thieu", COT_BAT_BUOC_FOOD)
def test_lam_sach_cot_toan_gia_tri_thieu_food(
    food_tho: pd.DataFrame,
    cot_thieu: str,
) -> None:
    """Phát DuLieuRongError khi bất kỳ cột bắt buộc nào của bảng Food toàn NaN."""
    food_tho[cot_thieu] = np.nan

    with pytest.raises(DuLieuRongError, match=cot_thieu):
        lam_sach(food_tho)


# Lớp con làm sạch và hàm tĩnh


def test_lop_lam_sach_ke_thua_lop_truu_tuong(cau_hinh: CauHinhDuAn) -> None:
    """Kiểm tra BoLamSachCoSo là lớp trừu tượng và các lớp con ghi đè lam_sach()."""
    with pytest.raises(TypeError):
        BoLamSachCoSo(cau_hinh)  # type: ignore[abstract]

    for lop in (LamSachCovid, LamSachFood):
        assert issubclass(lop, BoLamSachCoSo)
        assert lop.lam_sach is not BoLamSachCoSo.lam_sach
        assert "thong_ke_gan_nhat" in repr(lop(cau_hinh))


@pytest.mark.parametrize(
    ("gia_tri", "ket_qua"),
    [("<2.5", 2.4), (" <2.5 ", 2.4), ("7.5", 7.5), (12, 12.0)],
)
def test_chuan_hoa_gia_tri_nguong_hop_le(gia_tri: object, ket_qua: float) -> None:
    """Kiểm tra chuan_hoa_gia_tri_nguong() đổi đúng chuỗi ngưỡng và số hợp lệ."""
    assert LamSachFood.chuan_hoa_gia_tri_nguong(gia_tri, 2.4) == ket_qua


@pytest.mark.parametrize("gia_tri", [None, np.nan, "abc", True, False, -5, 150])
def test_chuan_hoa_gia_tri_nguong_khong_doi_duoc(gia_tri: object) -> None:
    """Kiểm tra chuan_hoa_gia_tri_nguong() trả NaN với giá trị lỗi/bool/ngoài [0, 100]."""
    assert np.isnan(LamSachFood.chuan_hoa_gia_tri_nguong(gia_tri, 2.4))


# thong_ke_lam_sach


def test_thong_ke_lam_sach_bat_bien_covid(covid_tho: pd.DataFrame) -> None:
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


def test_thong_ke_lam_sach_bat_bien_food(food_tho: pd.DataFrame) -> None:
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


def test_thong_ke_lam_sach_tra_ve_dung_bon_khoa_so_nguyen(
    covid_tho: pd.DataFrame,
) -> None:
    """Kiểm tra thong_ke_lam_sach() trả về đúng 4 khóa theo thứ tự với giá trị int."""
    ket_qua = thong_ke_lam_sach(covid_tho, lam_sach(covid_tho))

    assert list(ket_qua) == [
        "gia_tri_thieu",
        "ban_ghi_trung",
        "kieu_sai",
        "danh_muc_chuan_hoa",
    ]
    assert all(type(gia_tri) is int for gia_tri in ket_qua.values())


def test_thong_ke_lam_sach_khong_thay_doi_tra_ve_khong(
    covid_tho: pd.DataFrame,
    food_tho: pd.DataFrame,
) -> None:
    """Kiểm tra thong_ke_lam_sach(df, df) trả về toàn 0 khi chưa làm sạch."""
    ky_vong = {
        "gia_tri_thieu": 0,
        "ban_ghi_trung": 0,
        "kieu_sai": 0,
        "danh_muc_chuan_hoa": 0,
    }
    assert thong_ke_lam_sach(covid_tho, covid_tho) == ky_vong
    assert thong_ke_lam_sach(food_tho, food_tho) == ky_vong


def test_thong_ke_lam_sach_bang_rong() -> None:
    """Phát DuLieuRongError khi cả hai bảng truyền vào thong_ke_lam_sach() đều rỗng."""
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(pd.DataFrame(), pd.DataFrame())


def test_thong_ke_lam_sach_thieu_bang_sau(covid_tho: pd.DataFrame) -> None:
    """Phát DuLieuRongError khi bảng sau làm sạch truyền vào là None."""
    with pytest.raises(DuLieuRongError):
        thong_ke_lam_sach(covid_tho, None)  # type: ignore[arg-type]
