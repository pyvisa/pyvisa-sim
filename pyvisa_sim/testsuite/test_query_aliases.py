# -*- coding: utf-8 -*-
"""Tests for dialogues, getters and setters accepting several query forms."""

import os

import pytest

import pyvisa
from pyvisa_sim.component import iter_queries
from pyvisa_sim.parser import _get_pair, _get_triplet

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "query_aliases.yaml")


@pytest.fixture
def instr():
    rm = pyvisa.ResourceManager(FIXTURE + "@sim")
    inst = rm.open_resource(
        "TCPIP::localhost:5555::INSTR", read_termination="\n", write_termination="\n"
    )
    yield inst
    inst.close()
    rm.close()


def test_dialogue_aliases(instr):
    assert instr.query("*IDN?") == "SCPI,ALIAS,0,1.0"
    assert instr.query("*idn?") == "SCPI,ALIAS,0,1.0"


@pytest.mark.parametrize(
    "getter", [":SOURCE1:FUNCTION:SHAPE?", ":SOUR1:FUNC:SHAP?", ":FUNC?"]
)
def test_getter_aliases_share_the_property(instr, getter):
    assert instr.query(getter) == "DC"


@pytest.mark.parametrize(
    "setter, getter",
    [
        (":SOURCE1:FUNCTION:SHAPE PULS", ":FUNC?"),
        (":SOUR1:FUNC:SHAP PULS", ":SOURCE1:FUNCTION:SHAPE?"),
        (":FUNC PULS", ":SOUR1:FUNC:SHAP?"),
    ],
)
def test_setter_aliases_share_the_property(instr, setter, getter):
    assert instr.query(setter) == "OK"
    assert instr.query(getter) == "PULS"


def test_setter_alias_still_validates(instr):
    assert instr.query(":FUNC SINE") == "ERROR"
    assert instr.query(":FUNC?") == "DC"


def test_channel_aliases(instr):
    assert instr.query("CHANNEL2:NAME?") == "OUT"
    assert instr.query("CH1:NAME?") == "OUT"
    instr.write("CHANNEL2:VOLTAGE 3.50")
    assert instr.query("CH2:VOLT?") == "3.50"
    # Other channel untouched
    assert instr.query("CHANNEL1:VOLTAGE?") == "1.00"


def test_string_query_is_unchanged():
    assert _get_pair({"q": " ?IDN ", "r": " x "}) == ("?IDN", "x")


def test_list_queries_are_stripped():
    q, r, _ = _get_triplet({"q": [" A {} ", "B {}"], "r": "OK"})
    assert q == ["A {}", "B {}"]
    assert r == "OK"


@pytest.mark.parametrize("bad", [[], [1, 2], {"a": "b"}])
def test_invalid_query_lists_are_rejected(bad):
    with pytest.raises(ValueError):
        _get_pair({"q": bad, "r": "x"})


def test_iter_queries():
    assert list(iter_queries("A?")) == ["A?"]
    assert list(iter_queries(("A?", "B?"))) == ["A?", "B?"]
    with pytest.raises(ValueError):
        list(iter_queries([]))
    with pytest.raises(TypeError):
        list(iter_queries(["A?", 3]))  # type: ignore[list-item]


def test_malformed_alias_in_yaml_reports_device(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text(
        'spec: "1.1"\n'
        "devices:\n"
        "  bad:\n"
        "    dialogues:\n"
        "      - q: []\n"
        "        r: x\n"
        "resources:\n"
        "  ASRL9::INSTR:\n"
        "    device: bad\n",
        encoding="utf-8",
    )
    with pytest.raises(Exception, match="malformed dialogue"):
        pyvisa.ResourceManager(str(path) + "@sim").open_resource("ASRL9::INSTR")
