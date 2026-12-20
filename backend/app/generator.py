import ast
from dataclasses import dataclass
from pathlib import Path
import re
import shutil
from string import Template


DEFAULT_TEMPLATE_ID = "fastapi-service"
ALLOWED_PYTHON_VERSIONS: tuple[str, ...] = ("3.11", "3.12")
SERVICE_SLUG_PATTERN = re.compile(r"^[a-z][a-z0-9-]{1,48}[a-z0-9]$")

WINDOWS_RESERVED_NAMES: frozenset[str] = frozenset(
    {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
)

REQUIRED_FILES: tuple[str, ...] = (
    "README.md",
    "requirements.txt",
    "Dockerfile",
    ".gitignore",
    ".github/workflows/ci.yml",
    "app/__init__.py",
    "app/main.py",
    "tests/test_health.py",
)

REQUIRED_PINNED_DEPENDENCIES: tuple[str, ...] = (
    "fastapi==0.115.6",
    "uvicorn==0.34.0",
    "httpx==0.28.1",
    "pytest==8.3.4",
)

REQUIRED_README_HEADINGS: tuple[str, ...] = (
    "## Setup",
    "## Testing",
    "## API Endpoints",
    "## Docker",
)

REQUIRED_DOCKERFILE_DIRECTIVES: tuple[str, ...] = (
    "FROM ",
    "WORKDIR ",
    "COPY ",
    "CMD ",
)

REQUIRED_CI_MARKERS: tuple[str, ...] = (
    "name:",
    "on:",
    "jobs:",
    "pytest",
)


class GeneratorError(Exception):
    """Base error raised by the golden-path generator."""


class UnknownTemplateError(GeneratorError):
    """Raised when a requested template ID is not registered."""


class InvalidGenerationInputError(GeneratorError):
    """Raised when generator inputs fail safety or format validation."""


class ProjectAlreadyExistsError(GeneratorError):
    """Raised when the target output directory already exists."""


class ValidationFailedError(GeneratorError):
    """Raised when a generated project fails post-generation validation."""

    def __init__(self, message: str, report: "ValidationReport") -> None:
        super().__init__(message)
        self.report = report


@dataclass(frozen=True)
class TemplateInfo:
    """Metadata describing a registered golden-path template."""

    template_id: str
    name: str
    description: str
    allowed_python_versions: tuple[str, ...]
    generated_files: tuple[str, ...]


@dataclass(frozen=True)
class ValidationCheck:
    """Result of one validation check on a generated project."""

    name: str
    passed: bool
    message: str


@dataclass(frozen=True)
class ValidationReport:
    """Structured validation outcome for a generated project."""

    valid: bool
    checks: tuple[ValidationCheck, ...]


@dataclass(frozen=True)
class GenerationResult:
    """Outcome of a successful golden-path project generation."""

    template_id: str
    service_name: str
    owner: str
    description: str
    python_version: str
    output_path: str
    files: tuple[str, ...]
    validation: ValidationReport


README_TEMPLATE = Template(
    """# ${service_name}

${description}

- **Owner:** ${owner}
- **Template:** `${template_id}`
- **Python Version:** `${python_version}`

## Setup

Create and activate a virtual environment, then install pinned dependencies:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
```

Start the development server:

```powershell
python -m uvicorn app.main:app --reload
```

## Testing

Run the automated test suite:

```powershell
python -m pytest -v
```

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Returns service health status |

## Docker

Docker is optional for local development and testing. To build and run the container image:

```powershell
docker build -t ${service_name}:latest .
docker run --rm -p 8000:8000 ${service_name}:latest
```
"""
)

REQUIREMENTS_TEMPLATE = Template(
    """fastapi==0.115.6
uvicorn==0.34.0
httpx==0.28.1
pytest==8.3.4
"""
)

DOCKERFILE_TEMPLATE = Template(
    """FROM python:${python_version}-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
"""
)

GITIGNORE_TEMPLATE = Template(
    """# Python
__pycache__/
*.py[cod]
*.pyd
.venv/
venv/
.pytest_cache/
.env
.env.*
!.env.example
"""
)

CI_WORKFLOW_TEMPLATE = Template(
    """name: CI

on:
  push:
    branches: ["main"]
  pull_request:
    branches: ["main"]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python ${python_version}
        uses: actions/setup-python@v5
        with:
          python-version: "${python_version}"

      - name: Install dependencies
        run: python -m pip install -r requirements.txt

      - name: Run tests
        run: python -m pytest -v
"""
)

APP_INIT_TEMPLATE = Template(
    '''"""${service_name} application package."""
'''
)

APP_MAIN_TEMPLATE = Template(
    '''from fastapi import FastAPI


SERVICE_NAME = "${service_name}"

app = FastAPI(
    title=SERVICE_NAME,
    version="0.1.0",
)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Return service health status."""
    return {
        "status": "ok",
        "service": SERVICE_NAME,
    }
'''
)

TEST_HEALTH_TEMPLATE = Template(
    '''from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint_returns_200() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "${service_name}",
    }
'''
)

TEMPLATE_FILES: dict[str, Template] = {
    "README.md": README_TEMPLATE,
    "requirements.txt": REQUIREMENTS_TEMPLATE,
    "Dockerfile": DOCKERFILE_TEMPLATE,
    ".gitignore": GITIGNORE_TEMPLATE,
    ".github/workflows/ci.yml": CI_WORKFLOW_TEMPLATE,
    "app/__init__.py": APP_INIT_TEMPLATE,
    "app/main.py": APP_MAIN_TEMPLATE,
    "tests/test_health.py": TEST_HEALTH_TEMPLATE,
}

TEMPLATE_REGISTRY: dict[str, TemplateInfo] = {
    DEFAULT_TEMPLATE_ID: TemplateInfo(
        template_id=DEFAULT_TEMPLATE_ID,
        name="FastAPI Service",
        description=(
            "Deterministic FastAPI microservice template with a health endpoint, "
            "automated test, Dockerfile, pinned requirements, README, and GitHub "
            "Actions CI workflow."
        ),
        allowed_python_versions=ALLOWED_PYTHON_VERSIONS,
        generated_files=REQUIRED_FILES,
    ),
}


def list_templates() -> list[TemplateInfo]:
    """Return all registered golden-path templates."""
    return list(TEMPLATE_REGISTRY.values())


def get_template(template_id: str) -> TemplateInfo:
    """Return template metadata or raise UnknownTemplateError."""
    template = TEMPLATE_REGISTRY.get(template_id)
    if template is None:
        raise UnknownTemplateError(f"Template '{template_id}' not found.")
    return template


def validate_service_slug(service_name: str) -> str:
    """Validate that service_name is a safe lowercase slug."""
    if not isinstance(service_name, str):
        raise InvalidGenerationInputError("service_name must be a string.")

    cleaned = service_name.strip()
    if not SERVICE_SLUG_PATTERN.fullmatch(cleaned):
        raise InvalidGenerationInputError(
            "service_name must be 3-50 characters using lowercase letters, "
            "digits, and hyphens, starting with a letter and ending with a "
            "letter or digit."
        )

    if cleaned in WINDOWS_RESERVED_NAMES:
        raise InvalidGenerationInputError(
            f"service_name '{cleaned}' is a reserved Windows device name."
        )

    return cleaned


def validate_owner(owner: str) -> str:
    """Validate and normalize the service owner string."""
    if not isinstance(owner, str):
        raise InvalidGenerationInputError("owner must be a string.")

    cleaned = " ".join(owner.strip().splitlines()).strip()
    if not cleaned:
        raise InvalidGenerationInputError("owner cannot be empty.")

    if len(cleaned) > 120:
        raise InvalidGenerationInputError("owner must be at most 120 characters.")

    return cleaned


def validate_description(description: str, service_name: str) -> str:
    """Validate and normalize the optional service description."""
    if not isinstance(description, str):
        raise InvalidGenerationInputError("description must be a string.")

    cleaned = " ".join(description.strip().splitlines()).strip()
    if len(cleaned) > 300:
        raise InvalidGenerationInputError(
            "description must be at most 300 characters."
        )

    if not cleaned:
        return f"FastAPI service generated from the {DEFAULT_TEMPLATE_ID} golden-path template."

    return cleaned


def validate_python_version(python_version: str) -> str:
    """Validate python_version against the approved allowlist."""
    if not isinstance(python_version, str):
        raise InvalidGenerationInputError("python_version must be a string.")

    cleaned = python_version.strip()
    if cleaned not in ALLOWED_PYTHON_VERSIONS:
        allowed = ", ".join(ALLOWED_PYTHON_VERSIONS)
        raise InvalidGenerationInputError(
            f"Unsupported python_version '{cleaned}'. Allowed values: {allowed}."
        )

    return cleaned


def _resolve_safe_target_dir(output_base: Path, service_name: str) -> Path:
    """Resolve and verify target path stays strictly inside output_base."""
    if output_base.is_symlink():
        raise InvalidGenerationInputError(
            "Configured output base directory cannot be a symlink."
        )

    resolved_base = output_base.resolve()
    candidate = output_base / service_name

    if candidate.is_symlink():
        raise InvalidGenerationInputError(
            "Target project path cannot be a symlink."
        )

    resolved_candidate = candidate.resolve()

    try:
        relative = resolved_candidate.relative_to(resolved_base)
    except ValueError as exc:
        raise InvalidGenerationInputError(
            "Resolved target path escapes the configured output directory."
        ) from exc

    if relative.parts != (service_name,):
        raise InvalidGenerationInputError(
            "Resolved target path does not match the validated service name."
        )

    return resolved_candidate


def render_template_files(
    template_id: str,
    service_name: str,
    owner: str,
    description: str,
    python_version: str,
) -> dict[str, str]:
    """Deterministically render all files for a registered template."""
    get_template(template_id)
    context = {
        "template_id": template_id,
        "service_name": service_name,
        "owner": owner,
        "description": description,
        "python_version": python_version,
    }
    return {
        relative_path: TEMPLATE_FILES[relative_path].substitute(context)
        for relative_path in REQUIRED_FILES
    }


def validate_generated_project(
    project_dir: Path,
    expected_service_name: str | None = None,
) -> ValidationReport:
    """Validate a generated project directory without executing its code."""
    checks: list[ValidationCheck] = []

    missing_or_empty: list[str] = []
    for relative_path in REQUIRED_FILES:
        file_path = project_dir / relative_path
        if not file_path.is_file() or not file_path.read_text(encoding="utf-8").strip():
            missing_or_empty.append(relative_path)

    checks.append(
        ValidationCheck(
            name="required_files",
            passed=not missing_or_empty,
            message=(
                "All required files exist and are non-empty."
                if not missing_or_empty
                else f"Missing or empty files: {', '.join(missing_or_empty)}."
            ),
        )
    )

    syntax_errors: list[str] = []
    python_files = sorted(
        p for p in project_dir.rglob("*.py") if p.is_file() and not p.is_symlink()
    )
    for py_file in python_files:
        try:
            source = py_file.read_text(encoding="utf-8")
            ast.parse(source, filename=str(py_file.relative_to(project_dir)))
        except (OSError, SyntaxError, UnicodeDecodeError) as exc:
            syntax_errors.append(f"{py_file.relative_to(project_dir)}: {exc}")

    checks.append(
        ValidationCheck(
            name="python_syntax",
            passed=bool(python_files) and not syntax_errors,
            message=(
                f"All {len(python_files)} Python files parsed successfully."
                if python_files and not syntax_errors
                else (
                    "No Python files found."
                    if not python_files
                    else f"Python syntax errors: {'; '.join(syntax_errors)}."
                )
            ),
        )
    )

    readme_path = project_dir / "README.md"
    if readme_path.is_file():
        readme_text = readme_path.read_text(encoding="utf-8")
        expected_headings = list(REQUIRED_README_HEADINGS)
        if expected_service_name:
            expected_headings.insert(0, f"# {expected_service_name}")
        missing_headings = [h for h in expected_headings if h not in readme_text]
        checks.append(
            ValidationCheck(
                name="readme_sections",
                passed=not missing_headings,
                message=(
                    "README contains all required sections."
                    if not missing_headings
                    else f"README missing sections: {', '.join(missing_headings)}."
                ),
            )
        )
    else:
        checks.append(
            ValidationCheck(
                name="readme_sections",
                passed=False,
                message="README.md is missing.",
            )
        )

    dockerfile_path = project_dir / "Dockerfile"
    if dockerfile_path.is_file():
        dockerfile_text = dockerfile_path.read_text(encoding="utf-8")
        missing_directives = [
            d.strip() for d in REQUIRED_DOCKERFILE_DIRECTIVES if d not in dockerfile_text
        ]
        checks.append(
            ValidationCheck(
                name="dockerfile_directives",
                passed=not missing_directives,
                message=(
                    "Dockerfile contains all expected directives."
                    if not missing_directives
                    else f"Dockerfile missing directives: {', '.join(missing_directives)}."
                ),
            )
        )
    else:
        checks.append(
            ValidationCheck(
                name="dockerfile_directives",
                passed=False,
                message="Dockerfile is missing.",
            )
        )

    ci_path = project_dir / ".github/workflows/ci.yml"
    if ci_path.is_file():
        ci_text = ci_path.read_text(encoding="utf-8")
        missing_markers = [m for m in REQUIRED_CI_MARKERS if m not in ci_text]
        checks.append(
            ValidationCheck(
                name="ci_workflow",
                passed=not missing_markers,
                message=(
                    "CI workflow contains expected markers and pytest step."
                    if not missing_markers
                    else f"CI workflow missing markers: {', '.join(missing_markers)}."
                ),
            )
        )
    else:
        checks.append(
            ValidationCheck(
                name="ci_workflow",
                passed=False,
                message=".github/workflows/ci.yml is missing.",
            )
        )

    requirements_path = project_dir / "requirements.txt"
    if requirements_path.is_file():
        req_lines = {
            line.strip()
            for line in requirements_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        }
        missing_deps = [d for d in REQUIRED_PINNED_DEPENDENCIES if d not in req_lines]
        checks.append(
            ValidationCheck(
                name="requirements_pinned",
                passed=not missing_deps,
                message=(
                    "requirements.txt contains all expected pinned dependencies."
                    if not missing_deps
                    else f"requirements.txt missing pinned dependencies: {', '.join(missing_deps)}."
                ),
            )
        )
    else:
        checks.append(
            ValidationCheck(
                name="requirements_pinned",
                passed=False,
                message="requirements.txt is missing.",
            )
        )

    return ValidationReport(
        valid=all(check.passed for check in checks),
        checks=tuple(checks),
    )


def generate_project(
    output_base: Path,
    service_name: str,
    owner: str,
    template_id: str = DEFAULT_TEMPLATE_ID,
    description: str = "",
    python_version: str = "3.12",
) -> GenerationResult:
    """Generate and validate a deterministic golden-path project."""
    get_template(template_id)
    valid_slug = validate_service_slug(service_name)
    valid_owner = validate_owner(owner)
    valid_description = validate_description(description, valid_slug)
    valid_python_version = validate_python_version(python_version)

    target_dir = _resolve_safe_target_dir(output_base, valid_slug)
    rendered_files = render_template_files(
        template_id=template_id,
        service_name=valid_slug,
        owner=valid_owner,
        description=valid_description,
        python_version=valid_python_version,
    )

    output_base.mkdir(parents=True, exist_ok=True)
    if output_base.is_symlink():
        raise InvalidGenerationInputError(
            "Configured output base directory cannot be a symlink."
        )

    created_dir = False
    try:
        # Exclusive creation prevents race-condition overwrites.
        target_dir.mkdir(parents=False, exist_ok=False)
        created_dir = True
    except FileExistsError as exc:
        raise ProjectAlreadyExistsError(
            f"Project directory '{valid_slug}' already exists."
        ) from exc

    try:
        resolved_target = target_dir.resolve()
        for relative_path, content in rendered_files.items():
            file_path = (resolved_target / relative_path).resolve()
            file_path.relative_to(resolved_target)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with file_path.open("w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)

        report = validate_generated_project(
            resolved_target,
            expected_service_name=valid_slug,
        )
        if not report.valid:
            raise ValidationFailedError(
                "Generated project failed post-generation validation.",
                report=report,
            )
    except Exception:
        if created_dir and target_dir.exists() and not target_dir.is_symlink():
            shutil.rmtree(target_dir)
        raise

    return GenerationResult(
        template_id=template_id,
        service_name=valid_slug,
        owner=valid_owner,
        description=valid_description,
        python_version=valid_python_version,
        output_path=str(target_dir),
        files=tuple(rendered_files.keys()),
        validation=report,
    )
