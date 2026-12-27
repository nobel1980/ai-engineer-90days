from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime

from database import Base, engine, get_db
from db_models import DemandOrder
from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session


class DemandCreate(BaseModel):
    tenant_id: str = Field(default="agency_dhaka_01", min_length=2, max_length=64)
    employer_name: str = Field(..., min_length=2, max_length=120)
    country: str = Field(..., min_length=2, max_length=50)
    trade: str = Field(..., min_length=2, max_length=50)
    quantity: int = Field(..., gt=0, le=5000)
    salary_bdt: int = Field(..., gt=0)


class DemandUpdate(BaseModel):
    quantity: int | None = Field(default=None, gt=0, le=5000)
    salary_bdt: int | None = Field(default=None, gt=0)
    status: str | None = Field(default=None, pattern="^(open|filled|closed)$")


class DemandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: str
    employer_name: str
    country: str
    trade: str
    quantity: int
    salary_bdt: int
    status: str
    created_at: datetime


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Manpower ERP Demand CRUD API (SQLAlchemy 2.0)", lifespan=lifespan)


@app.post("/demands", response_model=DemandOut, status_code=status.HTTP_201_CREATED)
def create_demand(payload: DemandCreate, db: Session = Depends(get_db)) -> DemandOrder:
    demand = DemandOrder(
        tenant_id=payload.tenant_id,
        employer_name=payload.employer_name,
        country=payload.country.lower(),
        trade=payload.trade.lower(),
        quantity=payload.quantity,
        salary_bdt=payload.salary_bdt,
    )
    db.add(demand)
    db.commit()
    db.refresh(demand)
    return demand


@app.get("/demands", response_model=list[DemandOut])
def list_demands(
    country: str | None = None,
    db: Session = Depends(get_db),
) -> list[DemandOrder]:
    stmt = select(DemandOrder).order_by(DemandOrder.id.desc())
    if country:
        stmt = stmt.where(DemandOrder.country == country.lower())
    return list(db.scalars(stmt).all())


@app.get("/demands/{demand_id}", response_model=DemandOut)
def get_demand(demand_id: int, db: Session = Depends(get_db)) -> DemandOrder:
    demand = db.get(DemandOrder, demand_id)
    if demand is None:
        raise HTTPException(status_code=404, detail=f"Demand {demand_id} not found")
    return demand


@app.patch("/demands/{demand_id}", response_model=DemandOut)
def update_demand(
    demand_id: int,
    payload: DemandUpdate,
    db: Session = Depends(get_db),
) -> DemandOrder:
    demand = db.get(DemandOrder, demand_id)
    if demand is None:
        raise HTTPException(status_code=404, detail=f"Demand {demand_id} not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(demand, field, value)

    db.commit()
    db.refresh(demand)
    return demand


@app.delete("/demands/{demand_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_demand(demand_id: int, db: Session = Depends(get_db)) -> None:
    demand = db.get(DemandOrder, demand_id)
    if demand is None:
        raise HTTPException(status_code=404, detail=f"Demand {demand_id} not found")
    db.delete(demand)
    db.commit()
