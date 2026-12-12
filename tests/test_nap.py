"""Kiểm thử đơn vị offline cho hàm nap_du_lieu và lớp NapCsv."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

# Bổ sung thư mục src/ theo đường dẫn tương đối để `pytest -q` tại thư mục gốc luôn tìm thấy gói.
THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from covid_19 import nap_du_lieu
from covid_19.lop_co_so import (
    LoiDuAn,
    LoiNapDuLieuError,
    ThieuCotError,
)
from covid_19.nap import NapCsv


def _ghi_csv_mau(duong_dan: Path, noi_dung: str, ma_hoa: str = "utf-8-sig") -> Path:
    """Tạo tệp CSV tạm trong thư mục kiểm thử với nội dung và bảng mã chỉ định."""
    duong_dan.write_text(noi_dung, encoding=ma_hoa)
    return duong_dan


def test_nap_du_lieu_thanh_cong_covid(tmp_path: Path) -> None:
    """Đọc thành công tệp CSV lược đồ COVID có BOM, khoảng trắng tên cột và không ghi tệp."""
    noi_dung = (
        "  Unnamed: 0 ,  country  , iso_code , date , people_vaccinated , "
        "people_fully_vaccinated , New_deaths , population , ratio \n"
        "0,  Viet Nam  ,VNM,2021-06-01,1000000,500000,-5,98000000,1.02\n"
        "1,Côte d'Ivoire,CIV,2021-06-02,200000,100000,2,26000000,0.77\n"
    )
    tep_csv = _ghi_csv_mau(tmp_path / "du_lieu_covid_bat_ky.csv", noi_dung)
    noi_dung_goc_bytes = tep_csv.read_bytes()
    tep_truoc_khi_nap = sorted(p.name for p in tmp_path.iterdir())

    df_tu_path = nap_du_lieu(tep_csv)
    df_tu_str = nap_du_lieu(str(tep_csv))

    assert isinstance(df_tu_path, pd.DataFrame)
    assert df_tu_path.equals(df_tu_str)
    assert df_tu_path.shape == (2, 9)
    assert list(df_tu_path.columns) == [
        "Unnamed: 0",
        "country",
        "iso_code",
        "date",
        "people_vaccinated",
        "people_fully_vaccinated",
        "New_deaths",
        "population",
        "ratio",
    ]
    # Giá trị trong các ô phải được giữ nguyên bản, không bị làm sạch sớm ở khâu nạp.
    assert df_tu_path.loc[0, "country"] == "  Viet Nam  "
    assert df_tu_path.loc[0, "New_deaths"] == -5
    assert df_tu_path.loc[1, "country"] == "Côte d'Ivoire"

    # Đảm bảo nap_du_lieu không tạo thêm tệp và không sửa tệp gốc.
    assert sorted(p.name for p in tmp_path.iterdir()) == tep_truoc_khi_nap
    assert tep_csv.read_bytes() == noi_dung_goc_bytes


def test_nap_du_lieu_thanh_cong_food(tmp_path: Path) -> None:
    """Đọc thành công tệp CSV lược đồ Food có khoảng trắng thừa trong tên cột và giá trị gốc."""
    noi_dung = (
        "  Country  , Undernourished ,  Obesity , Animal   Products , Vegetal  Products \n"
        "Vietnam,<2.5,2.1,12.5,37.5\n"
        "Taiwan*,6.2,,15.0,35.0\n"
    )
    tep_food = _ghi_csv_mau(tmp_path / "nguon_thuc_pham_thu.csv", noi_dung)
    tep_truoc_khi_nap = sorted(p.name for p in tmp_path.iterdir())

    df = nap_du_lieu(tep_food)

    assert isinstance(df, pd.DataFrame)
    assert df.shape == (2, 5)
    assert list(df.columns) == [
        "Country",
        "Undernourished",
        "Obesity",
        "Animal Products",
        "Vegetal Products",
    ]
    assert df.loc[0, "Undernourished"] == "<2.5"
    assert df.loc[1, "Country"] == "Taiwan*"
    assert pd.isna(df.loc[1, "Obesity"])
    assert sorted(p.name for p in tmp_path.iterdir()) == tep_truoc_khi_nap


def test_nap_du_lieu_duong_dan_khong_ton_tai(tmp_path: Path) -> None:
    """Phát LoiNapDuLieuError (lớp con LoiDuAn) nêu rõ tên tệp khi đường dẫn không tồn tại."""
    duong_dan_thieu = tmp_path / "khong_ton_tai.csv"

    with pytest.raises(LoiNapDuLieuError) as thong_tin_loi:
        nap_du_lieu(duong_dan_thieu)

    assert isinstance(thong_tin_loi.value, LoiDuAn)
    assert "khong_ton_tai.csv" in str(thong_tin_loi.value)


@pytest.mark.parametrize("duong_dan_sai", ["", "   ", None, 123, True])
def test_nap_du_lieu_duong_dan_khong_hop_le(duong_dan_sai: object) -> None:
    """Phát LoiNapDuLieuError khi truyền đường dẫn rỗng hoặc sai kiểu dữ liệu."""
    with pytest.raises(LoiNapDuLieuError) as thong_tin_loi:
        nap_du_lieu(duong_dan_sai)  # type: ignore[arg-type]

    assert isinstance(thong_tin_loi.value, LoiDuAn)


def test_nap_du_lieu_duong_dan_la_thu_muc(tmp_path: Path) -> None:
    """Phát LoiNapDuLieuError khi đường dẫn trỏ vào thư mục thay vì tệp CSV."""
    with pytest.raises(LoiNapDuLieuError) as thong_tin_loi:
        nap_du_lieu(tmp_path)

    assert isinstance(thong_tin_loi.value, LoiDuAn)


def test_nap_du_lieu_thieu_cot_bat_buoc_covid(tmp_path: Path) -> None:
    """Phát ThieuCotError nêu rõ tên tệp và cột thiếu khi tệp COVID thiếu cột bắt buộc."""
    # Thiếu cột bắt buộc `population`.
    noi_dung = (
        "country,iso_code,date,people_vaccinated,people_fully_vaccinated,New_deaths,ratio\n"
        "Vietnam,VNM,2021-06-01,1000000,500000,1,1.02\n"
    )
    tep_thieu = _ghi_csv_mau(tmp_path / "covid_thieu_cot.csv", noi_dung)

    with pytest.raises(ThieuCotError) as thong_tin_loi:
        nap_du_lieu(tep_thieu)

    assert isinstance(thong_tin_loi.value, LoiDuAn)
    assert "covid_thieu_cot.csv" in str(thong_tin_loi.value)
    assert "population" in str(thong_tin_loi.value)


def test_nap_du_lieu_thieu_cot_bat_buoc_food(tmp_path: Path) -> None:
    """Phát ThieuCotError nêu rõ tên tệp và cột thiếu khi tệp Food thiếu cột bắt buộc."""
    # Thiếu cột bắt buộc `Undernourished`.
    noi_dung = (
        "Country,Obesity,Animal Products,Vegetal Products\n"
        "Vietnam,2.1,12.5,37.5\n"
    )
    tep_thieu = _ghi_csv_mau(tmp_path / "food_thieu_cot.csv", noi_dung)

    with pytest.raises(ThieuCotError) as thong_tin_loi:
        nap_du_lieu(tep_thieu)

    assert isinstance(thong_tin_loi.value, LoiDuAn)
    assert "food_thieu_cot.csv" in str(thong_tin_loi.value)
    assert "Undernourished" in str(thong_tin_loi.value)


def test_nap_du_lieu_thieu_toan_bo_cot_bat_buoc(tmp_path: Path) -> None:
    """Phát ThieuCotError khi tệp CSV không chứa cột nào khớp lược đồ bắt buộc."""
    tep_la = _ghi_csv_mau(tmp_path / "cot_khong_lien_quan.csv", "cot_a,cot_b\n1,2\n")

    with pytest.raises(ThieuCotError) as thong_tin_loi:
        nap_du_lieu(tep_la)

    assert isinstance(thong_tin_loi.value, LoiDuAn)
    assert "cot_khong_lien_quan.csv" in str(thong_tin_loi.value)


@pytest.mark.parametrize(
    ("ten_tep", "noi_dung"),
    [
        ("tep_rong_0_byte.csv", ""),
        ("tep_chi_khoang_trang.csv", "   \n\n  "),
    ],
)
def test_nap_du_lieu_tep_rong_khong_noi_dung(
    tmp_path: Path,
    ten_tep: str,
    noi_dung: str,
) -> None:
    """Phát LoiNapDuLieuError (không rò EmptyDataError) khi tệp rỗng không có cột."""
    tep_rong = _ghi_csv_mau(tmp_path / ten_tep, noi_dung, ma_hoa="utf-8")

    with pytest.raises(LoiNapDuLieuError) as thong_tin_loi:
        nap_du_lieu(tep_rong)

    assert isinstance(thong_tin_loi.value, LoiDuAn)
    assert ten_tep in str(thong_tin_loi.value)


def test_nap_du_lieu_loi_ma_hoa_va_cu_phap_csv(tmp_path: Path) -> None:
    """Phát LoiNapDuLieuError (không rò UnicodeDecodeError/ParserError) khi tệp hỏng."""
    tep_nhi_phan = tmp_path / "loi_utf8.csv"
    tep_nhi_phan.write_bytes(b"\xff\xfe\x80\x81")

    with pytest.raises(LoiNapDuLieuError) as loi_ma_hoa:
        nap_du_lieu(tep_nhi_phan)
    assert isinstance(loi_ma_hoa.value, LoiDuAn)
    assert "loi_utf8.csv" in str(loi_ma_hoa.value)

    tep_sai_cu_phap = _ghi_csv_mau(
        tmp_path / "sai_cu_phap.csv",
        'country,iso_code\n"Vietnam,VNM\n',
        ma_hoa="utf-8",
    )
    with pytest.raises(LoiNapDuLieuError) as loi_cu_phap:
        nap_du_lieu(tep_sai_cu_phap)
    assert isinstance(loi_cu_phap.value, LoiDuAn)
    assert "sai_cu_phap.csv" in str(loi_cu_phap.value)


def test_nap_csv_thuoc_tinh_va_chuan_hoa_ten_cot(tmp_path: Path) -> None:
    """Kiểm tra thuộc tính chỉ đọc, __repr__, chuan_hoa_ten_cot và tính bất biến cot_bat_buoc."""
    tep_mau = _ghi_csv_mau(tmp_path / "bang_mau.csv", "  a  , b\tc \n1,2\n")
    danh_sach_cot = ["a", "b c"]

    bo_nap = NapCsv(duong_dan=tep_mau, cot_bat_buoc=danh_sach_cot)
    # Thay đổi danh sách gốc bên ngoài không được làm thay đổi trạng thái nội bộ của NapCsv.
    danh_sach_cot.append("cot_them_ngoai")

    assert bo_nap.ten_nguon == "bang_mau"
    assert bo_nap.duong_dan == tep_mau
    assert "NapCsv(" in repr(bo_nap)
    assert NapCsv.chuan_hoa_ten_cot(["  country  ", "Animal   Products\t"]) == [
        "country",
        "Animal Products",
    ]

    df = bo_nap.nap()
    assert list(df.columns) == ["a", "b c"]
    assert len(df) == 1


def test_nap_csv_tham_so_khong_hop_le(tmp_path: Path) -> None:
    """Phát LoiNapDuLieuError (không rò TypeError hay tách từng ký tự) khi tham số NapCsv sai."""
    tep_mau = _ghi_csv_mau(tmp_path / "hop_le.csv", "country,iso_code\nVietnam,VNM\n")

    with pytest.raises(LoiNapDuLieuError) as loi_ma_hoa_la:
        NapCsv(duong_dan=tep_mau, ma_hoa="bang-ma-khong-ton-tai").nap()
    assert isinstance(loi_ma_hoa_la.value, LoiDuAn)

    for ma_hoa_sai in ("", "   ", None, 123):
        with pytest.raises(LoiNapDuLieuError) as loi_ma_hoa_sai:
            NapCsv(duong_dan=tep_mau, ma_hoa=ma_hoa_sai)  # type: ignore[arg-type]
        assert isinstance(loi_ma_hoa_sai.value, LoiDuAn)

    for cot_sai in ("country", 123, ["country", ""]):
        with pytest.raises(LoiNapDuLieuError) as loi_cot_sai:
            NapCsv(duong_dan=tep_mau, cot_bat_buoc=cot_sai)  # type: ignore[arg-type]
        assert isinstance(loi_cot_sai.value, LoiDuAn)


def test_nap_du_lieu_chi_co_tieu_de_khong_dong(tmp_path: Path) -> None:
    """Nạp tệp CSV chỉ có dòng tiêu đề đủ cột bắt buộc trả về DataFrame 0 dòng."""
    tieu_de = "Country,Undernourished,Obesity,Animal Products,Vegetal Products\n"
    tep_khong_dong = _ghi_csv_mau(tmp_path / "chi_co_tieu_de.csv", tieu_de)

    df = nap_du_lieu(tep_khong_dong)

    assert isinstance(df, pd.DataFrame)
    assert len(df) == 0
    assert list(df.columns) == [
        "Country",
        "Undernourished",
        "Obesity",
        "Animal Products",
        "Vegetal Products",
    ]


def test_nap_du_lieu_duong_dan_chua_ky_tu_nul() -> None:
    """Phát LoiNapDuLieuError (không rò ValueError) khi đường dẫn chứa ký tự NUL."""
    with pytest.raises(LoiNapDuLieuError) as thong_tin_loi:
        nap_du_lieu("duong_dan_loi\x00.csv")

    assert isinstance(thong_tin_loi.value, LoiDuAn)


def test_nap_du_lieu_cot_trung_sau_chuan_hoa(tmp_path: Path) -> None:
    """Phát LoiNapDuLieuError khi tệp CSV có hai cột trùng tên sau chuẩn hóa."""
    noi_dung = (
        "Country, Country ,Undernourished,Obesity,Animal Products,Vegetal Products\n"
        "Vietnam,Vietnam,<2.5,2.1,12.5,37.5\n"
    )
    tep_trung = _ghi_csv_mau(tmp_path / "cot_trung.csv", noi_dung)

    with pytest.raises(LoiNapDuLieuError) as thong_tin_loi:
        nap_du_lieu(tep_trung)

    assert isinstance(thong_tin_loi.value, LoiDuAn)
    assert "Country" in str(thong_tin_loi.value)


def test_nap_du_lieu_khong_ghi_log_thanh_cong_khi_thieu_cot(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Không ghi log nạp thành công khi tệp thất bại ở bước kiểm tra cột bắt buộc."""
    tep_thieu = _ghi_csv_mau(tmp_path / "thieu_cot_log.csv", "cot_a,cot_b\n1,2\n")

    with (
        caplog.at_level("INFO", logger="covid_19.nap"),
        pytest.raises(ThieuCotError),
    ):
        nap_du_lieu(tep_thieu)

    assert caplog.records == []


def test_nap_csv_chuan_hoa_khoang_trang_va_ca_bien_dau_vao(tmp_path: Path) -> None:
    """Kiểm tra chuẩn hóa khoảng trắng ở đường dẫn/cot_bat_buoc và bảo vệ kiểu biên."""
    tep_mau = _ghi_csv_mau(tmp_path / "khoang_trang.csv", "  a  , b\tc \n1,2\n")

    bo_nap = NapCsv(duong_dan=f"  {tep_mau}  ", cot_bat_buoc=["  a  ", "b   c"])
    df = bo_nap.nap()
    assert list(df.columns) == ["a", "b c"]
    assert len(df) == 1

    for dau_vao_sai in ("country", b"country", None, 123):
        with pytest.raises(LoiNapDuLieuError) as loi_cot:
            NapCsv.chuan_hoa_ten_cot(dau_vao_sai)  # type: ignore[arg-type]
        assert isinstance(loi_cot.value, LoiDuAn)

    with pytest.raises(LoiNapDuLieuError) as loi_df:
        bo_nap.kiem_tra_cot_bat_buoc(None)  # type: ignore[arg-type]
    assert isinstance(loi_df.value, LoiDuAn)
