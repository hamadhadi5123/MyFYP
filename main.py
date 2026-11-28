"""
DataMind — Primary Application Launcher.
Official UI Stack: Native PySide6 Qt Desktop Application.
Runnable via: `python main.py` or VS Code `Ctrl+Shift+D`
"""

import sys
import main_desktop


def launch_datamind():
    print("=" * 65)
    print("  DataMind: Capability-Preserving AI Co-Pilot for Educational Data Analysis")
    print("  Theoretical Foundation: Wood, Bruner & Ross (1976) Scaffolding Theory")
    print("  Launching Native PySide6 Qt Desktop Application...")
    print("=" * 65)
    main_desktop.main()


if __name__ == "__main__":
    launch_datamind()


