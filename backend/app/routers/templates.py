from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.generator import (
    DEFAULT_TEMPLATE_ID,
    InvalidGenerationInputError,
    ProjectAlreadyExistsError,
    UnknownTemplateError,
    ValidationFailedError,
    generate_project,
    list_templates,
)


DEFAULT_OUTPUT_BASE_DIR = Path(__file__).resolve().parents[2] / "generated_projects"

router = APIRouter(
    prefix="/templates",
    tags=["Templates"],
)


def get_output_base_dir() -> Path:
    """Return the configured output base directory for generated projects."""
    return DEFAULT_OUTPUT_BASE_DIR


OutputBaseDir = Annotated[Path, Depends(get_output_base_dir)]


class TemplateInfoResponse(BaseModel):
    """Metadata describing an available golden-path template."""

    template_id: str
    name: str
    description: str
    allowed_python_versions: list[str]
    generated_files: list[str]


class GenerateProjectRequest(BaseModel):
    """Request payload for generating a golden-path project."""

    template_id: str = Field(default=DEFAULT_TEMPLATE_ID, min_length=1, max_length=64)
    service_name: str = Field(min_length=1, max_length=50)
    owner: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=300)
    python_version: str = Field(default="3.12", min_length=1, max_length=10)


class ValidationCheckResponse(BaseModel):
    """Single validation check result."""

    name: str
    passed: bool
    message: str


class ValidationReportResponse(BaseModel):
    """Structured validation report for a generated project."""

    valid: bool
    checks: list[ValidationCheckResponse]


class GenerateProjectResponse(BaseModel):
    """Response returned after generating and validating a project."""

    template_id: str
    service_name: str
    owner: str
    description: str
    python_version: str
    output_path: str
    files: list[str]
    validation: ValidationReportResponse


@router.get(
    "",
    response_model=list[TemplateInfoResponse],
    status_code=status.HTTP_200_OK,
)
def get_available_templates() -> list[TemplateInfoResponse]:
    """List all registered golden-path templates."""
    return [
        TemplateInfoResponse(
            template_id=item.template_id,
            name=item.name,
            description=item.description,
            allowed_python_versions=list(item.allowed_python_versions),
            generated_files=list(item.generated_files),
        )
        for item in list_templates()
    ]


@router.post(
    "/generate",
    response_model=GenerateProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_generated_project(
    request: GenerateProjectRequest,
    output_base: OutputBaseDir,
) -> GenerateProjectResponse:
    """Generate and validate a project from a registered golden-path template."""
    try:
        result = generate_project(
            output_base=output_base,
            template_id=request.template_id,
            service_name=request.service_name,
            owner=request.owner,
            description=request.description,
            python_version=request.python_version,
        )
    except UnknownTemplateError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None
    except ProjectAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from None
    except InvalidGenerationInputError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from None
    except ValidationFailedError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from None

    return GenerateProjectResponse(
        template_id=result.template_id,
        service_name=result.service_name,
        owner=result.owner,
        description=result.description,
        python_version=result.python_version,
        output_path=result.output_path,
        files=list(result.files),
        validation=ValidationReportResponse(
            valid=result.validation.valid,
            checks=[
                ValidationCheckResponse(
                    name=check.name,
                    passed=check.passed,
                    message=check.message,
                )
                for check in result.validation.checks
            ],
        ),
    )
