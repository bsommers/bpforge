"""Internal single-use renderer. Only the queue parent may commit item status."""

import json
import sys

from .domain import Conversion, Failure
from .imaging import convert
from .scene import Scene, compose
from .storage import digest, read_input


def render_item(row):
    def checked(uri):
        data = read_input(uri)
        if digest(data) != expected[uri]:
            raise Failure("ERR_CONFLICT")
        return data

    expected = json.loads(row["hashes"])
    data = json.loads(row["request"])
    try:
        if "input_uri" in data:
            return convert(Conversion(**data), reader=checked)
        return compose(Scene(**data), bool(row["video"]))
    except Failure as e:
        return e.result()
    except (OSError, ValueError):
        return Failure("ERR_IO").result()


if __name__ == "__main__":
    print(json.dumps(render_item(json.load(sys.stdin))))
