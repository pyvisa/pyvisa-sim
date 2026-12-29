# -*- coding: utf-8 -*-
from typing import Dict, Tuple, cast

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
            "dialogues": [{"q": "[SOURce:]FREQuency?", "r": "1 GHz", "scpi": True}],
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
            "dialogues": [{"q": "SOURce1:FREQuency?", "r": "1 GHz", "scpi": True}],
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
    with pytest.raises(ValueError, match="Nested optional sections are not supported"):
        parser.Component().add_dialogue("[[SOURce:]FREQuency]? ", "1 GHz", scpi=True)


def test_optional_sections_are_only_expanded_in_scpi_command_part() -> None:
    variants = component._query_variants_for_scpi("FREQuency? [SOURce]")

    assert "frequency? [SOURce]" in variants
    assert "frequency? [source]" not in variants


@pytest.mark.parametrize(
    "query, short_variant, long_variant, placeholder",
    [
        (
            "CHANnel{ch_id}:FREQuency?",
            "chan{ch_id}:freq?",
            "channel{ch_id}:frequency?",
            "{ch_id}",
        ),
        (
            "CHANnel{CH_ID}:FREQuency?",
            "chan{CH_ID}:freq?",
            "channel{CH_ID}:frequency?",
            "{CH_ID}",
        ),
    ],
)
def test_scpi_channel_placeholder_is_preserved(
    query: str, short_variant: str, long_variant: str, placeholder: str
) -> None:
    variants = component._query_variants_for_scpi(query)

    assert short_variant in variants
    assert long_variant in variants
    assert all(placeholder in variant for variant in variants)
    assert component._lowercase_outside_placeholders(query) == (
        f"channel{placeholder}:frequency?"
    )


@pytest.mark.parametrize(
    "channel_id, query",
    [
        ("1", b"chan1:freq?"),
        ("A", b"CHANNELA:FREQUENCY?"),
    ],
)
def test_scpi_channel_placeholder_matches_channel_ids(
    channel_id: str, query: bytes
) -> None:
    device = parser.Device("dev", b"")
    channel = parser.Channels(device, [channel_id], True)
    channel.add_dialogue(
        "CHANnel{ch_id}:FREQuency?",
        "OK",
        scpi=True,
    )

    assert channel.match(query) == b"OK"


@pytest.mark.parametrize(
    "channel_id, set_query, get_query",
    [
        (1, b"channel1:power 7", b"channel1:power?"),
        (1, b"chan1:pow 7", b"chan1:pow?"),
        ("A", b"CHANNELA:POWER 7", b"CHANNELA:POWER?"),
    ],
)
def test_scpi_channel_placeholder_setter_preserves_id(
    channel_id: str | int, set_query: bytes, get_query: bytes
) -> None:
    device = parser.Device("dev", b"")
    channel = parser.Channels(device, [channel_id], True)
    channel.add_property(
        "power",
        "0",
        ("CHANnel{ch_id}:POWer?", "{:d}"),
        ("CHANnel{ch_id}:POWer {:d}", "OK", "ERROR"),
        {"type": "int"},
        getter_scpi=True,
        setter_scpi=True,
    )

    assert channel.match(set_query) == b"OK"
    assert channel.match(get_query) == b"7"


@pytest.mark.parametrize(
    "query, want",
    [
        ("FREQuency?", ["FREQuency?"]),
        ("[SOURce:]FREQuency?", ["FREQuency?", "SOURce:FREQuency?"]),
        ("SOURce[1]:FREQuency?", ["SOURce:FREQuency?", "SOURce1:FREQuency?"]),
        (
            "[SOURce:][VOLTage:]FREQuency?",
            [
                "FREQuency?",
                "VOLTage:FREQuency?",
                "SOURce:FREQuency?",
                "SOURce:VOLTage:FREQuency?",
            ],
        ),
        ("[]FREQuency?", ["FREQuency?"]),
    ],
)
def test_expand_optional_scpi_sections(query: str, want: list[str]) -> None:
    assert component._expand_optional_sections(query) == want


@pytest.mark.parametrize(
    "query, message",
    [
        ("FREQuency]", "Unmatched closing bracket"),
        ("[SOURce:FREQuency?", "Unmatched opening bracket"),
        ("[[SOURce:]FREQuency]", "Nested optional sections"),
    ],
)
def test_expand_optional_scpi_sections_rejects_malformed_queries(
    query: str, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        component._expand_optional_sections(query)


@pytest.mark.parametrize(
    "query, digits",
    [
        ("SOURce1:FREQuency?", "1"),
        ("SOURce12:FREQuency?", "12"),
    ],
)
def test_numeric_scpi_mnemonics_preserve_suffix(query: str, digits: str) -> None:
    variants = component._query_variants_for_scpi(query)

    assert f"sour{digits}:freq?" in variants


@pytest.mark.parametrize(
    "query, want",
    [
        ("", [""]),
        ("BOGUS", ["b", "bo", "bog", "bogu", "bogus"]),
        ("OUTPut", ["o", "ou", "out", "outp", "outpu", "output"]),
    ],
)
def test_query_variant_edge_cases(query: str, want: list[str]) -> None:
    variants = component._query_variants_for_scpi(query)
    assert variants == want


@pytest.mark.parametrize(
    "query",
    [
        b"\xff",
        b"",
        b"BOGUS",
    ],
)
def test_scpi_match_normalization_fallback(query: bytes) -> None:
    comp = parser.Component()
    comp.add_dialogue("OUTPut", "OK", scpi=True)
    comp.add_property(
        "output",
        "0",
        ("OUTPut?", "{:d}"),
        None,
        {"type": "int"},
        getter_scpi=True,
    )

    assert comp._match_dialog(query) is None
    assert comp._match_getters(query) is None


def test_scpi_dialogue_and_getter_support_random_responses() -> None:
    comp = parser.Component()
    comp.add_dialogue(
        "OUTPut",
        "{RANDOM(1, 1, 1):.0f}",
        scpi=True,
    )
    comp.add_property(
        "output",
        "0",
        ("OUTPut?", "{RANDOM(1, 1, 1):.0f}"),
        None,
        {"type": "int"},
        getter_scpi=True,
    )

    assert comp._match_dialog(b"outp") == b"1"
    assert comp._match_getters(b"outp?") == b"1"


def test_scpi_normalization_errors_fall_back_to_original_query(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def raise_type_error(query: bytes) -> bytes:
        raise TypeError("invalid query")

    monkeypatch.setattr(component, "_normalize_scpi_match", raise_type_error)
    comp = parser.Component()
    comp.add_dialogue("OUTPut", "OK", scpi=True)
    comp.add_property(
        "output",
        "0",
        ("OUTPut?", "{:d}"),
        None,
        {"type": "int"},
        getter_scpi=True,
    )

    assert comp._match_dialog(b"OUTPut") is None
    assert comp._match_getters(b"OUTPut?") is None


def test_channel_exact_and_scpi_getters() -> None:
    device = parser.Device("dev", b"")
    channel = parser.Channels(device, ["1"], True)
    channel.add_property(
        "exact",
        "1",
        ("VALue?", "{:d}"),
        None,
        {"type": "int"},
        getter_scpi=False,
    )
    channel.add_property(
        "scpi",
        "2",
        ("SOURce?", "{:d}"),
        None,
        {"type": "int"},
        getter_scpi=True,
    )

    assert channel.match(b"VALUE?") is None
    assert channel.match(b"VALue?") == b"1"
    assert channel.match(b"sour?") == b"2"


def test_getter_requires_response() -> None:
    with pytest.raises(ValueError, match="Response is required but not found"):
        parser.update_component(
            "dev",
            parser.Component(),
            {"properties": {"output": {"getter": {"q": "OUTPut?"}}}},
        )


def test_eom_requires_read_termination() -> None:
    with pytest.raises(ValueError, match="No read termination specified"):
        parser.get_device(
            "dev",
            {"eom": {"TCPIP INSTR": {"q": "\n"}}},
            cast(parser.Loader, None),
            {},
        )
