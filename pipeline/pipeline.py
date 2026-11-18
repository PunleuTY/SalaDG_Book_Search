import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.clean import BookCleaner  # noqa: E402
from pipeline.fetch import BookFetcher  # noqa: E402
from pipeline.grade import GradeExtractor  # noqa: E402
from utils.log import PipelineLogger  # noqa: E402


class Pipeline:
    def __init__(self, fetcher=None, cleaner=None, extractor=None, logger=None):
        self.log = logger or PipelineLogger("pipeline")
        self.fetcher = fetcher or BookFetcher(logger=PipelineLogger("fetch"))
        self.cleaner = cleaner or BookCleaner(logger=PipelineLogger("clean"))
        self.extractor = extractor or GradeExtractor(logger=PipelineLogger("grade"))

    def run_stage(self, name, action):
        self.log.step(name, f"run {name} stage")
        started = time.perf_counter()
        action()
        duration = round(time.perf_counter() - started, 2)
        self.log.step(name, f"{name} stage completed in {duration}s")

    def run(self):
        started = time.perf_counter()
        self.log.phase_start("start full pipeline")

        try:
            self.run_stage("fetch", self.fetcher.crawl)
            self.run_stage("clean", self.cleaner.clean)
            self.run_stage("grade", self.extractor.extract)
        except Exception as exc:
            duration = round(time.perf_counter() - started, 2)
            self.log.error(f"pipeline stopped after {duration}s: {exc}")
            self.log.step("summary", f"pipeline failed after {duration}s")
            raise

        duration = round(time.perf_counter() - started, 2)
        self.log.step("summary", f"pipeline completed in {duration}s")
        self.log.success("pipeline completed")
        return 0


def main():
    return Pipeline().run()


if __name__ == "__main__":
    raise SystemExit(main())
