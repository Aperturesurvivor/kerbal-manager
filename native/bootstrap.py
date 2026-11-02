"""Entry point for the isolated bundled interpreter; never import user packages."""
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
runpy.run_module('kerbal', run_name='__main__')
