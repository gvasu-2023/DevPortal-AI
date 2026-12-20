from pathlib import Path

import pytest

from app.generator import (
    DEFAULT_TEMPLATE_ID,
    REQUIRED_FILES,
    InvalidGenerationInputError,
    ProjectAlreadyExistsError,
    UnknownTemplateError,
    generate_project,
    validate_generated_project,
)


def test_generate_project_creates_exact_required_files(tmp_path: Path) -> None:
    result = generate_project(
        output_base=tmp_path,
        service_name="billing-api",
        owner="Platform Team",
        description="Handles billing workflows.",
        python_version="3.12",
    )

    project_dir = tmp_path / "billing-api"
    assert project_dir.is_dir()
    assert result.template_id == DEFAULT_TEMPLATE_ID
    assert result.service_name == "billing-api"
    assert result.owner == "Platform Team"
    assert result.description == "Handles billing workflows."
    assert result.python_version == "3.12"
    assert result.files == REQUIRED_FILES
    assert result.validation.valid is True

    actual_files = sorted(
        p.relative_to(project_dir).as_posix()
        for p in project_dir.rglob("*")
        if p.is_file()
    )
    assert actual_files == sorted(REQUIRED_FILES)


def test_generate_project_substitutes_parameters(tmp_path: Path) -> None:
    generate_project(
        output_base=tmp_path,
        service_name="order-service",
        owner="Commerce Team",
        description="Processes customer orders.",
        python_version="3.11",
    )

    project_dir = tmp_path / "order-service"
    readme = (project_dir / "README.md").read_text(encoding="utf-8")
    assert "# order-service" in readme
    assert "Commerce Team" in readme
    assert "Processes customer orders." in readme
    assert "3.11" in readme

    dockerfile = (project_dir / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.11-slim" in dockerfile

    ci = (project_dir / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert 'python-version: "3.11"' in ci

    app_main = (project_dir / "app/main.py").read_text(encoding="utf-8")
    assert 'SERVICE_NAME = "order-service"' in app_main
    assert '"/health"' in app_main

    test_health = (project_dir / "tests/test_health.py").read_text(encoding="utf-8")
    assert '"service": "order-service"' in test_health


def test_generate_project_is_byte_for_byte_deterministic(tmp_path: Path) -> None:
    base_a = tmp_path / "run_a"
    base_b = tmp_path / "run_b"

    generate_project(
        output_base=base_a,
        service_name="inventory-api",
        owner="Supply Team",
        description="Tracks inventory levels.",
        python_version="3.12",
    )
    generate_project(
        output_base=base_b,
        service_name="inventory-api",
        owner="Supply Team",
        description="Tracks inventory levels.",
        python_version="3.12",
    )

    for rel_path in REQUIRED_FILES:
        bytes_a = (base_a / "inventory-api" / rel_path).read_bytes()
        bytes_b = (base_b / "inventory-api" / rel_path).read_bytes()
        assert bytes_a == bytes_b, f"File {rel_path} is not deterministic."


def test_validate_generated_project_passes_on_valid_project(tmp_path: Path) -> None:
    generate_project(
        output_base=tmp_path,
        service_name="catalog-api",
        owner="Core Team",
    )

    report = validate_generated_project(
        tmp_path / "catalog-api",
        expected_service_name="catalog-api",
    )

    assert report.valid is True
    assert all(check.passed for check in report.checks)


def test_validate_generated_project_fails_when_file_missing(tmp_path: Path) -> None:
    generate_project(
        output_base=tmp_path,
        service_name="missing-file-svc",
        owner="Core Team",
    )
    (tmp_path / "missing-file-svc" / "Dockerfile").unlink()

    report = validate_generated_project(
        tmp_path / "missing-file-svc",
        expected_service_name="missing-file-svc",
    )

    assert report.valid is False
    checks_by_name = {check.name: check for check in report.checks}
    assert checks_by_name["required_files"].passed is False
    assert checks_by_name["dockerfile_directives"].passed is False


def test_validate_generated_project_detects_invalid_python_syntax(
    tmp_path: Path,
) -> None:
    generate_project(
        output_base=tmp_path,
        service_name="broken-syntax-svc",
        owner="Core Team",
    )
    (tmp_path / "broken-syntax-svc" / "app" / "main.py").write_text(
        "def broken(:\n    pass\n",
        encoding="utf-8",
    )

    report = validate_generated_project(
        tmp_path / "broken-syntax-svc",
        expected_service_name="broken-syntax-svc",
    )

    assert report.valid is False
    checks_by_name = {check.name: check for check in report.checks}
    assert checks_by_name["python_syntax"].passed is False


@pytest.mark.parametrize(
    "bad_slug",
    [
        "../escape",
        "..\\escape",
        "a/b",
        "a\\b",
        "MyService",
        "my_service",
        "my service",
        "ab",
        "-leading-hyphen",
        "trailing-hyphen-",
        "1starts-with-digit",
        "",
    ],
)
def test_generate_project_rejects_invalid_slugs_and_traversal(
    tmp_path: Path,
    bad_slug: str,
) -> None:
    with pytest.raises(InvalidGenerationInputError):
        generate_project(
            output_base=tmp_path,
            service_name=bad_slug,
            owner="Platform Team",
        )


@pytest.mark.parametrize("reserved_name", ["con", "prn", "aux", "nul", "com1", "lpt1"])
def test_generate_project_rejects_windows_reserved_names(
    tmp_path: Path,
    reserved_name: str,
) -> None:
    with pytest.raises(InvalidGenerationInputError):
        generate_project(
            output_base=tmp_path,
            service_name=reserved_name,
            owner="Platform Team",
        )


def test_generate_project_rejects_unsupported_python_version(tmp_path: Path) -> None:
    with pytest.raises(InvalidGenerationInputError):
        generate_project(
            output_base=tmp_path,
            service_name="version-test-svc",
            owner="Platform Team",
            python_version="3.8",
        )


def test_generate_project_rejects_unknown_template(tmp_path: Path) -> None:
    with pytest.raises(UnknownTemplateError):
        generate_project(
            output_base=tmp_path,
            service_name="unknown-tpl-svc",
            owner="Platform Team",
            template_id="nonexistent-template",
        )


def test_generate_project_refuses_to_overwrite_existing_directory(
    tmp_path: Path,
) -> None:
    existing_dir = tmp_path / "existing-svc"
    existing_dir.mkdir()
    sentinel = existing_dir / "keep.txt"
    sentinel.write_text("do not delete", encoding="utf-8")

    with pytest.raises(ProjectAlreadyExistsError):
        generate_project(
            output_base=tmp_path,
            service_name="existing-svc",
            owner="Platform Team",
        )

    assert sentinel.read_text(encoding="utf-8") == "do not delete"
