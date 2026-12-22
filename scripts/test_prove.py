# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""A timed-out proof must not leave a worker writing the shared cache."""

import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import prove


class TimeoutTest(unittest.TestCase):
    def test_worker_stops_with_wrapper(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wrapper = root / "wrapper.py"
            wrapper.write_text(
                'import subprocess, sys, time\n'
                'child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(10)"], '
                'stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n'
                'print(child.pid, flush=True)\n'
                'child.wait()\n'
            )
            with patch.object(prove, "PROVE_MACOS", wrapper), self.assertRaises(subprocess.TimeoutExpired) as caught:
                prove.run_prove(root, root, root, "arm64-macos", timeout=1)
            pid = int(caught.exception.stdout)
            for _ in range(100):
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    return
                time.sleep(0.01)
            self.fail("proof worker survived wrapper timeout")


if __name__ == "__main__":
    unittest.main()
