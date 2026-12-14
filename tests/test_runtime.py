"""Tests für epuby.core.runtime (LD_LIBRARY_PATH im PyInstaller-Paket).

Aufruf:  .venv/bin/python -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.core.runtime import restore_system_library_path  # noqa: E402

BUNDLE = "/tmp/_MEIabc123"
SEP = os.pathsep


class RestoreSystemLibraryPathTest(unittest.TestCase):
    def test_not_frozen_is_noop(self):
        env = {"LD_LIBRARY_PATH": BUNDLE, "LD_LIBRARY_PATH_ORIG": "/orig"}
        restore_system_library_path(env, None)
        self.assertEqual(env, {"LD_LIBRARY_PATH": BUNDLE, "LD_LIBRARY_PATH_ORIG": "/orig"})

    def test_bundle_only_removed(self):
        env = {"LD_LIBRARY_PATH": BUNDLE}
        restore_system_library_path(env, BUNDLE)
        self.assertNotIn("LD_LIBRARY_PATH", env)

    def test_original_restored_and_orig_key_removed(self):
        env = {"LD_LIBRARY_PATH": BUNDLE, "LD_LIBRARY_PATH_ORIG": "/orig"}
        restore_system_library_path(env, BUNDLE)
        self.assertEqual(env, {"LD_LIBRARY_PATH": "/orig"})

    def test_bundle_prepended_to_original_restored(self):
        env = {
            "LD_LIBRARY_PATH": SEP.join([BUNDLE, "/orig"]),
            "LD_LIBRARY_PATH_ORIG": "/orig",
        }
        restore_system_library_path(env, BUNDLE)
        self.assertEqual(env, {"LD_LIBRARY_PATH": "/orig"})

    def test_foreign_path_untouched(self):
        # LD_LIBRARY_PATH zeigt nicht aufs Bundle -> nicht von PyInstaller gesetzt.
        env = {"LD_LIBRARY_PATH": "/some/other/lib", "LD_LIBRARY_PATH_ORIG": "/orig"}
        restore_system_library_path(env, BUNDLE)
        self.assertEqual(
            env, {"LD_LIBRARY_PATH": "/some/other/lib", "LD_LIBRARY_PATH_ORIG": "/orig"}
        )

    def test_missing_variable_is_noop(self):
        env = {"PATH": "/usr/bin"}
        restore_system_library_path(env, BUNDLE)
        self.assertEqual(env, {"PATH": "/usr/bin"})

    def test_empty_bundle_dir_is_noop(self):
        env = {"LD_LIBRARY_PATH": BUNDLE}
        restore_system_library_path(env, "")
        self.assertEqual(env, {"LD_LIBRARY_PATH": BUNDLE})


if __name__ == "__main__":
    unittest.main()
