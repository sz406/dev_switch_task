import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "src" / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


v2 = load_module("dev_switch_task", "dev_switch_task.py")
legacy = load_module("dev_switch_legacy", "dev_switch_legacy.py")


class CurrentControllerTests(v2.SelfTests):
    pass


class LegacyControllerTests(legacy.SelfTests):
    pass


if __name__ == "__main__":
    unittest.main()
