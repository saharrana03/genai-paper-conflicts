"""Keep the report command 'python evaluate.py' working from the project root."""
from pathlib import Path
import runpy
import sys

if __name__ == "__main__":
    folder = Path(__file__).resolve().parent / "assignment-2"
    sys.path.insert(0, str(folder))
    runpy.run_path(str(folder / "evaluate.py"), run_name="__main__")
