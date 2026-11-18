import sys
from datetime import datetime, timezone


class PipelineLogger:
    def __init__(self, phase, stream=None):
        self.phase = phase
        self.stream = stream or sys.stdout
        self.step_name = "-"

    def _timestamp(self):
        return datetime.now(timezone.utc).strftime("%H:%M:%S")

    def _write(self, level, message):
        prefix = f"[{self.phase}] [{self.step_name}]"
        print(
            f"{self._timestamp()} {level:<5} {prefix} {message}",
            file=self.stream,
            flush=True,
        )

    def phase_start(self, message):
        self._write("PHASE", message)

    def step(self, name, message):
        self.step_name = name
        self._write("STEP", message)

    def info(self, message):
        self._write("INFO", message)

    def progress(self, message):
        self._write("PROG", message)

    def success(self, message):
        self._write("OK", message)

    def warning(self, message):
        self._write("WARN", message)

    def error(self, message):
        self._write("ERROR", message)
