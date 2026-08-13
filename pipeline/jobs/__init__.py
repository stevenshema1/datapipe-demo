"""Asynchronous job queue system for pipeline tasks.

Provides Job, JobQueue, and PipelineJobQueue for managing background
execution of pipeline operations via a thread-based worker pool.
"""

from __future__ import annotations

import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class JobStatus(Enum):
    """Enumeration of possible job states."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Job:
    """Represents a single unit of work in the job queue.

    Attributes:
        id: Unique identifier (12 hex characters).
        name: Human-readable job name.
        status: Current JobStatus.
        created_at: Unix timestamp of creation.
        started_at: Unix timestamp when execution began.
        completed_at: Unix timestamp when execution finished.
        result: Output produced by the job function.
        error: Error message if the job failed.
        progress: Float between 0.0 and 1.0.
        message: Status message for the job.
        metadata: Arbitrary key-value data associated with the job.
    """

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    name: str = ""
    status: JobStatus = JobStatus.PENDING
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    completed_at: float | None = None
    result: Any = None
    error: str | None = None
    progress: float = 0.0
    message: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


JobFunc = Callable[[Job], Any]


class JobQueue:
    """A thread-based job queue with worker pool and job tracking.

    Dispatches jobs to registered handlers running in daemon threads.
    Supports cancellation and status querying.
    """

    def __init__(self, max_workers: int = 2):
        """Initialize the job queue and start worker threads.

        Args:
            max_workers: Number of concurrent worker threads.
        """
        self._queue: queue.Queue[Job] = queue.Queue()
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._workers: list[threading.Thread] = []
        self._running = True
        for _ in range(max_workers):
            t = threading.Thread(target=self._worker_loop, daemon=True)
            t.start()
            self._workers.append(t)
        self._handlers: dict[str, JobFunc] = {}

    def register(self, name: str, func: JobFunc) -> None:
        """Register a handler function for a named job type.

        Args:
            name: Job type name.
            func: Callable that takes a Job and returns a result.
        """
        self._handlers[name] = func

    def enqueue(self, name: str, **metadata: Any) -> Job:
        """Add a new job to the queue for asynchronous execution.

        Args:
            name: Job type name (must have a registered handler).
            **metadata: Arbitrary metadata attached to the job.

        Returns:
            The newly created Job instance.
        """
        job = Job(name=name, metadata=metadata)
        with self._lock:
            self._jobs[job.id] = job
        self._queue.put(job)
        return job

    def get_job(self, job_id: str) -> Job | None:
        """Retrieve a job by its ID.

        Args:
            job_id: The job's unique identifier.

        Returns:
            The Job if found, otherwise None.
        """
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self, status: JobStatus | None = None) -> list[Job]:
        """List jobs, optionally filtered by status.

        Args:
            status: If provided, only return jobs with this status.

        Returns:
            Jobs sorted by creation time (most recent first).
        """
        with self._lock:
            jobs = list(self._jobs.values())
        if status:
            jobs = [j for j in jobs if j.status == status]
        return sorted(jobs, key=lambda j: j.created_at, reverse=True)

    def cancel(self, job_id: str) -> bool:
        """Cancel a pending or running job.

        Args:
            job_id: The job's unique identifier.

        Returns:
            True if the job was cancelled, False otherwise.
        """
        with self._lock:
            job = self._jobs.get(job_id)
            if job and job.status in (JobStatus.PENDING, JobStatus.RUNNING):
                job.status = JobStatus.CANCELLED
                return True
            return False

    def _worker_loop(self) -> None:
        while self._running:
            try:
                job = self._queue.get(timeout=1)
            except queue.Empty:
                continue
            if job.status == JobStatus.CANCELLED:
                continue
            handler = self._handlers.get(job.name)
            if not handler:
                with self._lock:
                    job.status = JobStatus.FAILED
                    job.error = f"No handler registered for '{job.name}'"
                continue
            with self._lock:
                job.status = JobStatus.RUNNING
                job.started_at = time.time()
            try:
                result = handler(job)
                with self._lock:
                    job.status = JobStatus.COMPLETED
                    job.completed_at = time.time()
                    job.result = result
                    job.progress = 1.0
            except Exception as e:
                with self._lock:
                    job.status = JobStatus.FAILED
                    job.completed_at = time.time()
                    job.error = str(e)
            finally:
                self._queue.task_done()

    def shutdown(self) -> None:
        """Signal workers to stop and wait for them to finish."""
        self._running = False
        for t in self._workers:
            t.join(timeout=2)


class PipelineJobQueue(JobQueue):
    """A specialized JobQueue with pre-registered pipeline handlers.

    Registers handlers for: run_pipeline, profile_dataset, export_data.
    """

    def __init__(self, max_workers: int = 2):
        """Initialize the pipeline job queue and register default handlers.

        Args:
            max_workers: Number of concurrent worker threads.
        """
        super().__init__(max_workers)
        self._setup_default_handlers()

    def _setup_default_handlers(self) -> None:
        self.register("run_pipeline", self._run_pipeline_handler)
        self.register("profile_dataset", self._profile_handler)
        self.register("export_data", self._export_handler)

    def _run_pipeline_handler(self, job: Job) -> Any:
        from pipeline.config.pipeline_config import PipelineConfig, run_pipeline_from_config
        config_dict = job.metadata.get("config", {})
        if isinstance(config_dict, dict):
            cfg = PipelineConfig(**{k: v for k, v in config_dict.items() if k in PipelineConfig.__dataclass_fields__})
        else:
            cfg = config_dict
        job.message = "Starting pipeline..."
        job.progress = 0.1
        result = run_pipeline_from_config(cfg)
        job.message = f"Pipeline completed: {result.nrows} rows"
        job.progress = 1.0
        return {"nrows": result.nrows, "columns": result.columns}

    def _profile_handler(self, job: Job) -> Any:
        from pipeline.profiling.stats import profile_dataset
        from pipeline.core.datatable import DataTable
        data = job.metadata.get("data", {})
        table = DataTable.from_columns(data) if data else DataTable()
        job.message = "Profiling dataset..."
        job.progress = 0.5
        profile = profile_dataset(table)
        rows = list(profile.iter_rows())
        job.message = "Profiling complete"
        job.progress = 1.0
        return {"profile": rows}

    def _export_handler(self, job: Job) -> Any:
        from pipeline.report.csv_writer import write_csv
        import tempfile, os
        data = job.metadata.get("data", {})
        fmt = job.metadata.get("format", "csv")
        if fmt == "csv":
            from pipeline.core.datatable import DataTable
            table = DataTable.from_columns(data) if data else DataTable()
            path = os.path.join(tempfile.gettempdir(), f"export_{job.id}.csv")
            write_csv(table, path)
            job.message = f"Exported to {path}"
            job.progress = 1.0
            return {"path": path, "format": "csv"}
        return {"error": f"Unsupported format: {fmt}"}
