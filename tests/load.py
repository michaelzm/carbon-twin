"""Loads the plugin folder as the package carbon_twin, whatever the folder is called."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if "carbon_twin" not in sys.modules:
    spec = importlib.util.spec_from_file_location("carbon_twin", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
    sys.modules["carbon_twin"] = module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
