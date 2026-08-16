from pathlib import Path

from moorganiza.models import JobOptions, JobResult, Operation
from moorganiza.services.queue import BatchJob, BatchWorker


def test_worker_continues_after_one_file_fails(qtbot, tmp_path: Path):
    bad_file = tmp_path / "broken.jpg"
    good_file = tmp_path / "good.jpg"
    options = JobOptions(Operation.COMPRESS_IMAGE)
    def processor(source: Path, output_dir: Path, options: JobOptions) -> JobResult:
        if source == bad_file:
            raise OSError("cannot read file")
        return JobResult.success_for(source, output_dir / "good.jpg", 10, 5)

    worker = BatchWorker(BatchJob(options, [bad_file, good_file], tmp_path), processor)
    with qtbot.waitSignal(worker.batch_finished, timeout=2000) as completion:
        worker.start()

    results = completion.args[0]
    assert [result.success for result in results] == [False, True]
    assert results[0].source_path == bad_file
    assert "cannot read file" in results[0].error
