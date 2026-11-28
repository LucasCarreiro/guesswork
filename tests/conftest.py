import pytest
from typer.testing import CliRunner


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def home(tmp_path, monkeypatch):
    folder = tmp_path / "home"
    monkeypatch.setenv("GUESSWORK_HOME", str(folder))
    monkeypatch.setenv("NO_COLOR", "1")
    return folder


@pytest.fixture
def word_file(tmp_path):
    def build(*words):
        path = tmp_path / "words.txt"
        path.write_text("\n".join(words) + "\n", encoding="utf-8")
        return path

    return build
