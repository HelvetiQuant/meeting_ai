"""Tasks API — org-scoped list, create, update, delete."""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mip.core.database import get_db
from mip.core.security import get_current_user
from mip.core.config import settings
from mip.models.meeting import Task

router = APIRouter(prefix="/tasks", tags=["tasks"])


class TaskUpdate(BaseModel):
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    assignee_name: Optional[str] = None
    due_date: Optional[str] = None


class TaskCreate(BaseModel):
    meeting_id: uuid.UUID
    description: str
    priority: str = "medium"
    assignee_name: Optional[str] = None
    due_date: Optional[str] = None


class TaskOut(BaseModel):
    id: uuid.UUID
    meeting_id: uuid.UUID
    description: str
    priority: str
    status: str
    assignee_name: Optional[str]
    due_date: Optional[str]

    class Config:
        from_attributes = True


@router.get("", response_model=list[TaskOut])
async def list_all_tasks(
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 50,
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org_id = uuid.UUID(claims.get("org_id") or settings.ORG_DEFAULT_ID)
    q = select(Task).where(Task.organization_id == org_id)
    if status:
        q = q.where(Task.status == status)
    if priority:
        q = q.where(Task.priority == priority)
    q = q.offset(skip).limit(limit).order_by(Task.created_at.desc())
    result = await db.execute(q)
    return result.scalars().all()


@router.post("", response_model=TaskOut, status_code=201)
async def create_task(
    data: TaskCreate,
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org_id = uuid.UUID(claims.get("org_id") or settings.ORG_DEFAULT_ID)
    task = Task(
        meeting_id=data.meeting_id,
        organization_id=org_id,
        description=data.description,
        priority=data.priority,
        assignee_name=data.assignee_name,
        status="pending",
    )
    db.add(task)
    await db.flush()
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: uuid.UUID,
    data: TaskUpdate,
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")

    org_id = uuid.UUID(claims.get("org_id") or settings.ORG_DEFAULT_ID)
    if task.organization_id != org_id:
        raise HTTPException(403, "Forbidden")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    await db.flush()
    return task


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: uuid.UUID,
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")
    if task.organization_id != uuid.UUID(claims.get("org_id") or settings.ORG_DEFAULT_ID):
        raise HTTPException(403, "Forbidden")
    await db.delete(task)
