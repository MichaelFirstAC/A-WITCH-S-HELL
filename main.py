"""A Witch's Hell - run this file to play.

    python main.py            normal game
    python main.py --debug    developer tools (god mode, spawn keys, ...)
"""

import argparse

from witchhell.game import Game

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="A Witch's Hell")
    parser.add_argument("--debug", action="store_true",
                        help="enable developer tools (F1 shows the hotkeys)")
    Game(debug=parser.parse_args().debug).run()
