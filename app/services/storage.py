"""Private, allow-listed supporting document storage."""

import io
import uuid
import zipfile
from pathlib import Path

from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import Attachment

MAX_FILE_BYTES = 8 * 1024 * 1024
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "txt", "docx"}


class UploadRejected(ValueError):
    pass


def _validate_file(filename, content):
    safe_name = secure_filename(filename or "")
    if not safe_name or "." not in safe_name:
        raise UploadRejected("Choose a file with an allowed file extension.")
    extension = safe_name.rsplit(".", 1)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise UploadRejected("Allowed documents are PDF, PNG, JPG, TXT, and DOCX files.")
    if not content:
        raise UploadRejected("Empty documents cannot be uploaded.")
    if len(content) > MAX_FILE_BYTES:
        raise UploadRejected("Each document must be 8 MB or smaller.")

    if extension == "pdf" and not content.startswith(b"%PDF-"):
        raise UploadRejected("The selected file does not have a valid PDF signature.")
    if extension == "png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise UploadRejected("The selected file does not have a valid PNG signature.")
    if extension in {"jpg", "jpeg"} and not content.startswith(b"\xff\xd8\xff"):
        raise UploadRejected("The selected file does not have a valid JPEG signature.")
    if extension == "txt":
        try:
            content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise UploadRejected("Text documents must be UTF-8 encoded.") from exc
    if extension == "docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = set(archive.namelist())
                if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                    raise UploadRejected("The selected file is not a valid DOCX document.")
        except zipfile.BadZipFile as exc:
            raise UploadRejected("The selected file is not a valid DOCX document.") from exc
    return safe_name, extension


def save_upload(file_storage, case, uploader):
    content = file_storage.stream.read(MAX_FILE_BYTES + 1)
    safe_name, extension = _validate_file(file_storage.filename, content)
    stored_name = f"{uuid.uuid4().hex}.{extension}"
    folder = Path(__import__("flask").current_app.config["UPLOAD_FOLDER"]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    destination = (folder / stored_name).resolve()
    if destination.parent != folder:
        raise UploadRejected("Invalid document path.")
    destination.write_bytes(content)
    attachment = Attachment(
        case=case,
        uploader=uploader,
        stored_name=stored_name,
        original_name=safe_name,
        content_type="application/octet-stream",
        size_bytes=len(content),
    )
    db.session.add(attachment)
    return attachment, destination


def private_file_path(stored_name):
    folder = Path(__import__("flask").current_app.config["UPLOAD_FOLDER"]).resolve()
    path = (folder / stored_name).resolve()
    if path.parent != folder or not path.is_file():
        raise FileNotFoundError
    return path
