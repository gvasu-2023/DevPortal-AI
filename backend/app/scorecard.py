"""Deterministic engineering scorecard for generated project directories."""

import ast
from dataclasses import dataclass
import fnmatch
import os
from pathlib import Path
import re


DISCLAIMER = (
    "Automated baseline checks only; not a comprehensive security audit."
)

REQUIRED_README_SECTIONS: tuple[str, ...] = (
    "## Setup",
    "## Testing",
    "## API Endpoints",
    "## Docker",
)

_ALWAYS_SKIP_DIR_NAMES: frozenset[str] = frozenset(
    {".venv", "venv", "__pycache__", ".git", ".pytest_cache"}
)
_MAX_SCAN_BYTES = 1_048_576

_TEST_FUNCTION = re.compile(r"^test_[A-Za-z0-9_]*$")
_PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
_AWS_ACCESS_KEY = re.compile(r"\bAKIA[0-9A-Z]{16}\b")
_GITHUB_TOKEN = re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)(?<![A-Za-z0-9_])(api_key|secret|password|access_token)"
    r"(?![A-Za-z0-9_])\s*=\s*(?P<quote>['\"])(?P<value>[^'\"\n]*)(?P=quote)"
)


@dataclass(frozen=True)
class ScorecardCheckInfo:
    """Metadata describing one deterministic scorecard check."""

    check_id: str
    name: str
    description: str


@dataclass(frozen=True)
class ScorecardCheckResult:
    """Pass/fail outcome and explanation for one scorecard check."""

    check_id: str
    name: str
    passed: bool
    reason: str


@dataclass(frozen=True)
class ScorecardResult:
    """Aggregate scorecard outcome for one project directory."""

    project_name: str
    passed_count: int
    total_count: int
    all_passed: bool
    checks: tuple[ScorecardCheckResult, ...]
    disclaimer: str


_CHECK_CATALOG: tuple[ScorecardCheckInfo, ...] = (
    ScorecardCheckInfo(
        check_id="readme_present",
        name="README Documentation",
        description=(
            "README.md exists, is non-empty, and includes the required sections."
        ),
    ),
    ScorecardCheckInfo(
        check_id="tests_present",
        name="Automated Tests",
        description=(
            "tests/ contains at least one Python test module that parses and "
            "defines a test function."
        ),
    ),
    ScorecardCheckInfo(
        check_id="dockerfile_present",
        name="Dockerfile Configuration",
        description="Dockerfile exists, is non-empty, and contains a FROM instruction.",
    ),
    ScorecardCheckInfo(
        check_id="ci_workflow_present",
        name="CI Workflow",
        description=(
            ".github/workflows/ contains a non-empty workflow file with on: and jobs:."
        ),
    ),
    ScorecardCheckInfo(
        check_id="dependency_manifest_present",
        name="Dependency Manifest",
        description=(
            "requirements.txt exists and lists one or more dependencies pinned with ==."
        ),
    ),
    ScorecardCheckInfo(
        check_id="basic_secret_hygiene",
        name="Basic Secret Hygiene",
        description=(
            "A non-destructive text scan finds no high-confidence secret patterns. "
            "This is not a security audit."
        ),
    ),
)


def list_scorecard_checks() -> list[ScorecardCheckInfo]:
    """Return metadata for the deterministic scorecard checks."""
    return list(_CHECK_CATALOG)


def evaluate_project(
    project_dir: Path,
    project_name: str | None = None,
) -> ScorecardResult:
    """Run every scorecard check against a project directory."""
    checks = (
        _check_readme(project_dir),
        _check_tests(project_dir),
        _check_dockerfile(project_dir),
        _check_ci_workflow(project_dir),
        _check_dependency_manifest(project_dir),
        _check_secret_hygiene(project_dir),
    )
    passed_count = sum(1 for check in checks if check.passed)
    return ScorecardResult(
        project_name=project_name if project_name is not None else project_dir.name,
        passed_count=passed_count,
        total_count=len(checks),
        all_passed=passed_count == len(checks),
        checks=checks,
        disclaimer=DISCLAIMER,
    )


def _result(
    check_id: str,
    *,
    passed: bool,
    reason: str,
) -> ScorecardCheckResult:
    info = next(item for item in _CHECK_CATALOG if item.check_id == check_id)
    return ScorecardCheckResult(
        check_id=info.check_id,
        name=info.name,
        passed=passed,
        reason=reason,
    )


def _check_readme(project_dir: Path) -> ScorecardCheckResult:
    readme_path = project_dir / "README.md"
    if not readme_path.is_file() or readme_path.is_symlink():
        return _result(
            "readme_present",
            passed=False,
            reason="README.md is missing.",
        )

    try:
        text = readme_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return _result(
            "readme_present",
            passed=False,
            reason="README.md could not be read as text.",
        )

    if not text.strip():
        return _result(
            "readme_present",
            passed=False,
            reason="README.md is empty.",
        )

    missing = [heading for heading in REQUIRED_README_SECTIONS if heading not in text]
    if missing:
        return _result(
            "readme_present",
            passed=False,
            reason="README.md is missing required sections: " + ", ".join(missing) + ".",
        )

    return _result(
        "readme_present",
        passed=True,
        reason="README.md exists and contains the required sections.",
    )


def _check_tests(project_dir: Path) -> ScorecardCheckResult:
    tests_dir = project_dir / "tests"
    if not tests_dir.is_dir() or tests_dir.is_symlink():
        return _result(
            "tests_present",
            passed=False,
            reason="tests/ directory is missing.",
        )

    candidates = sorted(
        path
        for path in tests_dir.rglob("*.py")
        if path.is_file()
        and not path.is_symlink()
        and (path.name.startswith("test_") or path.name.endswith("_test.py"))
        and not any(part in _ALWAYS_SKIP_DIR_NAMES for part in path.relative_to(tests_dir).parts)
    )
    if not candidates:
        return _result(
            "tests_present",
            passed=False,
            reason="tests/ does not contain a test_*.py or *_test.py file.",
        )

    syntax_errors: list[str] = []
    test_function_count = 0
    for path in candidates:
        relative = path.relative_to(project_dir).as_posix()
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=relative)
        except (OSError, SyntaxError, UnicodeDecodeError):
            syntax_errors.append(relative)
            continue
        # Count only functions pytest can collect by its default conventions:
        # module-level test functions and test methods in Test* classes.
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if _TEST_FUNCTION.fullmatch(node.name):
                    test_function_count += 1
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                for class_node in node.body:
                    if (
                        isinstance(
                            class_node,
                            (ast.FunctionDef, ast.AsyncFunctionDef),
                        )
                        and _TEST_FUNCTION.fullmatch(class_node.name)
                    ):
                        test_function_count += 1

    if syntax_errors:
        return _result(
            "tests_present",
            passed=False,
            reason="Test file has a syntax error: " + ", ".join(syntax_errors) + ".",
        )
    if test_function_count == 0:
        return _result(
            "tests_present",
            passed=False,
            reason="Test files do not define a test_* function.",
        )

    file_word = "file" if len(candidates) == 1 else "files"
    return _result(
        "tests_present",
        passed=True,
        reason=(
            f"Found {len(candidates)} test {file_word} defining "
            f"{test_function_count} test function(s)."
        ),
    )


def _check_dockerfile(project_dir: Path) -> ScorecardCheckResult:
    dockerfile = project_dir / "Dockerfile"
    if not dockerfile.is_file() or dockerfile.is_symlink():
        return _result(
            "dockerfile_present",
            passed=False,
            reason="Dockerfile is missing.",
        )

    try:
        text = dockerfile.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return _result(
            "dockerfile_present",
            passed=False,
            reason="Dockerfile could not be read as text.",
        )

    if not text.strip():
        return _result(
            "dockerfile_present",
            passed=False,
            reason="Dockerfile is empty.",
        )
    has_from_instruction = any(
        re.match(r"^\s*FROM\s+\S+", line, re.IGNORECASE) is not None
        for line in text.splitlines()
        if not line.lstrip().startswith("#")
    )
    if not has_from_instruction:
        return _result(
            "dockerfile_present",
            passed=False,
            reason="Dockerfile does not contain an active FROM instruction.",
        )

    return _result(
        "dockerfile_present",
        passed=True,
        reason="Dockerfile exists and contains a FROM instruction.",
    )


def _check_ci_workflow(project_dir: Path) -> ScorecardCheckResult:
    workflows_dir = project_dir / ".github" / "workflows"
    if not workflows_dir.is_dir() or workflows_dir.is_symlink():
        return _result(
            "ci_workflow_present",
            passed=False,
            reason=".github/workflows/ directory is missing.",
        )

    workflow_files = sorted(
        path
        for path in workflows_dir.iterdir()
        if path.is_file()
        and not path.is_symlink()
        and path.suffix.lower() in {".yml", ".yaml"}
    )
    if not workflow_files:
        return _result(
            "ci_workflow_present",
            passed=False,
            reason=".github/workflows/ does not contain a workflow YAML file.",
        )

    inspected: list[str] = []
    for path in workflow_files:
        relative = path.relative_to(project_dir).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return _result(
                "ci_workflow_present",
                passed=False,
                reason=f"CI workflow {relative} could not be read as text.",
            )
        if not text.strip():
            continue
        active_lines = [
            line
            for line in text.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]



        has_on = any(
            re.match(r"^on\s*:", line) is not None
            for line in active_lines
        )
        has_jobs = any(
            re.match(r"^jobs\s*:", line) is not None
            for line in active_lines
        )

        missing = []
        if not has_on:
            missing.append("on:")
        if not has_jobs:
            missing.append("jobs:")

        if missing:
            return _result(
                "ci_workflow_present",
                passed=False,
                reason=(
                    f"CI workflow {relative} is missing markers: "
                    + ", ".join(missing)
                    + "."
                ),
            )

        inspected.append(relative)

    if not inspected:
        return _result(
            "ci_workflow_present",
            passed=False,
            reason=".github/workflows/ does not contain a non-empty workflow YAML file.",
        )

    return _result(
        "ci_workflow_present",
        passed=True,
        reason=(
            "CI workflow "
            + ", ".join(inspected)
            + " contains on: and jobs:."
        ),
    )


def _dependency_entries(text: str) -> list[str]:
    entries: list[str] = []
    for line in text.splitlines():
        stripped = line.split("#", 1)[0].strip()
        if stripped:
            entries.append(stripped)
    return entries


def _check_dependency_manifest(project_dir: Path) -> ScorecardCheckResult:
    requirements = project_dir / "requirements.txt"
    if not requirements.is_file() or requirements.is_symlink():
        return _result(
            "dependency_manifest_present",
            passed=False,
            reason="requirements.txt is missing.",
        )

    try:
        text = requirements.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return _result(
            "dependency_manifest_present",
            passed=False,
            reason="requirements.txt could not be read as text.",
        )

    entries = _dependency_entries(text)
    if not entries:
        return _result(
            "dependency_manifest_present",
            passed=False,
            reason="requirements.txt has no dependency entries.",
        )

    invalid_entries = [
        entry
        for entry in entries
        if re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]*==[A-Za-z0-9][A-Za-z0-9.!+_-]*",
            entry,
        ) is None
    ]

    if invalid_entries:
        return _result(
            "dependency_manifest_present",
            passed=False,
            reason=(
                "requirements.txt has unpinned or malformed entries: "
                + ", ".join(invalid_entries)
                + "."
            ),
        )

    entry_word = "entry" if len(entries) == 1 else "entries"
    return _result(
        "dependency_manifest_present",
        passed=True,
        reason=f"requirements.txt contains {len(entries)} pinned dependency {entry_word}.",
    )



def _parse_gitignore(gitignore_path: Path) -> list[tuple[bool, bool, str]]:
    if not gitignore_path.is_file() or gitignore_path.is_symlink():
        return []
    try:
        lines = gitignore_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []

    rules: list[tuple[bool, bool, str]] = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        if negated:
            line = line[1:].strip()
        if not line:
            continue
        directory_only = line.endswith("/")
        pattern = line.strip("/")
        if pattern:
            rules.append((negated, directory_only, pattern))
    return rules



def _pattern_matches(
    rel_posix: str,
    *,
    is_dir: bool,
    directory_only: bool,
    pattern: str,
) -> bool:
    if directory_only and not is_dir:
        return False

    if "/" in pattern:
        pattern_parts = pattern.split("/")
        path_parts = rel_posix.split("/")

        if len(pattern_parts) != len(path_parts):
            return False

        return all(
            fnmatch.fnmatchcase(path_part, pattern_part)
            for path_part, pattern_part in zip(path_parts, pattern_parts)
        )

    file_or_dir_name = rel_posix.rsplit("/", 1)[-1]
    return fnmatch.fnmatchcase(file_or_dir_name, pattern)



def _is_gitignored(
    rel_posix: str,
    *,
    is_dir: bool,
    rules: list[tuple[bool, bool, str]],
) -> bool:
    ignored = False
    targets = [(rel_posix, is_dir)]
    if not is_dir and "/" in rel_posix:
        parts = rel_posix.split("/")
        for index in range(1, len(parts)):
            targets.append(("/".join(parts[:index]), True))

    for negated, directory_only, pattern in rules:
        for target, target_is_dir in targets:
            if _pattern_matches(
                target,
                is_dir=target_is_dir,
                directory_only=directory_only,
                pattern=pattern,
            ):
                ignored = not negated
    return ignored


def _iter_hygiene_files(project_dir: Path) -> list[Path]:
    rules = _parse_gitignore(project_dir / ".gitignore")
    selected: list[Path] = []
    if not project_dir.is_dir():
        return selected

    for root, dir_names, file_names in os.walk(project_dir, followlinks=False):
        root_path = Path(root)
        kept_dirs: list[str] = []
        for dir_name in dir_names:
            dir_path = root_path / dir_name
            if dir_path.is_symlink() or dir_name in _ALWAYS_SKIP_DIR_NAMES:
                continue
            relative = dir_path.relative_to(project_dir).as_posix()
            if _is_gitignored(relative, is_dir=True, rules=rules):
                continue
            kept_dirs.append(dir_name)
        dir_names[:] = kept_dirs

        for file_name in file_names:
            file_path = root_path / file_name
            if file_path.is_symlink() or not file_path.is_file():
                continue
            relative = file_path.relative_to(project_dir).as_posix()
            if any(part in _ALWAYS_SKIP_DIR_NAMES for part in Path(relative).parts):
                continue
            if _is_gitignored(relative, is_dir=False, rules=rules):
                continue
            selected.append(file_path)

    return sorted(selected)


def _is_placeholder_secret(value: str) -> bool:
    stripped = value.strip()
    if not stripped:
        return True
    lowered = stripped.lower()
    if "example" in lowered or "changeme" in lowered or "your_" in lowered:
        return True
    return stripped.startswith("<") and stripped.endswith(">")


def _scan_text_for_secrets(relative: str, text: str) -> list[str]:
    findings: list[str] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if _PRIVATE_KEY.search(line):
            findings.append(
                f"private_key at {relative}:{line_number}"
            )
        if _AWS_ACCESS_KEY.search(line):
            findings.append(
                f"aws_access_key_id at {relative}:{line_number}"
            )
        if _GITHUB_TOKEN.search(line):
            findings.append(
                f"github_token at {relative}:{line_number}"
            )
        for match in _SECRET_ASSIGNMENT.finditer(line):
            if _is_placeholder_secret(match.group("value")):
                continue
            findings.append(
                f"hardcoded_secret at {relative}:{line_number}"
            )
    return findings

def _check_secret_hygiene(project_dir: Path) -> ScorecardCheckResult:
    findings: list[str] = []
    incomplete_files: list[str] = []

    for file_path in _iter_hygiene_files(project_dir):
        relative = file_path.relative_to(project_dir).as_posix()

        try:
            size = file_path.stat().st_size
        except OSError:
            incomplete_files.append(relative)
            continue

        if size > _MAX_SCAN_BYTES:
            incomplete_files.append(relative)
            continue

        try:
            data = file_path.read_bytes()
        except OSError:
            incomplete_files.append(relative)
            continue

        # Binary files are intentionally excluded from text-based scanning.
        if b"\x00" in data:
            continue

        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue

        findings.extend(_scan_text_for_secrets(relative, text))

    if findings:
        return _result(
            "basic_secret_hygiene",
            passed=False,
            reason=(
                "High-confidence secret pattern matched: "
                + "; ".join(findings)
                + ". Matched values are not shown."
            ),
        )

    if incomplete_files:
        return _result(
            "basic_secret_hygiene",
            passed=False,
            reason=(
                "Secret scan incomplete; could not inspect: "
                + ", ".join(incomplete_files)
                + "."
            ),
        )

    return _result(
        "basic_secret_hygiene",
        passed=True,
        reason="No high-confidence secret patterns found.",
    )