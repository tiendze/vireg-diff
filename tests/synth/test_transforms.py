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


def test_swap_modal_never_garbles_phai_duoc():
    for seed in range(50):
        out = swap_modal("Nhà trường phải được trường cung cấp tài liệu", Random(seed))
        assert out is None or "phải phải" not in out
        out = swap_modal("Học phần phải được trường cung cấp", Random(seed))
        assert out is not None and "phải phải" not in out


def test_passive_duoc_is_not_a_modal_or_a_negation_target():
    for text in [
        "học phần đã được đánh giá theo thang điểm",
        "thí sinh được trường sắp xếp vào học",
        "văn bản được ban hành theo quy định",
        "sinh viên đang được cấp học bổng",
        "kết quả cũng được ghi vào học bạ",
        "số tín chỉ mà sinh viên đã tích lũy được, tính từ đầu khóa",
        "những gì sinh viên làm được",
    ]:
        for seed in range(10):
            assert swap_modal(text, Random(seed)) is None, text
            assert add_negation(text, Random(seed)) is None, text


def test_permission_duoc_still_works_next_to_passive_ones():
    for seed in range(10):
        assert swap_modal("Sinh viên được thi lại", Random(seed)) == "Sinh viên phải thi lại"
        assert add_negation("Sinh viên được thi lại", Random(seed)) == "Sinh viên không được thi lại"
        out = add_negation("Học phần đã được đánh giá, sinh viên được thi lại", Random(seed))
        assert out == "Học phần đã được đánh giá, sinh viên không được thi lại"


def test_change_number_differs_from_every_other_number():
    for seed in range(100):
        out = change_number("từ 5 đến 6 tín chỉ", Random(seed))
        assert out is not None
        a, b = map(int, re.findall(r"\d+", out))
        assert a != b


def test_conditional_and_extra_passive_duoc_are_skipped():
    for text in [
        "Nếu được chấp nhận, sinh viên sẽ học tiếp",
        "Chương trình đào tạo được xây dựng theo đơn vị tín chỉ",
        "Sinh viên được miễn trừ các học phần",
        "Sinh viên được miễn học phí",
    ]:
        for seed in range(10):
            assert swap_modal(text, Random(seed)) is None, text
            assert add_negation(text, Random(seed)) is None, text


def test_change_number_skips_cohorts_reference_lists_and_markers():
    for text in [
        "học viên từ khoá 72 trở đi",
        "học viên từ khóa 72 trở đi",
        "các trường hợp nêu tại khoản 1,2,3, 4 của Điều này",
        "theo Điều 5, 6 và 7",
        "theo Điều 5 hoặc 6",
        "đạt yêu cầu.\n5.2. Ra đề thi",
        "xem mục 1.2.3",
        "xem 4.4 bên dưới",
        "5. Nội dung",
        "a) nội dung\n2) nội dung khác",
    ]:
        for seed in range(10):
            out = change_number(text, Random(seed))
            assert out is None, (text, out)


def test_change_number_keeps_the_quantity_next_to_a_skipped_list():
    for seed in range(10):
        out = change_number("theo khoản 1,2,3, 4, tối thiểu 14 tín chỉ", Random(seed))
        assert out.startswith("theo khoản 1,2,3, 4, tối thiểu ") and "14" not in out


def test_change_number_keeps_ranges_ordered():
    cases = [
        ("từ 5 đến 6 tín chỉ", r"từ (\d+) đến (\d+) tín chỉ"),
        ("thang điểm 10 (từ 0 đến 10)", r"thang điểm \d+ \(từ (\d+) đến (\d+)\)"),
        ("có từ 3-7 giảng viên", r"có từ (\d+)-(\d+) giảng viên"),
        ("từ 2 – 4 học phần", r"từ (\d+) – (\d+) học phần"),
        ("Từ 3,6 đến 4,0: Xuất sắc", r"Từ (\d+),6 đến (\d+),0: Xuất sắc"),
        ("Từ 1,0 đến cận 2,0: Yếu", r"Từ (\d+),0 đến cận (\d+),0: Yếu"),
    ]
    for text, pattern in cases:
        edited = 0
        for seed in range(100):
            out = change_number(text, Random(seed))
            if out is None:
                continue
            edited += 1
            groups = [float(g) for g in re.fullmatch(pattern, out).groups()]
            if len(groups) == 2:
                assert groups[0] < groups[1], (text, out)
        assert edited, text


def test_change_number_never_leaves_the_range_even_when_that_is_the_only_edit():
    for seed in range(30):
        out = change_number("Từ 1,0 đến cận 2,0: Yếu", Random(seed))
        assert out is None or int(re.search(r"cận (\d+)", out).group(1)) > 1
        assert change_number("từ 0 đến 1", Random(seed)) != "từ 0 đến 0"


def test_change_number_never_produces_zero():
    for text, pattern in [
        ("Dưới 1,0: Kém", r"Dưới (\d+),0: Kém"),
        ("kiểu 2 văn bằng", r"kiểu (\d+) văn bằng"),
        ("cộng với 1 học phần", r"cộng với (\d+) học phần"),
    ]:
        results = {change_number(text, Random(seed)) for seed in range(200)}
        assert results - {None}, text
        for out in results - {None}:
            assert int(re.fullmatch(pattern, out).group(1)) >= 1, out


def test_vẫn_được_giữ_is_not_a_modal_or_a_negation_target():
    for text in ["Kết quả đăng ký vẫn được giữ nguyên", "Điểm được giữ lại để tính"]:
        for seed in range(10):
            assert swap_modal(text, Random(seed)) is None, text
            assert add_negation(text, Random(seed)) is None, text

def test_change_number_skips_time_quantities():
    # a number of time units is a deadline (MODIFIED_DEADLINE), not MODIFIED_NUMBER
    for text in [
        "2 tuần", "trong 4 năm", "20 giờ", "30 tuần", "5 ngày làm việc", "45 phút", "3 tháng",
        "2 học kỳ chính", "1 kỳ", "15 buổi", "1,5 năm", "1.000 giờ", "Trong 2 Tuần",
        "từ 2 đến 3 năm", "2-3 tuần", "từ 2 – 4 tháng", "từ 1,5 đến 2,5 năm",
    ]:
        for seed in range(10):
            assert change_number(text, Random(seed)) is None, text


def test_change_number_edits_only_the_quantity_next_to_a_time_span():
    for seed in range(30):
        out = change_number("tối thiểu 14 tín chỉ trong 2 năm", Random(seed))
        assert out is not None
        m = re.fullmatch(r"tối thiểu (\d+) tín chỉ trong 2 năm", out)
        assert m and m.group(1) != "14", out


def test_passive_duoc_before_an_agent_is_not_a_modal_or_a_negation_target():
    for text in [
        "sau khi được phòng Đào tạo chấp thuận",
        "đề tài được giảng viên hướng dẫn đồng ý",
        "hồ sơ được người có thẩm quyền ký",
        "danh sách được cán bộ quản lý kiểm tra",
    ]:
        for seed in range(10):
            assert swap_modal(text, Random(seed)) is None, text
            assert add_negation(text, Random(seed)) is None, text


def test_duoc_before_tu_is_a_complement_not_a_permission():
    text = "số tín chỉ tích lũy được từ đầu khóa học"
    for seed in range(10):
        assert swap_modal(text, Random(seed)) is None, text
        assert add_negation(text, Random(seed)) is None, text


def test_passive_duoc_quy_doi_is_not_a_modal_or_a_negation_target():
    text = "điểm chữ của học phần được quy đổi về điểm số"
    for seed in range(10):
        assert swap_modal(text, Random(seed)) is None, text
        assert add_negation(text, Random(seed)) is None, text
