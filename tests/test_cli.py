"""CLI mini-product (день 7): входы, форматы вывода, коды выхода. API подменён."""
import io
import json
from pathlib import Path

import pytest

from llm_pipeline import cli, client
from llm_pipeline.fakes import FakeAPI

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture(autouse=True)
def fake_api(monkeypatch):
    """Подменяет HTTP-запрос; monkeypatch вернёт оригинал и после --offline."""
    fake = FakeAPI()
    monkeypatch.setattr(client, "_call_api", fake)
    monkeypatch.setattr(client, "RETRY_BASE_DELAY", 0.0)
    return fake


def test_text_argument_prints_readable_report(capsys):
    assert cli.main(["Списали деньги дважды"]) == 0
    out = capsys.readouterr().out
    assert "[2 classify]  complaint" in out
    assert "СТАТУС: ok" in out


def test_json_output_is_valid_structured_result(capsys):
    assert cli.main(["--json", "Списали деньги дважды"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["source"] == "argument"
    assert data["status"] == "ok"
    assert data["classification"]["category"] == "complaint"
    assert {"summary", "sentiment", "key_points"} <= set(data["structured_fields"])
    assert data["final_answer"]


def test_folder_of_examples(capsys, fake_api):
    assert cli.main(["-f", str(EXAMPLES)]) == 0
    out = capsys.readouterr().out
    assert len(list(EXAMPLES.glob("*.txt"))) >= 5
    assert out.count("СТАТУС: ok") == len(list(EXAMPLES.glob("*.txt")))
    assert "Итого:" in out


def test_save_writes_all_results(tmp_path, capsys):
    target = tmp_path / "out" / "results.json"
    assert cli.main(["-f", str(EXAMPLES / "01_complaint_delivery.txt"), "Второе обращение", "--save", str(target)]) == 0
    records = json.loads(target.read_text(encoding="utf-8"))
    assert [r["source"].endswith(".txt") for r in records] == [False, True]


def test_stdin(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("Не приходят уведомления"))
    assert cli.main(["--json", "-"]) == 0
    assert json.loads(capsys.readouterr().out)["source"] == "stdin"


def test_failed_input_gives_exit_code_1(capsys):
    assert cli.main(["   "]) == 1
    assert "СТАТУС: failed" in capsys.readouterr().out


def test_offline_flag_prints_banner(capsys):
    assert cli.main(["--offline", "Списали деньги дважды"]) == 0
    assert "ОФЛАЙН-РЕЖИМ" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [[], ["-f", "нет_такого_файла.txt"]])
def test_bad_arguments_exit_with_2(argv):
    with pytest.raises(SystemExit) as exc_info:
        cli.main(argv)
    assert exc_info.value.code == 2
