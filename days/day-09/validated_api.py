from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from schemas import CandidateCreateRequest, CandidateResponse, HealthResponse
from settings import settings

app = FastAPI(title=settings.app_name, version="0.2.0")

_DB: list[CandidateResponse] = []


@app.exception_handler(RequestValidationError)
async def custom_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return clean, predictable validation errors for frontend & webhook clients."""
    formatted_errors: list[dict[str, Any]] = [
        {
            "field": ".".join(str(part) for part in err["loc"] if part != "body"),
            "message": err["msg"],
            "type": err["type"],
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": "validation_failed",
            "path": request.url.path,
            "details": formatted_errors,
        },
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.app_env,
        tenant=settings.default_agency_tenant,
    )


@app.post(
    "/candidates",
    response_model=CandidateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_candidate(payload: CandidateCreateRequest) -> CandidateResponse:
    record = CandidateResponse(
        id=len(_DB) + 1,
        tenant_id=settings.default_agency_tenant,
        full_name=payload.full_name,
        phone=payload.phone,
        passport_no=payload.passport_no,
        age=payload.age,
        trade=payload.trade.lower(),
        destination_country=payload.destination_country,
        expected_salary_bdt=payload.expected_salary_bdt,
        medical_cleared=payload.medical_cleared,
        created_at=datetime.now(UTC),
    )
    _DB.append(record)
    return record
