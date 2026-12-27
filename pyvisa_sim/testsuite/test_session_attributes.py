# -*- coding: utf-8 -*-
import pytest

import pyvisa
from pyvisa import rname
from pyvisa.constants import ResourceAttribute, StatusCode
from pyvisa_sim.sessions.session import Session


def _session(resource_name):
    parsed = rname.parse_resource_name(resource_name)
    cls = Session.get_session_class(parsed.interface_type_const, parsed.resource_class)
    return cls(0, resource_name, parsed)


# One resource name, on board 2, for each supported type of session.
RESOURCE_NAMES = [
    "ASRL2::INSTR",
    "GPIB2::8::INSTR",
    "TCPIP2::localhost::inst0::INSTR",
    "TCPIP2::localhost::5025::SOCKET",
    "USB2::0x1111::0x2222::SN42::0::INSTR",
    "USB2::0x1111::0x2222::SN42::0::RAW",
]


def test_all_session_types_are_covered():
    covered = {
        (parsed.interface_type_const, parsed.resource_class)
        for parsed in map(rname.parse_resource_name, RESOURCE_NAMES)
    }

    assert covered == set(Session._session_classes)


@pytest.mark.parametrize("resource_name", RESOURCE_NAMES)
def test_common_attributes(resource_name):
    session = _session(resource_name)

    assert session.get_attribute(ResourceAttribute.interface_number)[0] == 2
    # The default termination character is a line feed.
    assert session.get_attribute(ResourceAttribute.termchar)[0] == ord("\n")

    status = session.set_attribute(ResourceAttribute.termchar, ord("\r"))
    assert status == StatusCode.success
    assert session.get_attribute(ResourceAttribute.termchar)[0] == ord("\r")


@pytest.mark.parametrize("board", [0, 2])
def test_gpib_attributes(board):
    session = _session(f"GPIB{board}::8::3::INSTR")

    assert session.get_attribute(ResourceAttribute.interface_number)[0] == board
    assert session.get_attribute(ResourceAttribute.gpib_primary_address)[0] == 8
    assert session.get_attribute(ResourceAttribute.gpib_secondary_address)[0] == 3


@pytest.mark.parametrize("resource_class", ["INSTR", "RAW"])
@pytest.mark.parametrize(
    "manufacturer, model, expected",
    [
        ("0x1AB1", "0x04CE", (0x1AB1, 0x04CE)),
        ("6833", "0012", (6833, 12)),
        ("MANUFACTURER", "MODEL", ("MANUFACTURER", "MODEL")),
    ],
)
def test_usb_attributes(resource_class, manufacturer, model, expected):
    session = _session(f"USB1::{manufacturer}::{model}::SN42::3::{resource_class}")

    assert session.get_attribute(ResourceAttribute.interface_number)[0] == 1
    assert session.get_attribute(ResourceAttribute.usb_interface_number)[0] == 3
    assert session.get_attribute(ResourceAttribute.usb_serial_number)[0] == "SN42"
    assert (
        session.get_attribute(ResourceAttribute.manufacturer_id)[0],
        session.get_attribute(ResourceAttribute.model_code)[0],
    ) == expected


def test_attributes_of_opened_resources(resource_manager):
    with resource_manager.open_resource(
        "USB0::0x1111::0x2222::0x1234::0::INSTR"
    ) as usb:
        assert usb.manufacturer_id == 0x1111
        assert usb.model_code == 0x2222

    with resource_manager.open_resource("GPIB0::8::INSTR") as gpib:
        attribute = pyvisa.constants.ResourceAttribute.termchar
        assert gpib.get_visa_attribute(attribute) == ord("\n")
