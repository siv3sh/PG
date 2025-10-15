from __future__ import annotations

import sys

from .engine import TalentScoutEngine


def main() -> int:
    engine = TalentScoutEngine()
    print(engine.receive(""))
    while True:
        try:
            user = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            user = "bye"
        reply = engine.receive(user)
        print(reply)
        if engine.state.completed:
            return 0


if __name__ == "__main__":
    sys.exit(main())



