"""P&ID Process Simulator - Entry point."""

import subprocess
import sys


def main():
    """Launch the Streamlit application."""
    subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])


if __name__ == "__main__":
    main()
