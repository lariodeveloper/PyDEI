import subprocess
import sys

import pytest


@pytest.mark.parametrize("module", ["pydei.core", "pydei.designer"])
def test_module_does_not_import_flet(module):
    code = f"import sys, {module}; assert 'flet' not in sys.modules, sorted(sys.modules)"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
