from pathlib import Path

from moorganiza.models import JobOptions, JobResult, Operation
from moorganiza.services.queue import BatchJob, BatchWorker


def test_worker_continues_after_one_file_fails(tmp_path: Path):
    bad_file = tmp_path / "broken.jpg"
    good_file = tmp_path / "good.jpg"
    options = JobOptions(Operation.COMPRESS_IMAGE)
    received: list[list[JobResult]] = []

    def processor(source: Path, output_dir: Path, options: JobOptions) -> JobResult:
        if source == bad_file:
            raise OSError("cannot read file")
        return JobResult.success_for(source, output_dir / "good.jpg", 10, 5)

    worker = BatchWorker(BatchJob(options, [bad_file, good_file], tmp_path), processor)
    worker.batch_finished.connect(received.append)

    worker.start()

    assert [result.success for result in received[0]] == [False, True]
    assert received[0][0].source_path == bad_file
    assert "cannot read file" in received[0][0].error
