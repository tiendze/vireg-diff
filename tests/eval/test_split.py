import hashlib
from collections import Counter

import pytest

from tests.helpers import FIX
from vireg.eval.gold import load_gold
from vireg.eval.split import assign_split, main
from vireg.io import read_jsonl, write_jsonl
from vireg.paths import Paths
from vireg.schemas import GoldPair, Label, make_pair_id


def row(dp, n, difficulty, split=None, old=None, new=None):
    old = [f"{dp}@old/d{n}"] if old is None else old
    new = [f"{dp}@new/d{n}"] if new is None else new
    return GoldPair(
        pair_id=make_pair_id(old, new),
        doc_pair=dp,
        old_ids=old,
        new_ids=new,
        labels=[Label.UNCHANGED],
        difficulty=difficulty,
        has_crossref=False,
        annotator="a",
        split=split,
    )


def make_rows(sizes, start=0):
    """sizes: {(doc_pair, difficulty): count}"""
    rows, n = [], start
    for (dp, difficulty), count in sizes.items():
        for _ in range(count):
            rows.append(row(dp, n, difficulty))
            n += 1
    return rows


def counts(rows):
    return Counter((r.doc_pair, r.difficulty, r.split) for r in rows)


EVEN = {("p1", "easy"): 25, ("p1", "hard"): 25, ("p2", "easy"): 25, ("p2", "hard"): 25}


def test_even_strata_get_exact_quota():
    out = assign_split(make_rows(EVEN), dev_size=50)
    c = counts(out)
    assert sum(v for (_, _, s), v in c.items() if s == "dev") == 50
    for stratum in EVEN:
        assert c[(*stratum, "dev")] >= 1
        assert c[(*stratum, "dev")] + c[(*stratum, "test")] == 25
    assert all(r.split in ("dev", "test") for r in out)


def test_uneven_strata_use_largest_remainder():
    # quota 10 over sizes 7/5/3/1/1 (total 17): shares 4.12, 2.94, 1.76, 0.59, 0.59
    # floors 4,2,1,0,0 = 7; the 3 leftovers go to the largest remainders
    # (0.94, 0.76, then a 0.59 tie broken by sorted key)
    sizes = {("p1", "easy"): 7, ("p1", "hard"): 5, ("p2", "easy"): 3, ("p2", "hard"): 1}
    sizes[("p3", "easy")] = 1
    out = assign_split(make_rows(sizes), dev_size=10)
    c = counts(out)
    dev = {k: c[(*k, "dev")] for k in sizes}
    assert dev == {
        ("p1", "easy"): 4,
        ("p1", "hard"): 3,
        ("p2", "easy"): 2,
        ("p2", "hard"): 1,
        ("p3", "easy"): 0,
    }


def test_same_seed_same_result():
    rows = make_rows(EVEN)
    assert assign_split(rows, 20, seed=7) == assign_split(rows, 20, seed=7)


def test_different_seed_changes_sample():
    rows = make_rows(EVEN)
    a = {r.pair_id for r in assign_split(rows, 20, seed=1) if r.split == "dev"}
    b = {r.pair_id for r in assign_split(rows, 20, seed=2) if r.split == "dev"}
    assert a != b


def test_returns_input_order_and_does_not_mutate_input():
    rows = make_rows(EVEN)
    out = assign_split(rows, 50)
    assert [r.pair_id for r in out] == [r.pair_id for r in rows]
    assert all(r.split is None for r in rows)


def test_existing_split_is_never_reshuffled():
    first = assign_split(make_rows(EVEN), dev_size=50)
    rows = first + make_rows({("p1", "easy"): 5, ("p2", "hard"): 5}, start=1000)
    again = assign_split(rows, dev_size=55, seed=999)
    assert again[:100] == first
    assert Counter(r.split for r in again[100:]) == {"dev": 5, "test": 5}
    # already at quota: new rows all go to test
    assert {r.split for r in assign_split(rows, dev_size=50)[100:]} == {"test"}


def test_forced_node_is_dev_even_when_pair_id_changed():
    rows = make_rows(EVEN)
    # adjudication merged old d3 + d900 into one pair, so pair_id no longer matches any node id
    rows[3] = row("p1", 3, "easy", old=["p1@old/d3", "p1@old/d900"], new=["p1@new/d3"])
    out = assign_split(rows, dev_size=1, force_dev_nodes={"p1@old/d900"})
    assert out[3].split == "dev"
    # forced row counts toward the quota, so nothing else is dev
    assert sum(r.split == "dev" for r in out) == 1


def test_forced_node_can_exceed_dev_size():
    rows = make_rows(EVEN)
    forced = {rows[i].old_ids[0] for i in range(4)}
    out = assign_split(rows, dev_size=2, force_dev_nodes=forced)
    assert sum(r.split == "dev" for r in out) == 4


def test_forcing_never_touches_rows_that_already_have_a_split():
    rows = make_rows(EVEN)
    rows[0] = rows[0].model_copy(update={"split": "test"})
    out = assign_split(rows, dev_size=10, force_dev_nodes={rows[0].old_ids[0]})
    assert out[0].split == "test"


def test_previously_dev_rows_count_toward_quota():
    rows = make_rows(EVEN)
    for i in range(10):
        rows[i] = rows[i].model_copy(update={"split": "dev"})
    out = assign_split(rows, dev_size=50)
    assert sum(r.split == "dev" for r in out) == 50


def test_dev_size_larger_than_rows_makes_all_dev():
    out = assign_split(make_rows({("p1", "easy"): 3}), dev_size=50)
    assert [r.split for r in out] == ["dev"] * 3


def test_load_gold_filters_by_split_and_keeps_order(tmp_path):
    paths = Paths(tmp_path)
    p1 = [row("p1", 1, "easy", "dev"), row("p1", 2, "hard", "test"), row("p1", 3, "easy")]
    p2 = [row("p2", 1, "easy", "dev")]
    write_jsonl(paths.gold_pairs("p1"), p1)
    write_jsonl(paths.gold_pairs("p2"), p2)
    assert load_gold(paths, ["p2", "p1"], None) == p2 + p1
    assert load_gold(paths, ["p2", "p1"], "dev") == [p2[0], p1[0]]
    assert load_gold(paths, ["p1"], "test") == [p1[1]]


def test_load_gold_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_gold(Paths(tmp_path), ["nope"], None)


def test_load_gold_reads_toy_fixture(toy_paths):
    rows = load_gold(toy_paths, ["toy"], None)
    assert rows
    assert rows == read_jsonl(FIX / "gold_pairs.jsonl", GoldPair)


def digest(paths, dps):
    return {dp: hashlib.sha256(paths.gold_pairs(dp).read_bytes()).hexdigest() for dp in dps}


def test_cli_round_trip_is_idempotent(tmp_path, capsys):
    paths = Paths(tmp_path)
    write_jsonl(paths.gold_pairs("p1"), make_rows({("p1", "easy"): 10, ("p1", "hard"): 10}))
    write_jsonl(paths.gold_pairs("p2"), make_rows({("p2", "easy"): 10, ("p2", "hard"): 10}))
    forced = tmp_path / "forced.txt"
    forced.write_bytes(b"\xef\xbb\xbfp1@old/d0\n\n  p1@old/d1  \nghost@old/d9\n")
    argv = [
        "--root", str(tmp_path), "--doc-pairs", "p1", "p2",
        "--dev-size", "10", "--seed", "5", "--force-dev-nodes", str(forced),
    ]  # fmt: skip
    assert main(argv) == 0
    out = capsys.readouterr().out
    out.encode("ascii")
    assert "p1" in out and "easy" in out and "ghost@old/d9" in out
    first = digest(paths, ["p1", "p2"])
    rows = load_gold(paths, ["p1", "p2"], None)
    assert sum(r.split == "dev" for r in rows) == 10
    assert all(r.split is not None for r in rows)
    assert {r.old_ids[0] for r in rows if r.split == "dev"} >= {"p1@old/d0", "p1@old/d1"}
    assert main(argv) == 0
    assert digest(paths, ["p1", "p2"]) == first


def test_equal_size_strata_do_not_pick_the_same_positions():
    rows = make_rows(EVEN)
    out = assign_split(rows, dev_size=20, seed=3)
    picks = []
    for stratum in EVEN:
        ids = sorted(r.pair_id for r in out if (r.doc_pair, r.difficulty) == stratum)
        dev = {r.pair_id for r in out if (r.doc_pair, r.difficulty) == stratum and r.split == "dev"}
        picks.append(tuple(i for i, pid in enumerate(ids) if pid in dev))
    assert len(picks[0]) == 5
    assert len(set(picks)) > 1


def run_refused(tmp_path, files, doc_pairs):
    paths = Paths(tmp_path)
    for dp, rows in files.items():
        write_jsonl(paths.gold_pairs(dp), rows)
    before = digest(paths, files)
    argv = ["--root", str(tmp_path), "--doc-pairs", *doc_pairs, "--dev-size", "5"]
    with pytest.raises(SystemExit):
        main(argv)
    assert digest(paths, files) == before


def test_cli_refuses_row_whose_doc_pair_is_not_its_directory(tmp_path):
    p1 = make_rows({("p1", "easy"): 5}) + make_rows({("p2", "easy"): 1}, start=100)
    p2 = make_rows({("p2", "easy"): 5}, start=200)
    run_refused(tmp_path, {"p1": p1, "p2": p2}, ["p1", "p2"])


def test_cli_refuses_repeated_doc_pair(tmp_path):
    run_refused(tmp_path, {"p1": make_rows({("p1", "easy"): 5})}, ["p1", "p1"])


def test_cli_refuses_duplicate_pair_id_and_lists_it(tmp_path, capsys):
    rows = make_rows({("p1", "easy"): 5})
    run_refused(tmp_path, {"p1": [*rows, rows[2]]}, ["p1"])
    assert rows[2].pair_id in capsys.readouterr().err


def test_cli_refuses_node_in_two_rows_and_lists_it(tmp_path, capsys):
    rows = make_rows({("p1", "easy"): 5})
    again = row("p1", 1, "easy", new=["p1@new/d900"])  # old d1 is already in rows[1]
    run_refused(tmp_path, {"p1": [*rows, again]}, ["p1"])
    assert "p1@old/d1" in capsys.readouterr().err
