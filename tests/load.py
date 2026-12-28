"""Makes the plugin folder the package carbon_twin, whatever the folder is called, without its __init__.py: that one needs Hermes."""
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if "carbon_twin" not in sys.modules:
    sys.modules["carbon_twin"] = types.ModuleType("carbon_twin")
    sys.modules["carbon_twin"].__path__ = [str(ROOT)]
