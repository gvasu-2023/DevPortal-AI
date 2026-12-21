from pathlib import Path

from app.generator import generate_project
from app.scorecard import DISCLAIMER, evaluate_project, list_scorecard_checks


def _generate(tmp_path: Path, service_name: str = "payments-api") -> Path:
    generate_project(
        output_base=tmp_path,
        service_name=service_name,
        owner="Payments Team",
        description="Manages payment intents.",
        python_version="3.12",
    )
    return tmp_path / service_name


def _check(project_dir: Path, check_id: str):
    result = evaluate_project(project_dir)
    return next(item for item in result.checks if item.check_id == check_id)


def test_list_scorecard_checks_returns_six_deterministic_checks() -> None:
    checks = list_scorecard_checks()

    assert [item.check_id for item in checks] == [
        "readme_present",
        "tests_present",
        "dockerfile_present",
        "ci_workflow_present",
        "dependency_manifest_present",
        "basic_secret_hygiene",
    ]


def test_generated_project_passes_all_six_checks(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    result = evaluate_project(project_dir)

    assert result.project_name == "payments-api"
    assert result.total_count == 6
    assert result.passed_count == 6
    assert result.all_passed is True
    assert result.disclaimer == DISCLAIMER
    assert all(check.passed for check in result.checks)


def test_readme_fails_when_missing_empty_or_missing_section(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    readme = project_dir / "README.md"

    readme.unlink()
    missing = _check(project_dir, "readme_present")
    assert missing.passed is False
    assert missing.reason == "README.md is missing."

    readme.write_text("   \n", encoding="utf-8", newline="\n")
    empty = _check(project_dir, "readme_present")
    assert empty.passed is False
    assert empty.reason == "README.md is empty."

    readme.write_text("# payments-api\n\n## Setup\n## Testing\n## API Endpoints\n", encoding="utf-8")
    incomplete = _check(project_dir, "readme_present")
    assert incomplete.passed is False
    assert "## Docker" in incomplete.reason


def test_tests_fail_when_missing_empty_or_invalid(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    tests_dir = project_dir / "tests"
    test_file = tests_dir / "test_health.py"

    test_file.unlink()
    tests_dir.rmdir()
    missing = _check(project_dir, "tests_present")
    assert missing.passed is False
    assert "missing" in missing.reason

    tests_dir.mkdir()
    empty = _check(project_dir, "tests_present")
    assert empty.passed is False
    assert "does not contain" in empty.reason

    (tests_dir / "test_health.py").write_text("def helper() -> None:\n    return None\n", encoding="utf-8")
    no_test = _check(project_dir, "tests_present")
    assert no_test.passed is False
    assert "do not define" in no_test.reason

    (tests_dir / "test_health.py").write_text("def test_broken(\n", encoding="utf-8")
    syntax = _check(project_dir, "tests_present")
    assert syntax.passed is False
    assert "syntax error" in syntax.reason
    assert "tests/test_health.py" in syntax.reason


def test_tests_pass_for_async_test_function(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    (project_dir / "tests" / "test_async.py").write_text(
        "async def test_ready() -> None:\n    assert True\n",
        encoding="utf-8",
    )

    result = _check(project_dir, "tests_present")

    assert result.passed is True


def test_dockerfile_fails_when_missing_empty_or_without_from(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    dockerfile = project_dir / "Dockerfile"

    dockerfile.unlink()
    missing = _check(project_dir, "dockerfile_present")
    assert missing.passed is False
    assert missing.reason == "Dockerfile is missing."

    dockerfile.write_text("\n", encoding="utf-8")
    empty = _check(project_dir, "dockerfile_present")
    assert empty.passed is False
    assert empty.reason == "Dockerfile is empty."

    dockerfile.write_text("WORKDIR /app\n", encoding="utf-8")
    no_from = _check(project_dir, "dockerfile_present")
    assert no_from.passed is False
    assert "FROM" in no_from.reason


def test_ci_workflow_fails_when_missing_or_incomplete(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    workflow = project_dir / ".github" / "workflows" / "ci.yml"
    workflows_dir = workflow.parent

    workflow.unlink()
    workflows_dir.rmdir()
    (project_dir / ".github").rmdir()
    missing = _check(project_dir, "ci_workflow_present")
    assert missing.passed is False
    assert "missing" in missing.reason

    workflows_dir.mkdir(parents=True)
    workflow.write_text("name: CI\non:\n  push:\n", encoding="utf-8")
    incomplete = _check(project_dir, "ci_workflow_present")
    assert incomplete.passed is False
    assert "jobs:" in incomplete.reason

def test_ci_workflow_rejects_markers_only_in_comments(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    workflow = project_dir / ".github" / "workflows" / "ci.yml"

    workflow.write_text(
        "# on: push\n"
        "# jobs: build\n"
        "name: Invalid CI workflow\n",
        encoding="utf-8",
    )

    result = _check(project_dir, "ci_workflow_present")

    assert result.passed is False

def test_dependency_manifest_fails_when_missing_empty_or_unpinned(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    requirements = project_dir / "requirements.txt"

    requirements.unlink()
    missing = _check(project_dir, "dependency_manifest_present")
    assert missing.passed is False
    assert missing.reason == "requirements.txt is missing."

    requirements.write_text("# comment only\n\n", encoding="utf-8")
    empty = _check(project_dir, "dependency_manifest_present")
    assert empty.passed is False
    assert "no dependency entries" in empty.reason

    requirements.write_text("fastapi\n", encoding="utf-8")
    unpinned = _check(project_dir, "dependency_manifest_present")
    assert unpinned.passed is False
    assert "fastapi" in unpinned.reason

def test_dependency_manifest_rejects_malformed_pins(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    requirements = project_dir / "requirements.txt"

    requirements.write_text(
        "fastapi==\n",
        encoding="utf-8",
    )

    result = _check(project_dir, "dependency_manifest_present")

    assert result.passed is False
    assert "fastapi==" in result.reason

def test_secret_hygiene_ignores_gitignored_env_and_placeholders(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    (project_dir / ".env").write_text(
        "AWS_KEY=AKIAIOSFODNN7EXAMPLE\n",
        encoding="utf-8",
    )
    (project_dir / "app" / "settings.py").write_text(
        'password = "changeme"\napi_key = "<your_api_key>"\nsecret = ""\n',
        encoding="utf-8",
    )

    result = _check(project_dir, "basic_secret_hygiene")

    assert result.passed is True
    assert "AKIAIOSFODNN7EXAMPLE" not in result.reason


def test_secret_hygiene_reports_location_without_secret_value(tmp_path: Path) -> None:
    project_dir = _generate(tmp_path)
    secret_file = project_dir / "app" / "config.py"
    aws_key = "AKIAIOSFODNN7EXAMPLE"
    github_token = "ghp_" + ("a" * 20)
    private_key = "-----BEGIN RSA PRIVATE KEY-----"
    password = "real-secret-value"
    secret_file.write_text(
        "\n".join(
            [
                f"token = '{aws_key}'",
                f"gh = '{github_token}'",
                private_key,
                f'password = "{password}"',
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    result = _check(project_dir, "basic_secret_hygiene")

    assert result.passed is False
    assert "aws_access_key_id at app/config.py:1" in result.reason
    assert "github_token at app/config.py:2" in result.reason
    assert "private_key at app/config.py:3" in result.reason
    assert "hardcoded_secret at app/config.py:4" in result.reason
    assert aws_key not in result.reason
    assert github_token not in result.reason
    assert private_key not in result.reason
    assert password not in result.reason


def test_secret_hygiene_respects_gitignore_pattern_directory_depth(
    tmp_path: Path,
) -> None:
    project_dir = _generate(tmp_path)

    config_dir = project_dir / "config"
    nested_dir = config_dir / "nested"
    nested_dir.mkdir(parents=True)

    (project_dir / ".gitignore").write_text(
        "config/*.yaml\n",
        encoding="utf-8",
    )

    # This file should be ignored by the root-level pattern.
    (config_dir / "local.yaml").write_text(
        'api_key = "example-placeholder"\n',
        encoding="utf-8",
    )

    # A pattern containing one directory level should not ignore
    # a YAML file inside a deeper nested directory.
    (nested_dir / "settings.yaml").write_text(
        'api_key = "actual-test-secret-value"\n',
        encoding="utf-8",
    )

    result = _check(project_dir, "basic_secret_hygiene")

    assert result.passed is False
    assert "config/nested/settings.yaml:1" in result.reason
    assert "actual-test-secret-value" not in result.reason


def test_secret_hygiene_reports_oversized_files_as_incomplete(
    tmp_path: Path,
) -> None:
    project_dir = _generate(tmp_path)

    oversized_file = project_dir / "large-config.txt"
    oversized_file.write_text(
        "A" * (1_048_576 + 1),
        encoding="utf-8",
    )

    result = _check(project_dir, "basic_secret_hygiene")

    assert result.passed is False
    assert "scan incomplete" in result.reason.lower()
    assert "large-config.txt" in result.reason

def test_dockerfile_rejects_from_instruction_inside_comment(
    tmp_path: Path,
) -> None:
    project_dir = _generate(tmp_path)
    dockerfile = project_dir / "Dockerfile"

    dockerfile.write_text(
        "# FROM python:3.12\n"
        "WORKDIR /app\n",
        encoding="utf-8",
    )

    result = _check(project_dir, "dockerfile_present")

    assert result.passed is False
    assert "FROM" in result.reason


def test_tests_reject_nested_test_function_inside_helper(
    tmp_path: Path,
) -> None:
    project_dir = _generate(tmp_path)
    test_file = project_dir / "tests" / "test_health.py"

    test_file.write_text(
        "def helper():\n"
        "    def test_fake():\n"
        "        assert True\n",
        encoding="utf-8",
    )

    result = _check(project_dir, "tests_present")

    assert result.passed is False
    assert "do not define" in result.reason