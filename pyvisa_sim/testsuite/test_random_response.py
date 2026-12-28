import pytest

from pyvisa_sim.component import random_response


@pytest.mark.parametrize(
    "low, high",
    [
        ("0", "10.5"),
        ("-5", "5"),
        ("-10.5", "-3.25"),
        ("2", "2"),
        ("+1.", "+2."),
        ("-.5", ".5"),
        ("1e-3", "2E-3"),
        ("-1.5e+3", "-.5e3"),
        ("1.e2", "2e2"),
    ],
)
def test_random_response_range(low, high):
    values = random_response(f"{{RANDOM({low}, {high}, 3):.17g}}").split(", ")
    assert len(values) == 3
    assert all(float(low) <= float(value) <= float(high) for value in values)


@pytest.mark.parametrize("number", ["", ".", "-", "e3", "1e", "1e+", "1.2.3", "abc"])
def test_random_response_invalid_number(number):
    with pytest.raises(Exception, match="Wrong RANDOM directive"):
        random_response(f"{{RANDOM({number}, 5, 1):.2f}}")
