# -*- coding: utf-8 -*-
import pyvisa
from pyvisa_sim.sessions import serial

serial.SerialInstrumentSession


def test_serial_write_with_termination_last_bit(resource_manager):
    instr = resource_manager.open_resource(
        "ASRL4::INSTR",
        read_termination="\n",
        write_termination="\r\n",
    )

    # Ensure that we test the `asrl_end` block of serial.SerialInstrumentSession.write
    instr.set_visa_attribute(
        pyvisa.constants.ResourceAttribute.asrl_end_out,
        pyvisa.constants.SerialTermination.last_bit,
    )

    instr.set_visa_attribute(
        pyvisa.constants.ResourceAttribute.send_end_enabled,
        pyvisa.constants.VI_FALSE,
    )

    instr.write("*IDN?")
    assert instr.read() == "SCPI,MOCK,VERSION_1.0"


def test_serial_bytes_in_buffer(resource_manager):
    instr = resource_manager.open_resource(
        "ASRL4::INSTR",
        read_termination="\n",
        write_termination="\r\n",
    )
    try:
        assert instr.bytes_in_buffer == 0

        instr.write("*IDN?")
        response = b"SCPI,MOCK,VERSION_1.0\n"
        assert instr.bytes_in_buffer == len(response)

        assert instr.read_bytes(4) == response[:4]
        assert instr.bytes_in_buffer == len(response) - 4

        assert instr.read() == response[4:-1].decode()
        assert instr.bytes_in_buffer == 0
    finally:
        instr.close()


def test_serial_bytes_in_buffer_counts_queued_responses(resource_manager):
    instr = resource_manager.open_resource(
        "ASRL4::INSTR",
        read_termination="\n",
        write_termination="\r\n",
    )
    try:
        instr.write("*IDN?")
        instr.write("*IDN?")
        assert instr.bytes_in_buffer == 2 * len(b"SCPI,MOCK,VERSION_1.0\n")
        instr.read()
        instr.read()
        assert instr.bytes_in_buffer == 0
    finally:
        instr.close()
