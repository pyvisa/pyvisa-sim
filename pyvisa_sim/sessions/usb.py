# -*- coding: utf-8 -*-
"""USB simulated session class.

:copyright: 2014-2026 by PyVISA-sim Authors, see AUTHORS for more details.
:license: MIT, see LICENSE for more details.

"""

from typing import Union

from pyvisa import constants, rname

from . import session


def _parse_id(value: str) -> Union[int, str]:
    """Convert a manufacturer id or model code, usually written as 0x1234, to an int.

    Values that are not numbers are returned unchanged.

    """
    try:
        return int(value, 16 if value.lower().startswith("0x") else 10)
    except ValueError:
        return value


class BaseUSBSession(session.MessageBasedSession):
    parsed: Union[rname.USBInstr, rname.USBRaw]

    def after_parsing(self) -> None:
        self.attrs[constants.ResourceAttribute.interface_number] = int(
            self.parsed.board
        )
        self.attrs[constants.ResourceAttribute.manufacturer_id] = _parse_id(
            self.parsed.manufacturer_id
        )
        self.attrs[constants.ResourceAttribute.model_code] = _parse_id(
            self.parsed.model_code
        )
        self.attrs[constants.ResourceAttribute.usb_serial_number] = (
            self.parsed.serial_number
        )
        self.attrs[constants.ResourceAttribute.usb_interface_number] = int(
            self.parsed.usb_interface_number
        )


@session.Session.register(constants.InterfaceType.usb, "INSTR")
class USBInstrumentSession(BaseUSBSession):
    parsed: rname.USBInstr


@session.Session.register(constants.InterfaceType.usb, "RAW")
class USBRawSession(BaseUSBSession):
    parsed: rname.USBRaw
