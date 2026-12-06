import logging
import tempfile
import unittest
from pathlib import Path

from hwdiag.logging_config import LOGGER_NAME, configure_logging


class LoggingConfigTests(unittest.TestCase):
    def tearDown(self):
        logger = logging.getLogger(LOGGER_NAME)
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
        logger.setLevel(logging.WARNING)
        logger.propagate = True

    def test_configures_local_rotating_log(self):
        with tempfile.TemporaryDirectory() as directory:
            log_path = configure_logging(Path(directory))
            self.assertEqual(log_path, Path(directory) / "app.log")
            logger = logging.getLogger(LOGGER_NAME)
            try:
                logger.info("scan completed")
                for handler in logger.handlers:
                    handler.flush()
                self.assertIn("scan completed", log_path.read_text(encoding="utf-8"))
            finally:
                # Windows does not allow TemporaryDirectory to remove an open log file.
                for handler in list(logger.handlers):
                    logger.removeHandler(handler)
                    handler.close()

    def test_logging_failure_does_not_raise(self):
        with tempfile.TemporaryDirectory() as directory:
            blocked = Path(directory) / "not-a-directory"
            blocked.write_text("file", encoding="utf-8")
            self.assertIsNone(configure_logging(blocked / "logs"))


if __name__ == "__main__":
    unittest.main()
