"""

Cozmo protocol encoder generator. Regenerates pycozmo/protocol_encoder.py from pycozmo/protocol_declaration.py.

Usage:

    python -m pycozmo.tools.protocol_generator

"""

import os
from io import StringIO

from pycozmo import protocol_generator


ENCODER_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "protocol_encoder.py")


def main() -> None:
    buf = StringIO()
    protocol_generator.ProtocolGenerator(buf).generate()
    with open(ENCODER_PATH, "w", newline="\n") as f:
        f.write(buf.getvalue())
    print(f"Generated {ENCODER_PATH}")


if __name__ == "__main__":
    main()
