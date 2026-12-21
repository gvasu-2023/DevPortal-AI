"""Engineering scorecard API."""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.generator import InvalidGenerationInputError, validate_service_slug
from app.routers.templates import get_output_base_dir
from app.scorecard import (
    ScorecardResult,
    evaluate_project,
    list_scorecard_checks,
)


router = APIRouter(
    prefix="/scorecards",
    tags=["Scorecards"],
)

OutputBaseDir = Annotated[Path, Depends(get_output_base_dir)]


class ProjectNotFoundError(Exception):
    """Raised when the requested generated project directory does not exist."""


class ScorecardCheckInfoResponse(BaseModel):
    """Metadata for one available scorecard check."""

    check_id: str
    name: str
    description: str


class EvaluateProjectRequest(BaseModel):
    """Request to score one generated project by service slug."""

    service_name: str = Field(min_length=1, max_length=50)


class ScorecardCheckResponse(BaseModel):
    """One scorecard check result."""

    check_id: str
    name: str
    passed: bool
    reason: str


class ScorecardResponse(BaseModel):
    """Scorecard result for a generated project."""

    project_name: str
    passed_count: int
    total_count: int
    all_passed: bool
    checks: list[ScorecardCheckResponse]
    disclaimer: str


def resolve_generated_project_dir(output_base: Path, service_name: str) -> Path:
    """Resolve a generated project directory inside the configured output base."""
    slug = validate_service_slug(service_name)
    if output_base.is_symlink():
        raise InvalidGenerationInputError(
            "Configured output base directory cannot be a symlink."
        )

    resolved_base = output_base.resolve()
    candidate = output_base / slug
    if candidate.is_symlink():
        raise InvalidGenerationInputError(
            "Target project path cannot be a symlink."
        )
    if not candidate.is_dir():
        raise ProjectNotFoundError(f"Project directory '{slug}' was not found.")

    resolved_candidate = candidate.resolve()
    try:
        relative = resolved_candidate.relative_to(resolved_base)
    except ValueError as exc:
        raise InvalidGenerationInputError(
            "Resolved target path escapes the configured output directory."
        ) from exc

    if relative.parts != (slug,):
        raise InvalidGenerationInputError(
            "Resolved target path does not match the validated service name."
        )

    return resolved_candidate


def _to_response(result: ScorecardResult) -> ScorecardResponse:
    return ScorecardResponse(
        project_name=result.project_name,
        passed_count=result.passed_count,
        total_count=result.total_count,
        all_passed=result.all_passed,
        checks=[
            ScorecardCheckResponse(
                check_id=check.check_id,
                name=check.name,
                passed=check.passed,
                reason=check.reason,
            )
            for check in result.checks
        ],
        disclaimer=result.disclaimer,
    )


@router.get(
    "/checks",
    response_model=list[ScorecardCheckInfoResponse],
    status_code=status.HTTP_200_OK,
)
def get_scorecard_checks() -> list[ScorecardCheckInfoResponse]:
    """List the deterministic engineering scorecard checks."""
    return [
        ScorecardCheckInfoResponse(
            check_id=item.check_id,
            name=item.name,
            description=item.description,
        )
        for item in list_scorecard_checks()
    ]


@router.post(
    "/evaluate",
    response_model=ScorecardResponse,
    status_code=status.HTTP_200_OK,
)
def evaluate_generated_project(
    request: EvaluateProjectRequest,
    output_base: OutputBaseDir,
) -> ScorecardResponse:
    """Evaluate a previously generated project. Does not accept filesystem paths."""
    try:
        project_dir = resolve_generated_project_dir(output_base, request.service_name)
    except ProjectNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None
    except InvalidGenerationInputError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from None

    result = evaluate_project(project_dir, project_name=project_dir.name)
    return _to_response(result)
