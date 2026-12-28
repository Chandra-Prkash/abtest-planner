from abtest_planner.cli import main


def test_size_command(capsys):
    assert main(["size", "--baseline", "0.10", "--lift", "0.02"]) == 0
    out = capsys.readouterr().out
    assert "visitors per group" in out


def test_assess_command(capsys):
    code = main([
        "assess", "--control-conv", "1000", "--control-n", "10000",
        "--treat-conv", "1250", "--treat-n", "10000", "--lift", "0.025",
    ])
    assert code == 0
    assert "Verdict" in capsys.readouterr().out


def test_invalid_input_returns_error_code(capsys):
    assert main(["size", "--baseline", "1.5", "--lift", "0.01"]) == 2
    assert "error" in capsys.readouterr().err


def test_assess_rejects_more_conversions_than_visitors(capsys):
    code = main([
        "assess", "--control-conv", "100", "--control-n", "1000",
        "--treat-conv", "1200", "--treat-n", "1000", "--lift", "0.02",
    ])
    assert code == 2
    assert "treatment conversions" in capsys.readouterr().err


def test_assess_labels_interval_with_chosen_confidence(capsys):
    code = main([
        "assess", "--control-conv", "20", "--control-n", "200",
        "--treat-conv", "35", "--treat-n", "200", "--lift", "0.01", "--alpha", "0.1",
    ])
    assert code == 0
    assert "90% CI for lift:" in capsys.readouterr().out
