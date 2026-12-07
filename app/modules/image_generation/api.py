from fastapi import APIRouter, File, Form, UploadFile
from app.modules.image_generation.service import image_service

router = APIRouter(prefix="/image", tags=["Image Generation"])


@router.post("/assistant")
def assistant(query: str = Form(...), image_file: UploadFile = File(None)):
    return image_service.process_request(
        query=query,
        image_file=image_file,
    )
