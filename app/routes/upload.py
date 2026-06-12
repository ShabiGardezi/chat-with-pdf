import logging
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.config import settings
from app.schemas.upload import IngestedFile, UploadResponse
from app.services.ingestion import ingest_pdf

logger = logging.getLogger(__name__)

router = APIRouter(tags=["upload"])

PDF_CONTENT_TYPE = "application/pdf"
PDF_MAGIC_NUMBER = b"%PDF-"
CHUNK_SIZE = 1024 * 1024  # stream in 1 MB chunks to avoid loading the whole file in memory


async def _save_pdf(file: UploadFile) -> str:
    """Validate a single upload and stream it to disk under a UUID filename.

    Returns:
        The stored filename.

    Raises:
        HTTPException: On wrong type, bad signature, or size overflow.
    """
    if file.content_type != PDF_CONTENT_TYPE:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Only PDF files are accepted (got '{file.filename}').",
        )

    # Trusting the declared content type alone is unsafe, so confirm the real
    # PDF signature before committing the upload to disk.
    header = await file.read(len(PDF_MAGIC_NUMBER))
    if header != PDF_MAGIC_NUMBER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File '{file.filename}' is not a valid PDF.",
        )

    settings.upload_dir.mkdir(parents=True, exist_ok=True)

    file_name = f"{uuid.uuid4().hex}.pdf"
    destination = settings.upload_dir / file_name

    bytes_written = len(header)
    try:
        with destination.open("wb") as buffer:
            buffer.write(header)
            while chunk := await file.read(CHUNK_SIZE):
                bytes_written += len(chunk)
                if bytes_written > settings.max_upload_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File '{file.filename}' exceeds the 20MB size limit.",
                    )
                buffer.write(chunk)
    except HTTPException:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    return file_name


@router.post(
    "/upload",
    status_code=status.HTTP_201_CREATED,
    response_model=UploadResponse,
)
async def upload_pdfs(
    files: list[UploadFile] = File(...),
    conversation_id: str | None = Form(None),
) -> UploadResponse:
    """Upload one or more PDFs via multipart/form-data and index them for chat.

    Each file is validated (type, signature, size), saved under a UUID name, then
    run through the ingestion pipeline (extract -> chunk -> embed -> store) so it
    becomes immediately searchable. When ``conversation_id`` is supplied, the
    documents are scoped to that conversation so each chat only searches its own
    PDFs. Multiple PDFs share one vector collection and remain individually
    citable via their document metadata.
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files were provided.",
        )

    ingested: list[IngestedFile] = []
    for file in files:
        original_name = file.filename
        stored_name = await _save_pdf(file)
        try:
            chunk_count = ingest_pdf(
                str(settings.upload_dir / stored_name),
                original_name=original_name,
                conversation_id=conversation_id,
            )
        except (ValueError, RuntimeError, FileNotFoundError) as exc:
            # Don't leave an unsearchable file behind if ingestion fails.
            (settings.upload_dir / stored_name).unlink(missing_ok=True)
            logger.error(
                "Ingestion failed for uploaded PDF.",
                extra={"file_name": original_name, "error": str(exc)},
            )
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Could not process '{original_name}': {exc}",
            ) from exc

        ingested.append(
            IngestedFile(
                file_name=stored_name,
                original_name=original_name,
                document_id=stored_name.removesuffix(".pdf"),
                chunks=chunk_count,
            )
        )

    return UploadResponse(
        message=f"{len(ingested)} PDF(s) uploaded and indexed successfully.",
        files=ingested,
    )
