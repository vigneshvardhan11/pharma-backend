from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models.database import create_tables
from app.routes import auth, employees, admin
from config.settings import settings

app = FastAPI(
    title="Pharma Employee Portal API",
    description="Backend API for pharma employee onboarding system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    create_tables()
    print("✅ Database tables ready")
    print("✅ Form schema loaded")
    print("✅ Job roles loaded")

app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(admin.router)

@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "Pharma Employee Portal API is running"}

@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}