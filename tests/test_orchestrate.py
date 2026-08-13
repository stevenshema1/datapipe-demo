from pipeline.clean.cleaners import drop_nulls, fill_nulls
from pipeline.core.datatable import DataTable
from pipeline.orchestrate import (
    PipelineDAG,
    PipelineStep,
    PipelineStepType,
    conditional_branch,
)


def double_x(table: DataTable) -> DataTable:
    col = table.get_column("x")
    table.set_column("x", [v * 2 if v is not None else None for v in col])
    return table


def add_y(table: DataTable) -> DataTable:
    table.add_column("y", [10] * table.nrows)
    return table


def test_pipeline_dag_single():
    dag = PipelineDAG("test")
    dag.add_step(PipelineStep("step1", PipelineStepType.CUSTOM, double_x))
    result = dag.run(DataTable.from_columns({"x": [1, 2, 3]}))
    assert "step1" in result
    assert result["step1"].get_column("x") == [2, 4, 6]


def test_pipeline_dag_chain():
    dag = PipelineDAG("chain")
    dag.add_step(PipelineStep("step1", PipelineStepType.CUSTOM, double_x))
    dag.add_step(PipelineStep("step2", PipelineStepType.CUSTOM, add_y, depends_on=["step1"]))
    result = dag.run(DataTable.from_columns({"x": [1, 2]}))
    assert "step2" in result
    assert result["step2"].get_column("x") == [2, 4]
    assert result["step2"].get_column("y") == [10, 10]


def test_pipeline_dag_topological_order():
    dag = PipelineDAG()
    dag.add_step(PipelineStep("a", PipelineStepType.CUSTOM, double_x))
    dag.add_step(PipelineStep("b", PipelineStepType.CUSTOM, add_y, depends_on=["a"]))
    dag.add_step(PipelineStep("c", PipelineStepType.CUSTOM, double_x, depends_on=["b"]))
    order = dag._topological_order()
    assert order.index("a") < order.index("b")
    assert order.index("b") < order.index("c")


def test_pipeline_dag_list_steps():
    dag = PipelineDAG()
    dag.add_step(PipelineStep("a", PipelineStepType.CUSTOM, double_x))
    dag.add_step(PipelineStep("b", PipelineStepType.CUSTOM, add_y))
    assert dag.list_steps() == ["a", "b"]


def test_conditional_branch_true():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    result = conditional_branch(
        dt,
        condition_func=lambda t: t.nrows > 2,
        if_true=lambda t: drop_nulls(t),
        if_false=lambda t: fill_nulls(t, value=0),
    )
    assert result.nrows == 3


def test_conditional_branch_false():
    dt = DataTable.from_columns({"x": []})
    result = conditional_branch(
        dt,
        condition_func=lambda t: t.nrows > 2,
        if_true=lambda t: drop_nulls(t),
        if_false=double_x,
    )
    assert result.nrows == 0


def test_pipeline_describe():
    dag = PipelineDAG("mypipe")
    dag.add_step(PipelineStep("ingest", PipelineStepType.INGEST, double_x))
    desc = dag.describe()
    assert "mypipe" in desc
    assert "ingest" in desc
