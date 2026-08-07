from fastapi import FastAPI, APIRouter, Depends, UploadFile, status , Request
from fastapi.responses import JSONResponse
import os
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController ,ProcessController
import aiofiles
from models.enums.ResponseEnums import ResponseSignal
from models.enums.AssetTypeEnum import AssetTypeEnum

import logging
from routes.schemes.data import ProcessRequest
from models.ProjectModel import ProjectModel
from models.ChunkModel import ChunkModel
from models.AssetModel import AssetModel
from models.db_schemes.data_chunks import DataChunk
from models.db_schemes.asset import Asset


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
    Project_Model = await ProjectModel.create_instance(
        request.app.mongo_client )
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

    asset_model = await AssetModel.create_instance(request.app.mongo_client )
    asset_resource = Asset(
        asset_project_id = projects.id,
        asset_type = AssetTypeEnum.FILE.value,
        asset_name = file_id,
        asset_size = os.path.getsize(file_path)        
    )

    asset_record =  await asset_model.create_asset(asset_resource)

    return JSONResponse(
            content={
                "signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
                "file_id": str(asset_record.id)
            }
        )

@data_router.post("/process/{project_id}")
async def process_data(request: Request,project_id: str, request_process: ProcessRequest):
    # file_id = request_process.file_id
    chunk_size = request_process.chunk_size
    chunk_overlap = request_process.chunk_overlap
    
    Project_Model = await ProjectModel.create_instance(request.app.mongo_client )
    projects = await Project_Model.get_project_or_create_one(project_id)
    do_reset = request_process.do_reset
    asset_model = await AssetModel.create_instance(request.app.mongo_client )

    project_files_id ={}
    if request_process.file_id:
        asset_record = await asset_model.get_asset_record(
            asset_project_id=projects.id,
            asset_name=request_process.file_id

        )

        if asset_record is None:
            return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={

                "signal": ResponseSignal.FILE_ID_ERROR.value,
            }
        )        

        project_files_id = {
            asset_record.id: asset_record.asset_name
        }
    else:
        
        project_files = await asset_model.get_all_project_assets(
            asset_project_id = projects.id
            ,asset_type= AssetTypeEnum.FILE.value
        )

        project_files_id={
            record.id :record.asset_name
            for record in project_files 
        }
    
    if len(project_files_id)==0:
        return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={

            "signal": ResponseSignal.NO_FILES_ERROR.value,
        }
    )    


    process_controller = ProcessController.ProcessController(project_id=project_id)
    
    no_records =0 
    no_files = 0
    chunk_Model = await ChunkModel.create_instance(db_client=request.app.mongo_client )
    
    if do_reset == 1:
        _ = await chunk_Model.delete_chunks_by_project_id(
            project_id=projects.id
        )
    
    for asset_id,file_id in project_files_id.items():
        file_content = process_controller.get_file_content(file_id=file_id)

        if file_content is None:
            loggar.error(f"error while processing file {file_id}")
            continue

        file_chunks = process_controller.process_file_content(file_content=file_content, file_id=file_id, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        
        if file_chunks is None or len(file_chunks) == 0:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "signal": ResponseSignal.NO_FILES_ERROR.value
                }
            )

        file_chunks_records = [
            DataChunk(
                chunk_text=chunk.page_content,
                chunk_metadata=chunk.metadata,
                chunk_order=i+1,
                chunk_project_id=projects.id,
                chunk_asset_id=asset_id
            )
            for i, chunk in enumerate(file_chunks)
        ]

        no_records += await chunk_Model.insert_many_chunks(chunks=file_chunks_records)
        no_files+=1

        return JSONResponse(
            content={
                "signal": ResponseSignal.PROCESSING_SUCCESS.value,
                "inserted_chunks": no_records,
                "processed_files":no_files
            }
        )
    # return JSONResponse(
    #     content={
    #         "signal": ResponseSignal.PROCESSING_SUCCESS.value,
    #         "file_chunks": [chunk.page_content for chunk in file_chunks]
    #     }
    # )