"""Entry point for the isolated bundled interpreter; never import user packages."""
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
module='kerbal'
if sys.argv[1:2]==['--mcp']:
    del sys.argv[1];module='kerbal.mcp'
runpy.run_module(module, run_name='__main__')
