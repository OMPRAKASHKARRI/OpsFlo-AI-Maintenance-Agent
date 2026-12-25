import pytest
from pydantic import ValidationError

from app.task5_tool_calling.registry import REGISTRY, tool_definitions
from app.task5_tool_calling.schemas import DowntimeArgs
from app.task5_tool_calling.tools import calculate_downtime, estimate_repair_cost


@pytest.mark.parametrize("bad", [-1, True, "5", None, float("nan"), float("inf")])
def test_invalid_numbers_are_rejected(bad):
    with pytest.raises(ValidationError):
        DowntimeArgs.model_validate({"hours": bad, "cost_per_hour": 10})


def test_calculations_are_deterministic():
    assert calculate_downtime(5, 2000) == {"total_cost": 10000}
    assert estimate_repair_cost(0.1, 0.2) == {"total_cost": 0.3}


def test_schemas_forbid_extra_arguments():
    assert len(tool_definitions()) == len(REGISTRY) == 3
    for definition in tool_definitions():
        assert definition["function"]["parameters"]["additionalProperties"] is False
