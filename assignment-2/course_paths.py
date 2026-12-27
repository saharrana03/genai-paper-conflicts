"""Locate the original prompts and frozen inputs without copying them."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
A1 = ROOT.parent / "assignment-1"
sys.path.insert(0, str(A1))
