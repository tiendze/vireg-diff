import json
import shutil
import unicodedata

import pytest

from tests.helpers import FIX, ROOT
from vireg.cli import main
from vireg.config import RunConfig
from vireg.io import read_tree
from vireg.parsing.extract import extract_text
from vireg.parsing.normalize import drop_repeated_lines, normalize_text
from vireg.parsing.refs import term_usage, unresolved_refs
from vireg.parsing.stage import find_raw_file, run
from vireg.parsing.stats import tree_stats
from vireg.parsing.structure import ParseError, build_tree, numbering_warnings, validate_tree
from vireg.paths import Paths
from vireg.pipeline import StageOpts

P = "t@old/"

SAMPLE = """QUY CHẾ ĐÀO TẠO
Căn cứ Luật Giáo dục đại học;
Chương I: QUY ĐỊNH CHUNG
Điều 1. Phạm vi
Quy chế này áp dụng đối với sinh viên.
Điều 2. Giải thích từ ngữ
Trong Quy chế này, các từ ngữ dưới đây được hiểu như sau:
1. Tín chỉ là đơn vị đo khối lượng học tập.
2. Học phần là khối lượng kiến thức gồm:
a) Học phần bắt buộc là học phần chứa nội dung chính;
b) Học phần tự chọn là học phần sinh viên được chọn.
3. Cảnh báo học vụ là hình thức nhắc nhở.
Chương II
ĐÀO TẠO
Mục 1. ĐĂNG KÝ HỌC
Điều 3. Đăng ký học
1. Sinh viên phải đăng ký tối thiểu 14 tín chỉ.
30. Dòng này bắt đầu bằng số nhưng không phải khoản mới.
2. Việc đăng ký thực hiện trực tuyến theo điểm a khoản 2 Điều 2.
Mục 2. XỬ LÝ
Điều 4. Cảnh báo
Sinh viên bị cảnh báo theo khoản 1 Điều 3 và Điều 5 Luật Giáo dục đại học.
Điều 5. Hiệu lực
Quy chế có hiệu lực từ ngày ký.
Nơi nhận:
- Như Điều 5;"""


def build(text: str, side: str = "old"):
    return build_tree(normalize_text(text), "t", side, "x.txt")  # type: ignore[arg-type]


# --- normalize -------------------------------------------------------------------------------


def test_normalize_nfc_and_whitespace():
    decomposed = unicodedata.normalize("NFD", "Điều 1. Phạm vi")
    assert decomposed != "Điều 1. Phạm vi"
    assert normalize_text(decomposed) == "Điều 1. Phạm vi"
    raw = "Điều 1. A\r\n\r\n   nội\xa0dung " + chr(0x200B) + "  hai\t\r\n"
    assert normalize_text(raw) == "Điều 1. A\nnội dung hai"


def test_normalize_drops_page_furniture_but_keeps_structure():
    raw = "Điều 1. A\n12\nTrang 3/10\n- 4 -\nCÔNG BÁO/Số 123 + 124/Ngày 01-02-2021\n1. Nội dung\n"
    assert normalize_text(raw) == "Điều 1. A\n1. Nội dung"


def test_drop_repeated_lines_keeps_structural_lines():
    bodies = ["Sinh viên đăng ký học", "Sinh viên được thi lại", "Sinh viên bảo lưu", "Nghỉ học"]
    pages = [
        f"TRƯỜNG ĐẠI HỌC X - QUY CHẾ\nĐiều {i}. Tên\n{body}\nTrang {i}"
        for i, body in enumerate(bodies, 1)
    ]
    cleaned = drop_repeated_lines(pages)
    assert cleaned[1] == "Điều 2. Tên\nSinh viên được thi lại"
    assert drop_repeated_lines(pages[:2]) == pages[:2]  # too few pages to tell


# --- structure -------------------------------------------------------------------------------


def test_sample_tree_shape():
    tree = build(SAMPLE)
    assert [n.id.removeprefix(P) for n in tree.nodes] == [
        "c1", "d1", "d2", "d2/k1", "d2/k2", "d2/k2/pa", "d2/k2/pb", "d2/k3",
        "c2", "d3", "d3/k1", "d3/k2", "d4", "d5",
    ]
    by = {n.id.removeprefix(P): n for n in tree.nodes}
    assert by["c1"].title == "QUY ĐỊNH CHUNG"  # title on the same line
    assert by["c2"].title == "ĐÀO TẠO"  # title on the next line
    assert by["d1"].parent_id == P + "c1"
    assert by["d3"].parent_id == P + "c2"
    assert by["d2/k2/pa"].parent_id == P + "d2/k2"
    assert by["d2/k2/pa"].level == "diem"
    assert by["d5"].text == "Quy chế có hiệu lực từ ngày ký."  # trailer "Nơi nhận" excluded
    assert "Mục 2" not in by["d3"].text  # a Mục line ends the previous Điều
    assert "30. Dòng này" in by["d3/k1"].text  # out-of-sequence number is not a Khoản
    validate_tree(tree)


def test_sample_refs_and_terms():
    tree = build(SAMPLE)
    by = {n.id.removeprefix(P): n for n in tree.nodes}
    assert by["d3/k2"].refs == [P + "d2/k2/pa"]
    assert by["d3"].refs == [P + "d2/k2/pa"]  # a parent also carries its children's references
    assert by["d3/k1"].refs == []
    # "Điều 5 Luật Giáo dục đại học" points to another document: only khoản 1 Điều 3 is kept
    assert by["d4"].refs == [P + "d3/k1"]
    assert by["c2"].refs == []
    assert tree.terms == {
        "tín chỉ": P + "d2/k1",
        "học phần bắt buộc": P + "d2/k2/pa",
        "học phần tự chọn": P + "d2/k2/pb",
        "cảnh báo học vụ": P + "d2/k3",
    }


def test_refs_to_missing_targets():
    tree = build("Điều 1. A\n1. Xem khoản 9 Điều 2 và Điều 99.\nĐiều 2. B\nNội dung.")
    k1 = tree.node(P + "d1/k1")
    # khoản 9 does not exist -> falls back to the Điều; Điều 99 does not exist -> dropped
    assert k1.refs == [P + "d2"]


def ids(tree) -> list[str]:
    return [n.id.removeprefix(P) for n in tree.nodes]


def test_points_directly_under_dieu():
    tree = build("Điều 6. Quyền\na) Được học\nb) Được thi\nc) Được cấp bằng")
    assert ids(tree) == ["d6", "d6/pa", "d6/pb", "d6/pc"]


@pytest.mark.parametrize("letters", ["abcdđeg", "abcdefg", "abcdeg", "abcdđefg"])
def test_point_letters_vietnamese_and_latin_order(letters):
    tree = build("Điều 1. A\n1. Gồm:\n" + "\n".join(f"{c}) Nội dung {c}" for c in letters))
    assert ids(tree) == ["d1", "d1/k1", *(f"d1/k1/p{c}" for c in letters)]
    assert numbering_warnings(tree) == []


def test_skipped_khoan_number_keeps_printed_number():
    # p4/old Điều 13: the source goes 1 -> 3
    tree = build("Điều 13. A\n1. Một:\na) x\n3. Ba:\na) y\n4. Bốn")
    assert ids(tree) == ["d13", "d13/k1", "d13/k1/pa", "d13/k3", "d13/k3/pa", "d13/k4"]
    assert tree.node(P + "d13/k1/pa").text == "x"
    assert numbering_warnings(tree) == ["d13/k3: jumps from 1 to 3"]


def test_number_out_of_order_is_text_when_the_skipped_one_comes_later():
    tree = build("Điều 1. A\n1. Một\n3. Dòng chen\n2. Hai\n3. Ba")
    assert ids(tree) == ["d1", "d1/k1", "d1/k2", "d1/k3"]
    assert numbering_warnings(tree) == ["d1/k1: line not a node: '3. Dòng chen'"]


def test_large_jump_is_text():
    tree = build("Điều 1. A\n1. Một\n30. Dòng chen")
    assert ids(tree) == ["d1", "d1/k1"]


def test_repeated_khoan_number_gets_suffix():
    # p4/new Điều 8: two Khoản numbered 3
    tree = build("Điều 8. A\n1. Một\n2. Hai\n3. Ba\na) x\n3. Ba nữa\na) y\n4. Bốn")
    assert ids(tree) == ["d8", "d8/k1", "d8/k2", "d8/k3", "d8/k3/pa",
                         "d8/k3_2", "d8/k3_2/pa", "d8/k4"]
    assert tree.node(P + "d8/k3_2").number == "3"
    assert tree.node(P + "d8/k3_2/pa").parent_id == P + "d8/k3_2"
    assert numbering_warnings(tree) == ["d8/k3_2: repeats number 3"]


def test_nested_list_restarting_at_one_is_text():
    # p5/old Điều 10 khoản 5: "5.1." and "5.2." each hold their own 1., 2., ... list; the nested
    # "2." must not become a second Khoản 2
    tree = build("Điều 10. A\n1. Một\n2. Hai\n2.1. Mục\n1. x\n2. y\n3. Ba")
    assert ids(tree) == ["d10", "d10/k1", "d10/k2", "d10/k3"]
    assert numbering_warnings(tree) == [
        "d10/k2: line not a node: '1. x'", "d10/k2: line not a node: '2. y'",
    ]


def test_skipped_and_repeated_point_letters():
    tree = build("Điều 9. A\n1. Gồm:\na) Một\nc) Ba\nc) Ba nữa\na) Lặp")
    assert ids(tree) == ["d9", "d9/k1", "d9/k1/pa", "d9/k1/pc", "d9/k1/pc_2"]
    assert numbering_warnings(tree) == [
        "d9/k1/pc: jumps from a to c", "d9/k1/pc_2: repeats number c",
        "d9/k1/pc_2: line not a node: 'a) Lặp'",
    ]


REF_DOC = """Điều 3. B
1. Một
2. {text}
3. Ba
Điều 5. C
1. Một
2. Hai:
a) x
b) y
3. Ba
Điều 6. D
Nội dung."""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("khoản 2 Điều 5", ["d5/k2"]),
        ("khoản 2, Điều 5", ["d5/k2"]),
        ("điểm a khoản 2 Điều 5", ["d5/k2/pa"]),
        ("các điểm a, điểm b, khoản 2 của Điều 5", ["d5/k2/pa", "d5/k2/pb"]),
        ("điểm a và b khoản 2 Điều 5", ["d5/k2/pa", "d5/k2/pb"]),
        ("khoản 1 và khoản 2 Điều 5", ["d5/k1", "d5/k2"]),
        ("các khoản 1, 2 và 3 Điều 5", ["d5/k1", "d5/k2", "d5/k3"]),
        ("Điều 5 và Điều 6", ["d5", "d6"]),
        ("khoản 3 Điều này", ["d3/k3"]),
        ("khoản 1,3 của Điều này", ["d3/k1", "d3/k3"]),
        ("vi phạm Điều này", ["d3"]),
        ("khoản 1 và khoản 2 Điều 5 Luật Giáo dục đại học", []),
    ],
)
def test_ref_forms(text, expected):
    tree = build(REF_DOC.replace("{text}", text))
    assert tree.node(P + "d3/k2").refs == [P + e for e in expected]


def test_ref_to_skipped_khoan_uses_next_one_and_warns():
    # p4/old Điều 13: the Khoản printed "3." is the one the text calls "khoản 2"
    tree = build(
        "Điều 13. A\n1. Gồm:\na) Không thuộc khoản 2 Điều này.\n3. Ba:\na) x\n4. Bốn\n"
        "Điều 14. B\nTheo điểm a khoản 2 Điều 13."
    )
    assert tree.node(P + "d13/k1/pa").refs == [P + "d13/k3"]
    assert tree.node(P + "d13/k1").refs == [P + "d13/k3"]
    assert tree.node(P + "d14").refs == [P + "d13/k3/pa"]
    assert numbering_warnings(tree) == [
        "d13/k1/pa: 'khoản 2 Điều này' does not exist, using d13/k3",
        "d13/k3: jumps from 1 to 3",
        "d14: 'điểm a khoản 2 Điều 13' does not exist, using d13/k3",
    ]


def test_ref_past_last_khoan_falls_back_to_dieu():
    tree = build("Điều 1. A\n1. Một\n3. Ba\nĐiều 2. B\nTheo khoản 9 Điều 1.")
    assert tree.node(P + "d2").refs == [P + "d1"]
    assert numbering_warnings(tree) == ["d1/k3: jumps from 1 to 3"]


def test_external_ref_to_skipped_khoan_is_ignored():
    tree = build("Điều 1. A\n1. Một\n3. Ba\nĐiều 2. B\nTheo khoản 2 Điều 1 Luật Giáo dục.")
    assert tree.node(P + "d2").refs == []
    assert numbering_warnings(tree) == ["d1/k3: jumps from 1 to 3"]


def test_empty_dieu_and_duplicate_ids():
    tree = build("Điều 1. A\nĐiều 2. B\nNội dung.")
    assert tree.node(P + "d1").text == ""
    tree = build("Chương I\nĐiều 3. B\nNơi nhận:")  # empty Điều right before the trailer
    assert tree.node(P + "d3").text == ""
    with pytest.raises(ParseError, match="duplicate id"):
        build("Điều 1. A\nx\nĐiều 1. B\ny")


def test_appendix_marker_is_strict_and_resets_parent():
    text = (
        "Chương I\nCHUNG\nĐiều 1. A\nPhụ lục 1 ban hành kèm theo Quy chế này quy định mẫu đơn.\n"
        "Điều 2. B\nnội dung\nPHỤ LỤC 1\nMẫu đơn\nĐiều 7. Nằm sau phụ lục\nx"
    )
    tree = build(text)
    assert "Phụ lục 1 ban hành" in tree.node(P + "d1").text  # ordinary sentence stays in Điều 1
    assert "PHỤ LỤC" not in tree.node(P + "d2").text  # the heading ends Điều 2
    assert tree.node(P + "d2").parent_id == P + "c1"
    assert tree.node(P + "d7").parent_id is None  # after the appendix: no chapter any more


def test_no_chuong_means_no_parent():
    tree = build("Điều 1. A\nx")
    assert tree.node(P + "d1").parent_id is None


# --- toy fixture ---------------------------------------------------------------------------------


@pytest.mark.parametrize("side", ["old", "new"])
def test_toy_matches_hand_built_fixture(side):
    text = normalize_text(extract_text(FIX / f"{side}.txt"))
    tree = build_tree(text, "toy", side, f"tests/fixtures/toy/{side}.txt")  # type: ignore[arg-type]
    assert tree == read_tree(FIX / f"{side}.tree.json")


def test_toy_stats():
    tree = read_tree(FIX / "old.tree.json")
    assert tree_stats(tree) == {
        "chars": len(tree.text), "chuong": 2, "dieu": 6, "khoan": 3, "diem": 0,
        "nodes_with_refs": 1, "unresolved_refs": 0, "terms": 1,
    }


def test_term_usage(toy_trees):
    old, _ = toy_trees
    assert old.terms == {"tín chỉ": "toy@old/d2/k1"}
    assert term_usage(old.node("toy@old/d3/k1"), old) == ["tín chỉ"]
    assert term_usage(old.node("toy@old/d3"), old) == ["tín chỉ"]
    # the defining Khoản and its Điều do not "use" the term
    assert term_usage(old.node("toy@old/d2/k1"), old) == []
    assert term_usage(old.node("toy@old/d2"), old) == []
    assert term_usage(old.node("toy@old/d1"), old) == []


def test_term_usage_whole_words_in_order():
    tree = build_tree(
        "Điều 1. Giải thích từ ngữ\n1. Học phần là khối lượng kiến thức.\n2. Tín chỉ là đơn vị.\n"
        "Điều 2. Đăng ký\nTín chỉa không tính; mỗi học phần có ít nhất một Tín chỉ.",
        "t", "old", "",
    )
    tree.terms = {"tín chỉ": "t@old/d1/k2", "học phần": "t@old/d1/k1"}
    # "tín chỉa" is not the word "tín chỉ"; order follows the text, not tree.terms
    assert term_usage(tree.node("t@old/d2"), tree) == ["học phần", "tín chỉ"]


def test_unresolved_refs_counted_once_per_place():
    tree = build_tree(
        "Điều 1. A\n1. Theo khoản 9 Điều 2 và Điều 7.\n2. Theo khoản 1 Điều 2.\n"
        "Điều 2. B\n1. Nội dung.",
        "t", "old", "",
    )
    ids = {n.id for n in tree.nodes}
    assert [q for _, q in unresolved_refs(tree.node("t@old/d1/k1"), ids)] == [
        "khoản 9 Điều 2", "Điều 7",
    ]
    assert unresolved_refs(tree.node("t@old/d1/k2"), ids) == []
    # the same two references also sit in the text of Điều 1: still counted once
    assert tree_stats(tree)["unresolved_refs"] == 2


# --- extractors ----------------------------------------------------------------------------------


def test_docx_and_html_give_same_tree_as_text(tmp_path):
    import docx

    lines = SAMPLE.split("\n")
    document = docx.Document()
    for line in lines:
        document.add_paragraph(line)
    docx_path = tmp_path / "old.docx"
    document.save(str(docx_path))

    html_path = tmp_path / "old.html"
    body = "".join(f"<p>{line}</p>" for line in lines)
    html = f'<html><head><meta charset="utf-8"></head><body><div>{body}</div></body></html>'
    html_path.write_text(html, encoding="utf-8")

    expected = build(SAMPLE)
    for path in (docx_path, html_path):
        tree = build(extract_text(path))
        assert tree == expected, path.name


def test_html_inline_tags_and_br(tmp_path):
    path = tmp_path / "x.html"
    path.write_text(
        '<html><head><meta charset="utf-8"><style>p{color:red}</style></head><body>'
        "<p><b>Điều 1.</b> Phạm vi</p><p>Dòng một.<br/>Dòng hai.</p></body></html>",
        encoding="utf-8",
    )
    assert normalize_text(extract_text(path)) == "Điều 1. Phạm vi\nDòng một.\nDòng hai."


def test_unsupported_extension(tmp_path):
    path = tmp_path / "x.rtf"
    path.write_text("x")
    with pytest.raises(ValueError, match="unsupported"):
        extract_text(path)


def test_docx_table_rows_in_body_order(tmp_path):
    import docx

    document = docx.Document()
    document.add_paragraph("Điều 22. Cách tính điểm")
    document.add_paragraph("1. Điểm học phần được chuyển thành điểm chữ:")
    document.add_paragraph("a) Loại đạt:")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "A"
    table.cell(0, 1).text = "(8,5 - 10) Giỏi"
    table.cell(1, 0).text = "B"
    table.cell(1, 1).text = "(7,0 - 8,4) Khá"
    document.add_paragraph("b) Loại không đạt:")
    path = tmp_path / "old.docx"
    document.save(str(path))
    assert normalize_text(extract_text(path)) == (
        "Điều 22. Cách tính điểm\n1. Điểm học phần được chuyển thành điểm chữ:\na) Loại đạt:\n"
        "A (8,5 - 10) Giỏi\nB (7,0 - 8,4) Khá\nb) Loại không đạt:"
    )
    tree = build(extract_text(path))
    assert tree.node(P + "d22/k1/pa").text == "Loại đạt:\nA (8,5 - 10) Giỏi\nB (7,0 - 8,4) Khá"


def _pdf_page(rows, width=595.0):
    """rows: (x0, x1, text) per visual line, top to bottom."""
    from vireg.parsing.extract import PdfLine

    return [PdfLine(text, x0, 50.0 + 24 * i, x1, 64.0 + 24 * i)
            for i, (x0, x1, text) in enumerate(rows)]


def test_reflow_first_line_indent_matches_docx():
    from vireg.parsing.extract import reflow_pdf_lines

    page = _pdf_page([
        (300, 310, "2"),  # page number
        (85, 300, "Điều 1. Phạm vi điều chỉnh"),
        (121, 542, "1. Quy định này quy định chung về tổ chức và quản lý đào tạo trình độ đại"),
        (85, 542, "học, bao gồm: Chương trình đào tạo và thời gian học tập; hình thức và phương"),
        (85, 300, "thức tổ chức đào tạo."),
        (121, 542, "2. Quy định này áp dụng đối với sinh viên đại học theo quy định tại"),
        (85, 400, "Điều 2 của Quy chế này;"),  # wrapped line, not a heading
        (85, 300, "Điều 2. Chương trình đào tạo"),
    ])
    assert reflow_pdf_lines([page], [595.0]) == [
        "Điều 1. Phạm vi điều chỉnh",
        ("1. Quy định này quy định chung về tổ chức và quản lý đào tạo trình độ đại học, bao gồm: "
        "Chương trình đào tạo và thời gian học tập; hình thức và phương thức tổ chức đào tạo."),
        ("2. Quy định này áp dụng đối với sinh viên đại học theo quy định tại Điều 2 của Quy chế "
        "này;"),
        "Điều 2. Chương trình đào tạo",
    ]


def test_reflow_hanging_indent_bullets_and_page_break():
    from vireg.parsing.extract import PdfLine, reflow_pdf_lines

    page1 = _pdf_page([
        (57, 394, "2. Sinh viên được quyền tạm dừng từ 01 đến tối đa 02 học kỳ chính liên tiếp"),
        (28, 208, "trong các trường hợp sau:"),
        (69, 394, "a) Bị đau ốm hoặc tai nạn phải điều trị thời gian dài, có giấy xác nhận của"),
        (87, 168, "cơ quan y tế;"),
        (69, 394, "b) Đối với trường hợp có xác nhận cụ thể hoàn cảnh khó khăn đột xuất của"),
    ], width=420)
    page1.append(PdfLine("- ", 74, 170, 83, 184))  # bullet and its text on the same row
    page1.append(PdfLine("Sinh viên năm cuối.", 92, 170, 250, 184))
    page2 = _pdf_page([
        (87, 394, "địa phương, sinh viên phải học ít nhất một học kỳ ở trường và không rơi vào"),
        (87, 200, "trường hợp bị buộc thôi học;"),
    ], width=420)
    # without the bullet, the "b)" point continues across the page break
    assert reflow_pdf_lines([page1[:5], page2], [420.0, 420.0]) == [
        ("2. Sinh viên được quyền tạm dừng từ 01 đến tối đa 02 học kỳ chính liên tiếp trong các "
        "trường hợp sau:"),
        "a) Bị đau ốm hoặc tai nạn phải điều trị thời gian dài, có giấy xác nhận của cơ quan y tế;",
        ("b) Đối với trường hợp có xác nhận cụ thể hoàn cảnh khó khăn đột xuất của địa phương, "
        "sinh viên phải học ít nhất một học kỳ ở trường và không rơi vào trường hợp bị buộc thôi "
        "học;"),
    ]
    assert reflow_pdf_lines([page1], [420.0])[-1] == "- Sinh viên năm cuối."


def test_real_pdf_is_reflowed(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    path = tmp_path / "old.pdf"
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), "Dieu 1. Pham vi")
        page.insert_text((100, 96), "1. Quy dinh nay ap dung cho sinh vien dai hoc chinh quy tai")
        page.insert_text((72, 120), "Truong.")
        page.insert_text((100, 144), "2. Hieu luc.")
        document.save(str(path))
    assert extract_text(path) == (
        "Dieu 1. Pham vi\n1. Quy dinh nay ap dung cho sinh vien dai hoc chinh quy tai Truong.\n"
        "2. Hieu luc."
    )


def test_preamble_signature_and_chuong_colon():
    text = (
        "BỘ TRƯỞNG BỘ GIÁO DỤC VÀ ĐÀO TẠO\nQUYẾT ĐỊNH:\n"
        "Điều 1. Ban hành kèm theo Quyết định này Quy chế.\nĐiều 2. Có hiệu lực.\n"
        "Điều 3. Thi hành./.\nNơi nhận:\nKT. BỘ TRƯỞNG\nQUY CHẾ\n"
        "Chương 1:\nNHỮNG QUY ĐỊNH CHUNG\nĐiều 1. Phạm vi\nQuy chế áp dụng cho sinh viên.\n"
        "Điều 2. Hiệu lực\n1. Có hiệu lực từ ngày ký./.\n"
        "KT. HIỆU TRƯỞNG PHÓ HIỆU TRƯỞNG TS. Nguyễn Văn A\n(Đã ký)"
    )
    tree = build(text)
    assert [n.id.removeprefix(P) for n in tree.nodes] == ["c1", "d1", "d2", "d2/k1"]
    assert tree.node(P + "c1").title == "NHỮNG QUY ĐỊNH CHUNG"
    assert tree.node(P + "d1").text == "Quy chế áp dụng cho sinh viên."
    assert tree.node(P + "d2/k1").text == "Có hiệu lực từ ngày ký./."  # signature cut off
    assert "Đã ký" not in tree.node(P + "c1").text
    end = build("Chương I\nĐiều 1. A\nNội dung.\nHIỆU TRƯỞNG\n(Đã ký)")
    assert end.node(P + "d1").text == "Nội dung."
    # "Hiệu trưởng" in normal case is body text, not a signature
    body = build("Chương I\nĐiều 1. A\nHiệu trưởng ra quyết định.")
    assert body.node(P + "d1").text == "Hiệu trưởng ra quyết định."


def test_pdf_text_layer(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    path = tmp_path / "old.pdf"
    with pymupdf.open() as document:
        document.new_page().insert_text((72, 72), "Dieu 1. Pham vi")
        document.save(str(path))
    assert "Dieu 1. Pham vi" in extract_text(path)


# --- stage -----------------------------------------------------------------------------------


def _cfg() -> RunConfig:
    return RunConfig.model_validate(
        {"name": "x", "doc_pairs": ["toy"], "match": {}, "classify": {}, "verify": {}}
    )


def _put_raw(root, doc_pair="toy"):
    raw = Paths(root).raw_dir(doc_pair)
    raw.mkdir(parents=True)
    for side in ("old", "new"):
        shutil.copy(FIX / f"{side}.txt", raw / f"{side}.txt")


def test_stage_writes_trees_and_stats(tmp_path):
    _put_raw(tmp_path)
    paths = Paths(tmp_path)
    run(_cfg(), paths, StageOpts(doc_pairs=["toy"]))
    for side in ("old", "new"):
        tree = read_tree(paths.tree("toy", side))
        assert tree.source == f"data/raw/toy/{side}.txt"
        expected = read_tree(FIX / f"{side}.tree.json").model_copy(update={"source": tree.source})
        assert tree == expected
    stats = json.loads(paths.stats("toy").read_text(encoding="utf-8"))
    assert stats["doc_pair"] == "toy"
    assert stats["old"]["dieu"] == 6 and stats["new"]["nodes_with_refs"] == 1


def test_cli_parse_stage(tmp_path):
    _put_raw(tmp_path)
    rc = main(["run", "--config", str(ROOT / "configs/example.yaml"), "--stage", "parse",
               "--root", str(tmp_path)])
    assert rc == 0
    assert Paths(tmp_path).tree("toy", "new").exists()


def test_stage_reports_numbering_warnings(tmp_path, capsys):
    _put_raw(tmp_path)
    raw = Paths(tmp_path).raw_dir("toy")
    (raw / "old.txt").write_text("Điều 1. A\n1. Một\n3. Ba", encoding="utf-8")
    run(_cfg(), Paths(tmp_path), StageOpts(doc_pairs=["toy"]))
    stats = json.loads(Paths(tmp_path).stats("toy").read_text(encoding="utf-8"))
    assert stats["warnings"] == {"old": ["d1/k3: jumps from 1 to 3"], "new": []}
    assert "warning toy/old: d1/k3: jumps from 1 to 3" in capsys.readouterr().out


def test_stage_errors_are_clear(tmp_path):
    with pytest.raises(FileNotFoundError, match="missing raw directory"):
        run(_cfg(), Paths(tmp_path), StageOpts(doc_pairs=["toy"]))
    raw = Paths(tmp_path).raw_dir("toy")
    raw.mkdir(parents=True)
    (raw / "old.txt").write_text("Không có điều khoản nào", encoding="utf-8")
    (raw / "new.txt").write_text("Điều 1. A\nx", encoding="utf-8")
    with pytest.raises(ParseError, match="no 'Điều N.'"):
        run(_cfg(), Paths(tmp_path), StageOpts(doc_pairs=["toy"]))
    (raw / "old.43_2007_QD-BGDDT.docx").write_bytes(b"")
    with pytest.raises(ValueError, match="more than one"):
        find_raw_file(raw, "old")
    with pytest.raises(FileNotFoundError, match="no raw file"):
        find_raw_file(raw, "other")


def test_find_raw_file_with_descriptive_name(tmp_path):
    (tmp_path / "old.Văn-bản-hợp-nhất-17-VBHN-BGDĐT.docx").write_bytes(b"")
    (tmp_path / "new.quy dinh dao tạo.pdf").write_bytes(b"")
    (tmp_path / "older.txt").write_bytes(b"")  # "older" is not side "old"
    (tmp_path / "README.md").write_bytes(b"")
    assert find_raw_file(tmp_path, "old").name == "old.Văn-bản-hợp-nhất-17-VBHN-BGDĐT.docx"
    assert find_raw_file(tmp_path, "new").name == "new.quy dinh dao tạo.pdf"
