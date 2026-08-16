from pathlib import Path

from moorganiza.models import JobResult
from moorganiza.services.history import HistoryStore


def test_history_keeps_newest_entries_and_output_folder(tmp_path):
    store = HistoryStore(tmp_path / "settings.json")
    store.save_output_directory(tmp_path / "results")
    store.record(JobResult.success_for(Path("a.pdf"), Path("a_comprimido.pdf"), 100, 40))

    assert store.recent()[0].saved_bytes == 60
    assert store.output_directory() == tmp_path / "results"


def test_history_ignores_failures_and_persists_across_instances(tmp_path):
    settings = tmp_path / "settings.json"
    first = HistoryStore(settings)
    first.record(JobResult.failure_for(Path("bad.pdf"), "erro"))
    first.record(JobResult.success_for(Path("ok.pdf"), Path("ok-out.pdf"), 20, 12))

    second = HistoryStore(settings)
    entries = second.recent()
    assert len(entries) == 1
    assert entries[0].source_path == Path("ok.pdf")
    assert entries[0].output_path == Path("ok-out.pdf")
    assert entries[0].original_size == 20
    assert entries[0].output_size == 12
    assert entries[0].saved_bytes == 8
    assert entries[0].timestamp


def test_history_retains_only_fifty_newest_successes(tmp_path):
    store = HistoryStore(tmp_path / "settings.json")
    for index in range(55):
        store.record(JobResult.success_for(Path(f"{index}.pdf"), Path(f"{index}.out"), 10, index))

    entries = store.recent(100)
    assert len(entries) == 50
    assert entries[0].source_path == Path("54.pdf")
    assert entries[-1].source_path == Path("5.pdf")


def test_history_writes_using_sibling_temp_file(tmp_path, monkeypatch):
    settings = tmp_path / "settings.json"
    replacements = []
    original_replace = Path.replace

    def track_replace(self, target):
        replacements.append((self, target))
        return original_replace(self, target)

    monkeypatch.setattr(Path, "replace", track_replace)
    HistoryStore(settings).save_output_directory(tmp_path / "results")

    assert replacements
    temporary, target = replacements[-1]
    assert target == settings
    assert temporary.parent == settings.parent
    assert temporary.name == settings.name + ".tmp"
