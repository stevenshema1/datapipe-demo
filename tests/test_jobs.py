import json
import time
import threading

from pipeline.jobs import JobQueue, JobStatus, PipelineJobQueue
from pipeline.core.datatable import DataTable


def test_job_queue_basic():
    results = []
    q = JobQueue(max_workers=1)
    q.register("test", lambda j: results.append(42) or "done")
    job = q.enqueue("test")
    time.sleep(0.3)
    loaded = q.get_job(job.id)
    assert loaded is not None
    assert loaded.status == JobStatus.COMPLETED
    assert results == [42]
    q.shutdown()


def test_job_queue_list():
    q = JobQueue(max_workers=1)
    q.register("a", lambda j: 1)
    q.register("b", lambda j: 2)
    job1 = q.enqueue("a")
    job2 = q.enqueue("b")
    time.sleep(0.3)
    jobs = q.list_jobs()
    assert len(jobs) >= 2
    q.shutdown()


def test_job_queue_fail():
    q = JobQueue(max_workers=1)
    q.register("fail", lambda j: (_ for _ in ()).throw(ValueError("bad")))
    job = q.enqueue("fail")
    time.sleep(0.3)
    loaded = q.get_job(job.id)
    assert loaded is not None
    assert loaded.status == JobStatus.FAILED
    assert "bad" in (loaded.error or "")
    q.shutdown()


def test_job_queue_cancel():
    q = JobQueue(max_workers=1)
    q.register("slow", lambda j: time.sleep(10))
    job = q.enqueue("slow")
    result = q.cancel(job.id)
    assert result
    q.shutdown()


def test_job_queue_no_handler():
    q = JobQueue(max_workers=1)
    job = q.enqueue("nonexistent")
    time.sleep(0.3)
    loaded = q.get_job(job.id)
    assert loaded is not None
    assert loaded.status == JobStatus.FAILED
    q.shutdown()


def test_pipeline_job_queue():
    q = PipelineJobQueue(max_workers=1)
    job = q.enqueue("run_pipeline", config={"input": "", "output": ""})
    time.sleep(0.3)
    loaded = q.get_job(job.id)
    assert loaded is not None
    q.shutdown()


def test_pipeline_job_profile():
    q = PipelineJobQueue(max_workers=1)
    job = q.enqueue("profile_dataset", data={"x": [1, 2, 3]})
    time.sleep(0.3)
    loaded = q.get_job(job.id)
    assert loaded is not None
    q.shutdown()
