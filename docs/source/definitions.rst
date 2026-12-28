.. _definitions:

Building your own simulated instruments
=======================================

PyVISA-sim provides some simulated instruments but the real cool thing is that
it allows you to write your own in simple YAML_ files.

Here we will go through the structure of such a file, using the `one provided
with pyvisa-sim`_ as an example. The first line you will find is the
specification version:

.. code-block:: yaml

    spec: "1.1"

This allow us to introduce changes to the specification without breaking user's
code and definition files. Hopefully we will not need to do that, but we like
to be prepared. So, do not worry about this but make sure you include it.

The rest of the file can be divided in two sections: devices and resources. We
will guide you through describing the `Lantz Example Driver`_

devices
-------

It is a dictionary that defines each device, its dialogues and properties. The
keys of this dictionary are the device names which must be unique within this
file. For example:

.. code-block:: yaml

    devices:
        HP33120A:
            <here goes the device definition>
        SR830:
            <here goes the device definition>

The device definition is a dictionary with the following keys:


eom
~~~

Specifies the end-of-message for each instrument type and resource class pair.
For example:

.. code-block:: yaml

    eom:
      ASRL INSTR:
        q: "\r\n"
        r: "\n"

means that **ASRL INSTR** resource queries are expected to end in **\r\n** and
responses end in **\n**. The **q**, **r** pair is a common structure that will
repeat in dialogues, getters and setters.

You can specify the eom for as many types as you like. The correct one will be
selected when a device is assigned to a resource, as we will see later.


error
~~~~~

The error key specifies the default message to be given when a message is not
understood or the user tries to set a property outside the right range.
For example:

.. code-block:: yaml

    error: ERROR

This means that the word **ERROR** is returned.

If you want to further customize how your device handles errors, you can split
the error types in two: **command_error** which is returned when fed an invalid
command or an out of range command, or **query_error** which is returned when
trying to read an empty buffer.

.. code-block:: yaml

    error:
      response:
        command_error: null_response
      status_register:
        - q: "*ESR?"
          command_error: 32
          query_error: 4

In addition to customizing how responses are generated you can specify a status
register in which errors are tracked. Each element in the list specifies a
single register so in the example above, if both a **command_error** and
**query_error** are raised, then querying `'*ESR?'` will return `'36'`.


dialogues
~~~~~~~~~

This is one of the main concepts of PyVISA-sim. A dialogue is a query which may
be followed by a response. The dialogues item is a list of elements, normally
**q**, **r** pairs. For example:

.. code-block:: yaml

    dialogues:
      - q: "?IDN"
        r: "LSG Serial #1234"

If the response (**r**) is not provided, no response will be given by the device.
Conversely, if **null_response** is provided for response (**r**), then no
response will be given by the device as well.

You can have as many items as you want.

SCPI-compatible commands
~~~~~~~~~~~~~~~~~~~~~~~

If the command follows SCPI conventions, you can add ``scpi: true`` to a
``dialogues`` entry, a property getter or a property setter to make the command
match case-insensitively and accept valid mnemonic prefix abbreviations. Upper case characters are mandatory while lower case characters are optional.

.. code-block:: yaml

    dialogues:
      - q: ":VOLTage:IMMediate:AMPLitude?"
        r: "+1.00000000E+00"
        scpi: true

    properties:
      voltage:
        getter:
          q: ":VOLTage:IMMediate:AMPLitude?"
          r: "{:+.8E}"
          scpi: true
        setter:
          q: ":VOLTage:IMMediate:AMPLitude {:.3f}"
          scpi: true

A command such as ``:voltage:immediate:amplitude?`` or the abbreviated form
``:volt:imm:ampl?`` will therefore match the same definition.

Bracketed sections in a SCPI query are optional. For example:

.. code-block:: yaml

    dialogues:
      - q: "[SOURce:]FREQuency?"
        r: "1000000"
        scpi: true

This definition matches both ``FREQuency?`` and ``SOURce:FREQuency?``.
Numeric suffixes remain part of the mnemonic, so ``SOURce1:FREQuency?`` also
accepts abbreviated forms such as ``SOUR1:FREQ?``.

For channel-aware queries, use ``{ch_id}`` as a replacement field. The field is
preserved literally and only the SCPI mnemonic portions are abbreviated:

.. code-block:: yaml

    channels:
      channel:
        can_select: true
        ids: [1, 2]
        dialogues:
          - q: "CHANnel{ch_id}:FREQuency?"
            r: "1000000"
            scpi: true

This matches commands such as ``CHANnel1:FREQuency?``,
``CH1:FREQ?``, and ``channel2:frequency?``. Channel IDs are substituted after
SCPI mnemonic expansion and are not treated as SCPI abbreviations.

properties
~~~~~~~~~~

This is the other important part of the device. Consider it as a dialogue with
some memory. It is a dictionary. The key is the name of the property and the
value is the property definition.
For example:

.. code-block:: yaml

    properties:
      frequency:
        default: 100.0
        getter:
          q: "?FREQ"
          r: "{:.2f}"
        setter:
          q: "!FREQ {:.2f}"
          r: OK
        specs:
          min: 1
          max: 100000
          type: float

This says that there is a property called **frequency** with a default value of
**100.0**.

To get the current frequency value you need to send **?FREQ** and the response
will be formatted as **{:.2f}**. This is the PEP3101_ formatting specification.

To set the frequency value you need to send **!FREQ** followed by a number
formatted as **{:.2f}**. Again this is the PEP3101_ formatting specification
but used for parsing.

If you want know more about it, take a look at the stringparser_ library.

If setting the property was successful, the response will be **OK**.
If there was an error, the response will be **ERROR** (the default). You can
specify an error-specific error message for this setter as:

.. code-block:: yaml

            e: Some other error message.

Finally you can specify the specs of the property:

.. code-block:: yaml

        specs:
          min: 1
          max: 100000
          type: float

You can define the minimum (min) and maximum (max) values, and the type of the
value (float, int, str).
You can also specify the valid values, for example:

.. code-block:: yaml

        specs:
          valid: [1, 3, 5]

Notice that even if the type is a float, the communication is done with strings.


Raw bytes in dialogues
----------------------

Sometimes instruments use a non-ASCII communication protocol. PyVISA-sim
supports inserting raw bytes into dialog query and response definitions for
this situation.

In a query/response definition, substrings of the form ``BYTES(...)`` are
replaced with the raw bytes specified inside the parenthesis. The bytes inside
the directive may be specified using YAML's escaped 8-bit unicode characters
using the ``\x`` escape sequence. For instance, the byte ``0b10101010`` is
represented as ``\xaa``. See below for example usage.

.. code-block:: yaml

   dialogues:
     - q: "BYTES(\xaa\x55\x00\x02\x08\x01\xf4)"
       r: "BYTES(\xaa\x55\x00\x02\x08\x01\xf4)"

randomized output
-----------------

Both dialogs and properties can be configured to output random values. This can
be used to simulate those instruments that returns measurements, such as DMM.

The syntax is this: ``{RANDOM(min, max, num_of_results):<...>}``

The output will be one ore more random **float(s)** between ``min`` and ``max``.

Below are a few examples.

.. code-block:: yaml

    dialogues:
      - q: ":READ?"
        r: "{RANDOM(0, 4.55, 16):.5f}"


.. code-block:: yaml

    properties:
      voltage:
        getter:
          q: ":VOLT?"
          r: "{RANDOM(0, 10, 1):.2f}"

.. note::

    Wrong syntax will raise the following exception:

    .. code-block:: console

        pyvisa-sim: Wrong RANDOM directive, see documentation for correct usage.


resources
---------

It is a dictionary that binds resource names to device types. The keys of this
dictionary are the resource names which must be unique within this file.
For example:

.. code-block:: yaml

    resources:
        ASRL1::INSTR:
            device: device 1
        USB::0x1111::0x2222::0x1234::INSTR:
            device: device 1

Within each resource, the type is specified under the **device** key. The
associated value (e.g **device 1**) must corresponds to one of the keys in the
**devices** dictionary that is explained above. Notice that the same device type
can be bound to different resource names, creating two different objects of the
same type.

You can also bind a resource name to device defined in another file. Simply do:

.. code-block:: yaml

        ASRL3::INSTR:
            device: device 1
            filename: myfile.yaml

The path can specified in relation with the current file or in an absolute way.

If you want to use a file which is bundled with PyVISA-sim, just write:

.. code-block:: yaml

        ASRL3::INSTR:
            device: device 1
            filename: default.yaml
            bundled: true


.. _YAML: http://en.wikipedia.org/wiki/YAML
.. _`one provided with pyvisa-sim`: https://github.com/pyvisa/pyvisa-sim/blob/main/pyvisa_sim/default.yaml
.. _`YAML online parser`: http://yaml-online-parser.appspot.com/
.. _PEP3101: https://www.python.org/dev/peps/pep-3101/
.. _`Lantz Example Driver`: https://lantz.readthedocs.org/en/0.3/tutorial/building.html
.. _stringparser: https://github.com/hgrecco/stringparser
