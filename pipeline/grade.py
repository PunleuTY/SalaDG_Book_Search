import json
import re
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.config import CLEANED_OUTPUT_FILE, GRADED_OUTPUT_FILE  # noqa: E402
from utils.log import PipelineLogger  # noqa: E402
from utils.report import append_report, relative_path  # noqa: E402

KHMER_TO_ARABIC = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")
INVISIBLE_CHARS = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u00a0"), " ")

GRADE_KEYWORD_RE = re.compile(
    r"(?:ថ្នាក់\s*(?:ទី|ទិ)?|grades?)\s*[:៖]?\s*"
    r"([0-9]{1,2}(?:\s*(?:-|ដល់|to|,|/|&|និង)\s*"
    r"(?:(?:ថ្នាក់\s*)?(?:ទី|ទិ)?\s*)?[0-9]{1,2})*)",
    re.IGNORECASE,
)
GRADE_RANGE_RE = re.compile(
    r"(?<!ឆ្នាំ\s)ទី\s*([0-9]{1,2})\s*ដល់\s*"
    r"(?:(?:ថ្នាក់\s*)?(?:ទី|ទិ)?\s*)?([0-9]{1,2})"
)
BARE_GRADE_RE = re.compile(
    r"(?:គណិតវិទ្យា|រូបវិទ្យា|គីមីវិទ្យា|ជីវវិទ្យា|វិទ្យាសាស្ត្រ\S*|"
    r"ភាសា\S*|អក្សរសាស្ត្រ\S*|ប្រវត្តិ\S*|ភូមិវិទ្យា|ពលរដ្ឋវិជ្ជា|"
    r"សីលធម៌|គេហវិទ្យា|កសិកម្ម|បច្ចេកវិទ្យា|កុំព្យូទ័រ|សិល្បៈ|"
    r"ict|math(?:ematics)?|physics|chemistry|biology|science|history|"
    r"geography|english|literature)\s*ទី\s*([0-9]{1,2})",
    re.IGNORECASE,
)

PHD_RE = re.compile(r"\bphd\b|doctorate|doctoral|សញ្ញាបត្របណ្ឌិត|កម្រិតបណ្ឌិត")
MASTER_RE = re.compile(
    r"អនុបណ្ឌិត|បរិញ្ញាបត្រជាន់ខ្ពស់|"
    r"master\s*'?s?\s*(?:degree|program|programme|thesis|dissertation)"
)
BACHELOR_RE = re.compile(r"បរិញ្ញាបត្រ|បរិញ្ញា\s*\+|bachelor")

PRESCHOOL_RE = re.compile(r"មត្តេយ្យ|preschool|pre-school|kindergarten")
PRIMARY_RE = re.compile(
    r"បឋមសិក្សា|\bprimary\b|primary\s*school|elementary\s*school"
)
LOWER_SECONDARY_RE = re.compile(
    r"អនុវិទ្យាល័យ|មធ្យមសិក្សាបឋមភូមិ|lower[\s-]secondary|middle\s*school"
)
UPPER_SECONDARY_RE = re.compile(
    r"(?<!មហា)(?<!សាកល)(?<!អនុ)វិទ្យាល័យ|"
    r"មធ្យមសិក្សាទុតិយភូមិ|upper[\s-]secondary|high\s*school"
)
SECONDARY_RE = re.compile(
    r"មធ្យមសិក្សា|secondary\s*school|secondary education"
)

STAGE_ORDER = (
    "preschool",
    "primary",
    "lower_secondary",
    "upper_secondary",
    "secondary",
)


class GradeExtractor:
    def __init__(
        self,
        input_file=CLEANED_OUTPUT_FILE,
        output_file=GRADED_OUTPUT_FILE,
        logger=None,
        progress_every=1000,
    ):
        self.input_file = Path(input_file)
        self.output_file = Path(output_file)
        self.log = logger or PipelineLogger("grade")
        self.progress_every = progress_every

    def normalize_text(self, value):
        if not isinstance(value, str):
            return ""
        value = unicodedata.normalize("NFC", value).lower()
        value = value.translate(KHMER_TO_ARABIC).translate(INVISIBLE_CHARS)
        value = value.replace("–", "-").replace("—", "-").replace("_", "-")
        return re.sub(r"\s+", " ", value).strip()

    def build_search_text(self, book):
        parts = [book.get("title") or ""]
        for key in ("tags", "subcategories_kh", "subcategories_en"):
            values = book.get(key) or []
            if isinstance(values, str):
                parts.append(values)
            elif isinstance(values, (list, tuple)):
                parts.extend(str(value) for value in values if value)
        return " ".join(parts)

    def expand_grade_expression(self, expression, grades):
        expression = re.sub(r"ថ្នាក់|ទី|ទិ", "", expression)
        expression = expression.replace("ដល់", "-").replace("to", "-")
        expression = expression.replace("និង", ",").replace("&", ",")
        expression = expression.replace("/", ",")
        expression = re.sub(r"\s*-\s*", "-", expression)
        expression = re.sub(r"\s*,\s*", ",", expression)

        for part in re.split(r"[,\s]+", expression):
            if not part:
                continue
            if "-" in part:
                start, end = part.split("-", 1)
                if start.isdigit() and end.isdigit():
                    low, high = int(start), int(end)
                    if low <= high:
                        grades.update(range(low, high + 1))
                    else:
                        grades.add(low)
            elif part.isdigit():
                grades.add(int(part))

    def extract_explicit_grades(self, text):
        grades = set()
        for match in GRADE_KEYWORD_RE.finditer(text):
            if match.group(1):
                self.expand_grade_expression(match.group(1), grades)

        for match in GRADE_RANGE_RE.finditer(text):
            low, high = int(match.group(1)), int(match.group(2))
            if low <= high:
                grades.update(range(low, high + 1))
            else:
                grades.add(low)

        for match in BARE_GRADE_RE.finditer(text):
            grades.add(int(match.group(1)))

        return {grade for grade in grades if 1 <= grade <= 12}

    def extract_grade(self, book):
        title_text = self.normalize_text(book.get("title"))
        title_grades = self.extract_explicit_grades(title_text)
        if title_grades:
            return " | ".join(str(grade) for grade in sorted(title_grades)), "title"

        text = self.normalize_text(self.build_search_text(book))
        metadata_grades = self.extract_explicit_grades(text)
        if metadata_grades:
            return (
                " | ".join(str(grade) for grade in sorted(metadata_grades)),
                "metadata",
            )

        if PHD_RE.search(text):
            return "phd", "degree"
        if MASTER_RE.search(text):
            return "master", "degree"
        if BACHELOR_RE.search(text):
            return "bachelor", "degree"

        stages = set()
        if PRESCHOOL_RE.search(text):
            stages.add("preschool")
        if PRIMARY_RE.search(text):
            stages.add("primary")
        if LOWER_SECONDARY_RE.search(text):
            stages.add("lower_secondary")
        if UPPER_SECONDARY_RE.search(text):
            stages.add("upper_secondary")
        if (
            not stages.intersection({"lower_secondary", "upper_secondary"})
            and SECONDARY_RE.search(text)
        ):
            stages.add("secondary")

        if stages:
            ordered = [stage for stage in STAGE_ORDER if stage in stages]
            return " | ".join(ordered), "level"

        return "unknown", "unknown"

    def grade_book(self, book):
        grade, source = self.extract_grade(book)
        record = dict(book)
        record["grade"] = grade
        return record, source

    def extract(self):
        started = time.perf_counter()
        fields = []
        seen_fields = set()
        stats = {
            "input": {"file": relative_path(self.input_file)},
            "output": {"file": relative_path(self.output_file)},
            "fields": fields,
            "before": {
                "records": 0,
                "invalid_records": 0,
                "grade_missing": 0,
                "grade_counts": {},
            },
            "after": {
                "records": 0,
                "grade_missing": 0,
                "grade_counts": {},
                "source_counts": {},
                "coverage_percent": 0.0,
            },
            "changes": {
                "records_dropped": 0,
                "grades_extracted": 0,
                "unknown_remaining": 0,
                "invalid_records_skipped": 0,
            },
            "status": "failed",
            "error": None,
            "duration_seconds": None,
        }

        try:
            self.log.phase_start("start grade extraction")
            self.log.step("load", f"read {relative_path(self.input_file)}")

            self.output_file.parent.mkdir(parents=True, exist_ok=True)

            with self.input_file.open(
                "r", encoding="utf-8"
            ) as source, self.output_file.open("w", encoding="utf-8") as target:
                self.log.step(
                    "extract",
                    "detect grades from title, tags, and subcategories",
                )

                for line in source:
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        book = json.loads(line)
                    except json.JSONDecodeError:
                        stats["before"]["invalid_records"] += 1
                        continue

                    if not isinstance(book, dict):
                        stats["before"]["invalid_records"] += 1
                        continue

                    stats["before"]["records"] += 1

                    existing_grade = self.normalize_text(book.get("grade"))
                    if existing_grade and existing_grade != "unknown":
                        stats["before"]["grade_counts"][existing_grade] = (
                            stats["before"]["grade_counts"].get(existing_grade, 0) + 1
                        )
                    else:
                        stats["before"]["grade_missing"] += 1

                    record, grade_source = self.grade_book(book)
                    target.write(json.dumps(record, ensure_ascii=False) + "\n")

                    for key in record:
                        if key not in seen_fields:
                            seen_fields.add(key)
                            fields.append(key)

                    stats["after"]["records"] += 1
                    grade = record["grade"]
                    stats["after"]["grade_counts"][grade] = (
                        stats["after"]["grade_counts"].get(grade, 0) + 1
                    )
                    stats["after"]["source_counts"][grade_source] = (
                        stats["after"]["source_counts"].get(grade_source, 0) + 1
                    )

                    if grade == "unknown":
                        stats["after"]["grade_missing"] += 1
                    else:
                        stats["changes"]["grades_extracted"] += 1

                    if (
                        self.progress_every
                        and stats["after"]["records"] % self.progress_every == 0
                    ):
                        self.log.progress(
                            f"processed {stats['after']['records']} records"
                        )

            stats["status"] = "success"
        except Exception as exc:
            stats["status"] = "partial" if stats["after"]["records"] else "failed"
            stats["error"] = str(exc)
            self.log.error(f"stopped: {exc}")
            raise
        finally:
            before = stats["before"]
            after = stats["after"]
            changes = stats["changes"]

            changes["records_dropped"] = max(
                0, before["records"] - after["records"]
            )
            changes["unknown_remaining"] = after["grade_missing"]
            changes["invalid_records_skipped"] = before["invalid_records"]

            if after["records"]:
                after["coverage_percent"] = round(
                    100 * (after["records"] - after["grade_missing"])
                    / after["records"],
                    2,
                )

            stats["duration_seconds"] = round(time.perf_counter() - started, 2)
            append_report("grade", stats)

            source_counts = Counter(after["source_counts"])
            self.log.step(
                "summary",
                f"{before['records']} -> {after['records']} records, "
                f"{stats['duration_seconds']}s -> {relative_path(self.output_file)}",
            )
            self.log.info(
                f"grades extracted {changes['grades_extracted']}; "
                f"unknown {changes['unknown_remaining']}; "
                f"coverage {after['coverage_percent']}%; "
                f"sources {dict(source_counts)}"
            )

            if stats["status"] == "success":
                self.log.success("grade extraction completed")
            elif stats["status"] == "partial":
                self.log.warning("grade extraction stopped early")
            else:
                self.log.error(f"grade extraction failed: {stats['error']}")

        return stats["after"]["records"]


if __name__ == "__main__":
    GradeExtractor().extract()
