from fastapi import FastAPI, APIRouter, Depends, UploadFile, status , Request
from fastapi.responses import JSONResponse
import os
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController ,ProcessController
import aiofiles
from models.enums.ResponseEnums import ResponseSignal
import logging
from routes.schemes.data import ProcessRequest
from models.ProjectModel import ProjectModel
from models.ChunkModel import ChunkModel
from models.db_schemes.data_chunks import DataChunk


logger = logging.getLogger('uvicorn.error')

data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1", "data"],
)

@data_router.post("/upload/{project_id}")
async def upload_data(request: Request,project_id: str, file: UploadFile,
                      app_settings: Settings = Depends(get_settings)):
        
    
    # validate the file properties
    data_controller = DataController()
    Project_Model = await ProjectModel.create_instance(request.app.mongo_client )
    projects = await Project_Model.get_project_or_create_one(project_id)


    is_valid, result_signal = data_controller.validate_uploaded_file(file=file)

    if not is_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": result_signal
            }
        )

    project_dir_path = ProjectController().get_project_path(project_id=project_id)
    file_path, file_id = data_controller.generate_unique_filepath(
        orig_file_name=file.filename,
        project_id=project_id
    )

    try:
        async with aiofiles.open(file_path, "wb") as f:
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)
    except Exception as e:

        logger.error(f"Error while uploading file: {e}")

        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": ResponseSignal.FILE_UPLOAD_FAILED.value
            }
        )

    return JSONResponse(
            content={
                "signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
                "file_id": file_id
            }
        )

@data_router.post("/process/{project_id}")
async def process_data(request: Request,project_id: str, request_process: ProcessRequest):
    file_id = request_process.file_id
    chunk_size = request_process.chunk_size
    chunk_overlap = request_process.chunk_overlap
    Project_Model = await ProjectModel.create_instance(request.app.mongo_client )
    projects = await Project_Model.get_project_or_create_one(project_id)
    do_reset = request_process.do_reset

    process_controller = ProcessController.ProcessController(project_id=project_id)
    file_content = process_controller.get_file_content(file_id=file_id)
    file_chunks = process_controller.process_file_content(file_content=file_content, file_id=file_id, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    
    if file_chunks is None or len(file_chunks) == 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": ResponseSignal.PROCESSING_FAILED.value
            }
        )

    file_chunks_records = [
        DataChunk(
            chunk_text=chunk.page_content,
            chunk_metadata=chunk.metadata,
            chunk_order=i+1,
            chunk_project_id=projects.id,
        )
        for i, chunk in enumerate(file_chunks)
    ]
    chunk_Model = await ChunkModel.create_instance(db_client=request.app.mongo_client )
    
    if do_reset == 1:
        _ = await chunk_Model.delete_chunks_by_project_id(
            project_id=projects.id
        )

    no_records = await chunk_Model.insert_many_chunks(chunks=file_chunks_records)

    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESSING_SUCCESS.value,
            "inserted_chunks": no_records
        }
    )
    # return JSONResponse(
    #     content={
    #         "signal": ResponseSignal.PROCESSING_SUCCESS.value,
    #         "file_chunks": [chunk.page_content for chunk in file_chunks]
    #     }
    # )