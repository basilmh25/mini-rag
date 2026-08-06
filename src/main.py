from fastapi import FastAPI
from routes import base, data
from motor.motor_asyncio import AsyncIOMotorClient
from helpers.config import Settings


app = FastAPI()
@app.on_event("startup")
async def startup_event():
    settings = Settings()
    app.mongo_comn = AsyncIOMotorClient(settings.MONGODB_URI)
    app.mongo_client = app.mongo_comn[settings.MONGODB_DATABASE]

@app.on_event("shutdown")
async def shutdown_event():
    app.mongo_comn.close()

app.include_router(base.base_router)
app.include_router(data.data_router)
