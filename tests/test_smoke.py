import pytest


def test_import():
    import vireg

    assert vireg.__version__ == "0.1.0"


def test_cli_help(capsys):
    from vireg.cli import main

    with pytest.raises(SystemExit) as e:
        main(["--help"])
    assert e.value.code == 0
