"""Default Streamlit entry point for the AI market sizing tool."""

import importlib
import sys


_APP_MODULE = "market_sizing_app"
for _module_name in ("engine", "ai_helper", _APP_MODULE):
    _module = sys.modules.get(_module_name)
    if _module is None:
        importlib.import_module(_module_name)
    else:
        importlib.reload(_module)
