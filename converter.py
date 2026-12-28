
import subprocess
import shutil
from pathlib import Path
from PIL import Image


def convert_image(input_path, output_path, output_format):
    """Преобразование PNG и JPEG."""

    with Image.open(input_path) as image:
        if output_format == "jpeg":
            image = image.convert("RGB")
            image.save(output_path, "JPEG")
        elif output_format == "png":
            image.save(output_path, "PNG")
        else:
            raise ValueError("Неподдерживаемый формат изображения")

    return output_path


def convert_docx(input_path, output_dir):
    """Преобразование DOCX в PDF через LibreOffice."""

    soffice = shutil.which("soffice")

    if not soffice:
        possible_paths = [
            Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
            Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe")
        ]

        for path in possible_paths:
            if path.exists():
                soffice = str(path)
                break

    if not soffice:
        raise RuntimeError("LibreOffice не найден. Установите LibreOffice.")

    subprocess.run(
        [
            soffice,
            "--headless",
            "--convert-to", "pdf",
            "--outdir", str(output_dir),
            str(input_path)
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=60
    )

    output_path = output_dir / (input_path.stem + ".pdf")

    if not output_path.exists():
        raise RuntimeError("Не удалось создать PDF")

    return output_path
