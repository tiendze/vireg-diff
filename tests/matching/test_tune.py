import pytest

from vireg.config import RunConfig
from vireg.io import read_jsonl, write_json, write_jsonl
from vireg.matching.tune import main, tune_threshold
from vireg.schemas import GoldPair


@pytest.fixture
def tune_config(toy_paths):
    cfg = RunConfig.model_validate({
        "name": "a4",
        "doc_pairs": ["toy"],
        "match": {"method": "a4"},
        "classify": {},
        "verify": {},
    })
    scores = {
        f"toy@old/d{i}": [(f"toy@new/d{i}", score)]
        for i, score in enumerate([0.9, 0.9, 0.7, 0.9, 0.5, 0.9], start=1)
    }
    write_json(toy_paths.scores("a4", "toy"), scores)
    return cfg


def test_tune_selects_threshold_that_leaves_d5_unmatched(toy_paths, tune_config):
    best, rows = tune_threshold(toy_paths, tune_config, [0.4, 0.6, 0.8])

    assert best == 0.6
    assert [row["threshold"] for row in rows] == [0.4, 0.6, 0.8]
    assert [row["f1"] for row in rows] == pytest.approx([2 / 3, 1.0, 4 / 7])


def test_tune_ignores_changes_to_test_gold(toy_paths, tune_config):
    grid = [0.65, 0.6]
    original = tune_threshold(toy_paths, tune_config, grid)
    gold_path = toy_paths.gold_pairs("toy")
    gold = read_jsonl(gold_path, GoldPair)
    revised = [
        row.model_copy(update={"new_ids": [], "pair_id": "toy@old/d2|-"})
        if row.pair_id == "toy@old/d2|toy@new/d2" else row
        for row in gold
    ]
    write_jsonl(gold_path, revised)

    assert tune_threshold(toy_paths, tune_config, grid) == original
    assert original[0] == 0.6


def test_tune_requires_dev_gold(toy_paths, tune_config):
    path = toy_paths.gold_pairs("toy")
    write_jsonl(path, [row for row in read_jsonl(path, GoldPair) if row.split == "test"])

    with pytest.raises(ValueError, match="No dev gold"):
        tune_threshold(toy_paths, tune_config, [0.6])


def test_tune_cli_prints_grid_results(toy_paths, tmp_path, tune_config, capsys):
    config_file = tmp_path / "a4.yaml"
    config_file.write_text(tune_config.model_dump_json(), encoding="utf-8")

    assert main([
        "--config", str(config_file), "--grid", "0.4:0.8:0.2", "--root", str(toy_paths.root),
    ]) == 0
    output = capsys.readouterr().out
    assert "threshold" in output
    assert "Best threshold: 0.6" in output


def test_threshold_tuner_rejects_coverage_decision(toy_paths, tune_config):
    settings = tune_config.model_dump()
    settings["name"] = "a4_coverage"
    settings["match"].update({"decision": "coverage", "scores_from": "a4"})
    cfg = RunConfig.model_validate(settings)

    with pytest.raises(ValueError, match="ranked matching decision"):
        tune_threshold(toy_paths, cfg, [0.96])
