from fastapi import FastAPI
from routes import base, data
from motor.motor_asyncio import AsyncIOMotorClient
from helpers.config import Settings
from stores.llm.LLMProviderFactory import LLMProviderFactory

app = FastAPI()
@app.on_event("startup")
async def startup_event():
    settings = Settings()
    app.mongo_comn = AsyncIOMotorClient(settings.MONGODB_URI)
    app.mongo_client = app.mongo_comn[settings.MONGODB_DATABASE]
    llm_provider_factory = LLMProviderFactory(settings)

    # generation client
    app.generation_client = llm_provider_factory.create(provider=settings.GENERATION_BACKEND)
    app.generation_client.set_generation_model(model_id = settings.GENERATION_MODEL_ID)

    # embedding client
    app.embedding_client = llm_provider_factory.create(provider=settings.EMBEDDING_BACKEND)
    app.embedding_client.set_embedding_model(model_id=settings.EMBEDDING_MODEL_ID,
                                             embedding_size=settings.EMBEDDING_MODEL_SIZE)




@app.on_event("shutdown")
async def shutdown_event():
    app.mongo_comn.close()

app.include_router(base.base_router)
app.include_router(data.data_router)
