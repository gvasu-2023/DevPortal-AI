from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Service
from app.schemas import ServiceCreate, ServiceRead, ServiceUpdate


router = APIRouter(
    prefix="/services",
    tags=["Services"],
)

DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get(
    "",
    response_model=list[ServiceRead],
    status_code=status.HTTP_200_OK,
)
def list_services(db: DatabaseSession) -> list[Service]:
    """Return all registered services."""
    statement = select(Service).order_by(Service.id)
    return list(db.scalars(statement).all())


@router.get(
    "/{service_id}",
    response_model=ServiceRead,
    status_code=status.HTTP_200_OK,
)
def get_service(service_id: int, db: DatabaseSession) -> Service:
    """Return one service by its ID."""
    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found.",
        )

    return service


@router.post(
    "",
    response_model=ServiceRead,
    status_code=status.HTTP_201_CREATED,
)
def create_service(
    service_data: ServiceCreate,
    db: DatabaseSession,
) -> Service:
    """Register a new service."""
    existing_service = db.scalar(
        select(Service).where(Service.name == service_data.name)
    )

    if existing_service is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A service with this name already exists.",
        )

    service = Service(**service_data.model_dump())
    db.add(service)

    try:
        db.commit()
        db.refresh(service)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A service with this name already exists.",
        ) from None

    return service


@router.put(
    "/{service_id}",
    response_model=ServiceRead,
    status_code=status.HTTP_200_OK,
)
def update_service(
    service_id: int,
    service_data: ServiceUpdate,
    db: DatabaseSession,
) -> Service:
    """Replace the details of an existing service."""
    service = db.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found.",
        )

    duplicate_service = db.scalar(
        select(Service).where(
            Service.name == service_data.name,
            Service.id != service_id,
        )
    )

    if duplicate_service is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A service with this name already exists.",
        )

    for field, value in service_data.model_dump().items():
        setattr(service, field, value)

    try:
        db.commit()
        db.refresh(service)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A service with this name already exists.",
        ) from None

    return service
