"""Pipeline orchestration: define, compose, and execute directed acyclic pipelines.

Provides PipelineStep, PipelineDAG, and conditional branching utilities
for building sequential data processing workflows.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Callable

from pipeline.core.datatable import DataTable


class PipelineStepType(Enum):
    """Enumeration of recognized step types in a pipeline."""
    INGEST = "ingest"
    CLEAN = "clean"
    TRANSFORM = "transform"
    ANALYZE = "analyze"
    FILTER = "filter"
    JOIN = "join"
    SQL = "sql"
    EXPORT = "export"
    CUSTOM = "custom"


class PipelineStep:
    """A single step within a pipeline DAG.

    Wraps a callable along with its execution parameters, dependencies,
    failure strategy, and optional conditional guard.
    """

    def __init__(
        self,
        name: str,
        step_type: PipelineStepType,
        func: Callable[..., DataTable],
        args: tuple[Any, ...] = (),
        kwargs: dict[str, Any] | None = None,
        depends_on: list[str] | None = None,
        condition: str | None = None,
        on_failure: str = "raise",
    ):
        self.name = name
        self.step_type = step_type
        self.func = func
        self.args = args
        self.kwargs = kwargs or {}
        self.depends_on = depends_on or []
        self.condition = condition
        self.on_failure = on_failure


class PipelineDAG:
    """A directed acyclic graph of PipelineStep objects.

    Executes steps in topological order, respecting dependencies, and
    supports conditional branching and failure strategies.
    """

    def __init__(self, name: str = ""):
        """Initialize a new pipeline DAG.

        Args:
            name: Optional name for the pipeline.
        """
        self.name = name
        self._steps: dict[str, PipelineStep] = {}
        self._results: dict[str, DataTable] = {}
        self._errors: dict[str, Exception] = {}

    def add_step(self, step: PipelineStep) -> PipelineDAG:
        """Register a step in the pipeline.

        Args:
            step: The PipelineStep to add.

        Returns:
            Self for method chaining.
        """
        self._steps[step.name] = step
        return self

    def add_steps(self, *steps: PipelineStep) -> PipelineDAG:
        """Register multiple steps at once.

        Args:
            *steps: One or more PipelineStep instances.

        Returns:
            Self for method chaining.
        """
        for step in steps:
            self.add_step(step)
        return self

    def get_step(self, name: str) -> PipelineStep:
        """Retrieve a step by name.

        Args:
            name: The step name.

        Returns:
            The corresponding PipelineStep.
        """
        return self._steps[name]

    def list_steps(self) -> list[str]:
        """Return the names of all registered steps.

        Returns:
            List of step names in insertion order.
        """
        return list(self._steps.keys())

    @property
    def steps(self) -> dict[str, PipelineStep]:
        """Return a copy of the internal steps dictionary."""
        return dict(self._steps)

    def _topological_order(self) -> list[str]:
        visited: set[str] = set()
        result: list[str] = []

        def visit(name: str) -> None:
            if name in visited:
                return
            visited.add(name)
            step = self._steps[name]
            for dep in step.depends_on:
                if dep in self._steps:
                    visit(dep)
            result.append(name)

        for name in self._steps:
            visit(name)
        return result

    def run(self, initial_table: DataTable | None = None) -> dict[str, DataTable]:
        """Execute the pipeline in topological order.

        Args:
            initial_table: Optional DataTable to inject as "__input__".

        Returns:
            Dictionary mapping step names to their resulting DataTable.

        Raises:
            Exception: Propagated from any step whose on_failure is "raise".
        """
        self._results.clear()
        self._errors.clear()
        if initial_table is not None:
            self._results["__input__"] = initial_table
        order = self._topological_order()
        for name in order:
            step = self._steps[name]
            try:
                self._results[name] = self._execute_step(step)
            except Exception as e:
                self._errors[name] = e
                if step.on_failure == "raise":
                    raise
        return dict(self._results)

    def _execute_step(self, step: PipelineStep) -> DataTable:
        kwargs = dict(step.kwargs)
        if step.depends_on:
            for dep in step.depends_on:
                if dep in self._results:
                    pass
        input_table = None
        if not step.args:
            for dep_name in step.depends_on:
                tbl = self._results.get(dep_name)
                if tbl is not None:
                    input_table = tbl
                    break
            if input_table is None and "__input__" in self._results:
                input_table = self._results["__input__"]
            if input_table is not None:
                return step.func(input_table, **kwargs)
        return step.func(*step.args, **kwargs)

    def describe(self) -> str:
        """Return a human-readable summary of the pipeline structure.

        Returns:
            A formatted string listing steps and their dependencies.
        """
        lines = [f"Pipeline: {self.name or 'unnamed'}", "Steps:"]
        for name, step in self._steps.items():
            deps = f" (after: {', '.join(step.depends_on)})" if step.depends_on else ""
            lines.append(f"  - {name}: {step.step_type.value}{deps}")
        return "\n".join(lines)


def conditional_branch(
    table: DataTable,
    condition_func: Callable[[DataTable], bool],
    if_true: Callable[[DataTable], DataTable],
    if_false: Callable[[DataTable], DataTable],
) -> DataTable:
    """Route execution to one of two branches based on a condition.

    Args:
        table: The input DataTable.
        condition_func: A predicate that receives the table and returns bool.
        if_true: Branch called when condition is True.
        if_false: Branch called when condition is False.

    Returns:
        The output of whichever branch was executed.
    """
    if condition_func(table):
        return if_true(table)
    return if_false(table)
