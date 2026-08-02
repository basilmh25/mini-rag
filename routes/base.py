from fastapi import FastAPI , APIRouter
import os
base_router = APIRouter(
    prefix="/api/v1",
    tags=["Base"]
)

@base_router.get("/")
async def welcome():
    name = os.getenv("APP_NAME" )
    version = os.getenv("APP_version")
    return {"message": f"Welcome to the {name} v{version}!"}