"""
Project endpoints.

Public (no auth required):
    GET /api/projects
    GET /api/projects/{project_id}

Admin only (session cookie + CSRF header required, enforced server-side
via `require_admin_with_csrf` - never trust the frontend UI state):
    POST   /api/projects
    PUT    /api/projects/{project_id}
    DELETE /api/projects/{project_id}
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin_with_csrf
from app.models import AdminUser, AuditEvent, AuditLog, Project
from app.schemas import ProjectCreate, ProjectOut, ProjectUpdate

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _get_project_or_404(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    projects = db.scalars(select(Project).order_by(Project.featured.desc(), Project.created_at.desc()))
    return list(projects)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    return _get_project_or_404(db, project_id)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin_with_csrf),
):
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)

    db.add(AuditLog(event=AuditEvent.PROJECT_CREATED, admin_user_id=admin.id, project_id=project.id))
    db.commit()

    return project


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin_with_csrf),
):
    project = _get_project_or_404(db, project_id)
    for field, value in payload.model_dump().items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)

    db.add(AuditLog(event=AuditEvent.PROJECT_UPDATED, admin_user_id=admin.id, project_id=project.id))
    db.commit()

    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin_with_csrf),
):
    project = _get_project_or_404(db, project_id)
    db.delete(project)

    db.add(AuditLog(event=AuditEvent.PROJECT_DELETED, admin_user_id=admin.id, project_id=project_id))
    db.commit()

    return None
