from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config import APP_NAME, APP_VERSION
from app.database import Base, engine
from app.routers import donatur, laporan, penerimaan

# Buat tabel database otomatis saat aplikasi dijalankan
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "RESTful API untuk mencatat dan mengelola penerimaan Zakat dan Infak "
        "pada Lembaga Amil Zakat (LAZ) dengan validasi tata kelola data."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
        errors.append(
            {
                "field": loc or "request",
                "message": err.get("msg", "Input tidak valid."),
            }
        )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation Error",
            "message": "Data yang dikirim tidak sesuai ketentuan validasi.",
            "details": errors,
        },
    )


@app.exception_handler(Exception)
async def internal_server_error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "message": "Terjadi kesalahan pada server. Silakan coba kembali.",
        },
    )


app.include_router(donatur.router)
app.include_router(penerimaan.router)
app.include_router(laporan.router)


@app.get("/", tags=["Health Check"], summary="Status layanan API")
def root():
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "documentation": "/docs",
    }
