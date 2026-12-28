
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from uuid import uuid4
import zipfile
from PIL import Image

from converter import convert_image, convert_docx

app = FastAPI(
    title="File Converter API",
    description="API для преобразования документов и изображений",
    version="1.0.0"
)

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = BASE_DIR / "uploads"
CONVERTED_DIR = BASE_DIR / "converted"

UPLOAD_DIR.mkdir(exist_ok=True)
CONVERTED_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024


@app.get("/")
def home():
    return {
        "message": "File Converter API работает!"
    }


@app.post("/convert")
async def convert_file(
    file: UploadFile = File(...),
    output_format: str = Form(...)
):
    filename = file.filename or ""
    extension = Path(filename).suffix.lower()

    output_format = output_format.lower().strip()

    if output_format not in ["pdf", "png", "jpeg"]:
        raise HTTPException(
            status_code=400,
            detail="Неподдерживаемый выходной формат"
        )

    if extension not in [".docx", ".png", ".jpg", ".jpeg"]:
        raise HTTPException(
            status_code=400,
            detail="Неподдерживаемый формат входного файла"
        )

    if extension == ".docx" and output_format != "pdf":
        raise HTTPException(
            status_code=400,
            detail="DOCX можно преобразовать только в PDF"
        )

    if extension in [".png", ".jpg", ".jpeg"] and output_format not in ["png", "jpeg"]:
        raise HTTPException(
            status_code=400,
            detail="Изображение можно преобразовать в PNG или JPEG"
        )

    file_id = str(uuid4())

    input_path = UPLOAD_DIR / f"{file_id}{extension}"

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Файл слишком большой. Максимум 20 МБ"
        )

    input_path.write_bytes(content)

    try:
        if extension == ".docx":
            if not zipfile.is_zipfile(input_path):
                raise ValueError("Файл DOCX повреждён или имеет неверный формат")

            output_path = convert_docx(input_path, CONVERTED_DIR)

        else:
            with Image.open(input_path) as image:
                actual_format = image.format

            if extension == ".png" and actual_format != "PNG":
                raise ValueError("Файл не является PNG")

            if extension in [".jpg", ".jpeg"] and actual_format != "JPEG":
                raise ValueError("Файл не является JPEG")

            output_path = CONVERTED_DIR / f"{file_id}.{output_format}"

            convert_image(
                input_path,
                output_path,
                output_format
            )

        return {
            "message": "Файл успешно преобразован",
            "file_id": output_path.name,
            "download_url": f"/download/{output_path.name}"
        }

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:
        if input_path.exists():
            input_path.unlink()


@app.get("/download/{filename}")
def download_file(filename: str):
    if Path(filename).name != filename:
        raise HTTPException(
            status_code=400,
            detail="Некорректное имя файла"
        )

    file_path = CONVERTED_DIR / filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Файл не найден"
        )

    return FileResponse(
        path=file_path,
        filename=filename
    )
