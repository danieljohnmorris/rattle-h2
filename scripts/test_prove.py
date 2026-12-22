# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""A timed-out proof must not leave a worker writing the shared cache."""

import os
import signal
import subprocess
import sys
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
            self.assert_stopped(int(caught.exception.stdout))

    def test_interrupted_driver(self):
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signal=sig), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                wrapper = root / "rattle/bootstrap/macos/prove_macos.py"
                wrapper.parent.mkdir(parents=True)
                wrapper.write_text(
                    'import os, subprocess, sys\n'
                    'from pathlib import Path\n'
                    'child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(10)"], '
                    'stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n'
                    'Path("worker").write_text(str(child.pid))\n'
                    f'os.kill(os.getppid(), {int(sig)})\n'
                    'child.wait()\n'
                )
                # Isolate the driver's build directory from any real verification run.
                driver = root / "scripts/prove.py"
                driver.parent.mkdir()
                driver.write_bytes(Path(prove.__file__).read_bytes())
                result = subprocess.run(
                    [sys.executable, driver], cwd=root, env={**os.environ, "RATTLE_REPO": directory},
                    capture_output=True, timeout=5,
                )
                self.assertIn(result.returncode, (-int(sig), 128 + int(sig)), result.stdout)
                self.assert_stopped(int((root / "worker").read_text()))

    def assert_stopped(self, pid):
        for _ in range(100):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.01)
        self.fail("proof worker survived its driver")


if __name__ == "__main__":
    unittest.main()
