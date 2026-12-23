import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Project
from backend.schemas import ProjectCreate, ProjectResponse
from backend.services.ml_service import predict_project_risk

logger = logging.getLogger(__name__)
router = APIRouter()


class MLRiskResponse(BaseModel):
    risk_score: float = Field(ge=0, le=100)
    risk_level: Literal["low", "moderate", "high", "critical"]
    model: str


@router.post("/projects", response_model=ProjectResponse)
def create_project(project: ProjectCreate, db: Session = Depends(get_db)):
    db_project = Project(**project.model_dump())
    try:
        db.add(db_project)
        db.commit()
        db.refresh(db_project)
        return db_project
    except Exception:
        db.rollback()
        logger.exception("Failed to save project")
        raise HTTPException(
            status_code=500,
            detail="Project could not be saved",
        )


@router.get("/projects", response_model=list[ProjectResponse])
def get_projects(db: Session = Depends(get_db)):
    return db.query(Project).all()


@router.get("/projects/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get(
    "/projects/{project_id}/ml-risk",
    response_model=MLRiskResponse,
    tags=["ML Risk"],
    summary="Get a separate ML risk estimate",
    description=(
        "Estimates risk from project fields using a model trained on generated "
        "data. This is not a validated prediction and is separate from the "
        "Assessment V2 overall risk score. No Gemini call or saved assessment "
        "is required."
    ),
    responses={
        404: {"description": "Project not found"},
        503: {"description": "ML model file is unavailable"},
        500: {"description": "ML risk prediction failed"},
    },
)
def get_project_ml_risk(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    try:
        prediction = predict_project_risk(project)
        return MLRiskResponse.model_validate(prediction)
    except FileNotFoundError as exc:
        logger.exception("ML risk model file is missing")
        raise HTTPException(
            status_code=503,
            detail="ML risk model is unavailable.",
        ) from exc
    except Exception as exc:
        logger.exception(
            "ML risk prediction failed for project %s",
            project_id,
        )
        raise HTTPException(
            status_code=500,
            detail="ML risk prediction could not be generated.",
        ) from exc