import pytest

from pyvisa_sim.component import random_response


@pytest.mark.parametrize(
    "low, high", [("0", "10.5"), ("-5", "5"), ("-10.5", "-3.25"), ("2", "2")]
)
def test_random_response_range(low, high):
    values = random_response(f"{{RANDOM({low}, {high}, 3):.2f}}").split(", ")
    assert len(values) == 3
    assert all(float(low) <= float(value) <= float(high) for value in values)
