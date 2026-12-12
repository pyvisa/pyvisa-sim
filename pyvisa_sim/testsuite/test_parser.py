# -*- coding: utf-8 -*-
from typing import Dict, Tuple

import pytest

from pyvisa_sim import component, parser
from pyvisa_sim.component import NoResponse, OptionalStr


@pytest.mark.parametrize(
    "dialogue_dict, want",
    [
        ({"q": "foo", "r": "bar"}, ("foo", "bar")),
        ({"q": "foo ", "r": " bar"}, ("foo", "bar")),
        ({"q": " foo", "r": "bar "}, ("foo", "bar")),
        ({"q": " foo ", "r": " bar "}, ("foo", "bar")),
        # Make sure to support queries that don't have responses
        ({"q": "foo"}, ("foo", NoResponse)),
        # Ignore other keys
        ({"q": "foo", "bar": "bar"}, ("foo", NoResponse)),
    ],
)
def test_get_pair(dialogue_dict: Dict[str, str], want: Tuple[str, OptionalStr]) -> None:
    got = parser._get_pair(dialogue_dict)
    assert got == want


def test_get_pair_requires_query_key() -> None:
    with pytest.raises(KeyError):
        parser._get_pair({"r": "bar"})


@pytest.mark.parametrize(
    "dialogue_dict, want",
    [
        ({"q": "foo", "r": "bar", "e": "baz"}, ("foo", "bar", "baz")),
        ({"q": "foo ", "r": " bar", "e": " baz "}, ("foo", "bar", "baz")),
        ({"q": " foo", "r": "bar ", "e": "baz "}, ("foo", "bar", "baz")),
        ({"q": " foo ", "r": " bar ", "e": " baz"}, ("foo", "bar", "baz")),
        # Make sure to support queries that don't have responses
        ({"q": "foo"}, ("foo", NoResponse, NoResponse)),
        ({"q": "foo", "r": "bar"}, ("foo", "bar", NoResponse)),
        ({"q": "foo", "e": "bar"}, ("foo", NoResponse, "bar")),
        # Ignore other keys
        ({"q": "foo", "bar": "bar"}, ("foo", NoResponse, NoResponse)),
    ],
)
def test_get_triplet(
    dialogue_dict: Dict[str, str], want: Tuple[str, OptionalStr, OptionalStr]
) -> None:
    got = parser._get_triplet(dialogue_dict)
    assert got == want


def test_get_triplet_requires_query_key() -> None:
    with pytest.raises(KeyError):
        parser._get_triplet({"r": "bar"})


def test_update_component_supports_scpi_queries() -> None:
    comp = parser.Component()
    parser.update_component(
        "dev",
        comp,
        {
            "dialogues": [{"q": "OUTPut", "r": "OK", "scpi": True}],
            "properties": {
                "output": {
                    "default": 0,
                    "getter": {"q": "OUTPut?", "r": "{:d}", "scpi": True},
                    "setter": {"q": "OUTPut {:d}", "r": "OK", "scpi": True},
                    "specs": {"type": "int"},
                }
            },
        },
    )

    assert comp._match_dialog(b"outp") == b"OK"
    assert comp._match_dialog(b"OUTPUT") == b"OK"
    assert comp._match_getters(b"OUTPU?") == b"0"
    assert comp._match_setters(b"output 7") == b"OK"
    assert comp._properties["output"].get_value() == 7


def test_update_component_supports_optional_scpi_query_sections() -> None:
    comp = parser.Component()
    parser.update_component(
        "dev",
        comp,
        {
            "dialogues": [
                {"q": "[SOURce:]FREQuency?", "r": "1 GHz", "scpi": True}
            ],
            "properties": {
                "frequency": {
                    "default": 100,
                    "getter": {
                        "q": "[SOURce:]FREQuency?",
                        "r": "{:d}",
                        "scpi": True,
                    },
                    "specs": {"type": "int"},
                }
            },
        },
    )

    assert comp._match_dialog(b"frequency?") == b"1 GHz"
    assert comp._match_dialog(b"source:freq?") == b"1 GHz"
    assert comp._match_dialog(b"sour:fre?") == b"1 GHz"
    assert comp._match_getters(b"freq?") == b"100"
    assert comp._match_getters(b"sour:freq?") == b"100"


def test_update_component_supports_numeric_scpi_query_mnemonics() -> None:
    comp = parser.Component()
    parser.update_component(
        "dev",
        comp,
        {
            "dialogues": [
                {"q": "SOURce1:FREQuency?", "r": "1 GHz", "scpi": True}
            ],
        },
    )

    assert comp._match_dialog(b"sour1:frequency?") == b"1 GHz"
    assert comp._match_dialog(b"SOUR1:FREQ?") == b"1 GHz"


def test_update_channel_supports_optional_scpi_query_sections() -> None:
    device = parser.Device("dev", b"")
    channel = parser.Channels(device, ["1"], True)
    channel.add_dialogue("[SOURce:]FREQuency?", "1 GHz", scpi=True)

    assert channel.match(b"frequency?") == b"1 GHz"
    assert channel.match(b"source:freq?") == b"1 GHz"


def test_nested_optional_scpi_query_sections_raise() -> None:
    with pytest.raises(
        ValueError, match="Nested optional sections are not supported"
    ):
        parser.Component().add_dialogue(
            "[[SOURce:]FREQuency]? ", "1 GHz", scpi=True
        )


def test_optional_sections_are_only_expanded_in_scpi_command_part() -> None:
    variants = component._query_variants_for_scpi("FREQuency? [SOURce]")

    assert "frequency? [SOURce]" in variants
    assert "frequency? [source]" not in variants
