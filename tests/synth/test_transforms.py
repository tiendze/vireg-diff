import re
import unicodedata
from random import Random

from vireg.schemas import Label
from vireg.synth.transforms import TRANSFORMS, add_negation, change_number, swap_modal


def test_change_number_changes_and_keeps_a_number():
    text = "tối thiểu 14 tín chỉ"
    out = change_number(text, Random(1))
    assert out is not None and out != text
    assert re.search(r"\d+", out)
    assert out.replace(re.search(r"\d+", out).group(), "14") == text


def test_change_number_keeps_decimal_and_percent():
    for seed in range(20):
        out = change_number("chiếm 2,5 phần", Random(seed))
        assert re.fullmatch(r"chiếm \d+,5 phần", out) and out != "chiếm 2,5 phần"
        out = change_number("giảm 10%", Random(seed))
        assert re.fullmatch(r"giảm \d+%", out) and out != "giảm 10%"
        assert int(out.split()[1].rstrip("%")) <= 100


def test_change_number_thousands_stay_well_formed():
    for seed in range(20):
        out = change_number("phạt 1.000.000 đồng", Random(seed))
        assert out != "phạt 1.000.000 đồng"
        assert re.fullmatch(r"phạt \d{1,3}(\.\d{3})+ đồng", out), out


def test_change_number_skips_references_dates_and_codes():
    for text in [
        "theo khoản 2 Điều 3",
        "quy định tại Phụ lục 4 và Mục 5",
        "ngày 5 tháng 6 năm 2020",
        "Luật số 08/2012/QH13",
        "không có số nào",
    ]:
        assert change_number(text, Random(0)) is None, text


def test_change_number_picks_the_quantity_not_the_reference():
    for seed in range(10):
        out = change_number("theo khoản 2 Điều 3, tối thiểu 14 tín chỉ", Random(seed))
        assert out.startswith("theo khoản 2 Điều 3, tối thiểu ") and "14" not in out


def test_swap_modal_leaves_negated_and_non_modal_alone():
    assert swap_modal("Sinh viên không được thi", Random(0)) is None
    assert swap_modal("nằm ở bên phải, không phải là", Random(0)) is None
    assert swap_modal("không có từ nào", Random(0)) is None


def test_swap_modal_replacements():
    assert swap_modal("Sinh viên phải nộp", Random(0)) == "Sinh viên có thể nộp"
    assert swap_modal("Sinh viên được thi lại", Random(0)) == "Sinh viên phải thi lại"
    assert swap_modal("Được thi lại", Random(0)) == "Phải thi lại"
    assert swap_modal("được phép thi", Random(0)) is None


def test_add_negation():
    assert add_negation("Sinh viên được thi lại", Random(0)) == "Sinh viên không được thi lại"
    assert add_negation("Sinh viên không được thi", Random(0)) is None
    assert add_negation("Sinh viên chưa được thi", Random(0)) is None
    assert add_negation("Sinh viên phải thi", Random(0)) is None


def test_add_negation_picks_only_unnegated_occurrence():
    out = add_negation("A được thi, B không được thi", Random(3))
    assert out == "A không được thi, B không được thi"


def test_same_seed_same_output():
    text = "Sinh viên được học 14 tín chỉ và phải nộp 20 hồ sơ, được thi 3 lần"
    for fn, _ in TRANSFORMS.values():
        assert fn(text, Random(7)) == fn(text, Random(7))


def test_transforms_registry_labels():
    assert TRANSFORMS["number"][1] == Label.MODIFIED_NUMBER
    assert TRANSFORMS["modal"][1] == Label.MODIFIED_OBLIGATION
    assert TRANSFORMS["negation"][1] == Label.MODIFIED_OBLIGATION


def test_outputs_stay_nfc():
    text = "Sinh viên được học 14 tín chỉ và phải nộp hồ sơ"
    for fn, _ in TRANSFORMS.values():
        out = fn(text, Random(0))
        assert out == unicodedata.normalize("NFC", out)
