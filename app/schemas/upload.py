from pydantic import BaseModel, Field


class IngestedFile(BaseModel):
    file_name: str = Field(..., description="Stored (UUID) filename on disk.")
    original_name: str | None = Field(None, description="Client-provided filename.")
    document_id: str = Field(..., description="Unique id for this document in the vector store.")
    chunks: int = Field(..., description="Number of chunks indexed from this PDF.")


class UploadResponse(BaseModel):
    message: str = Field(..., description="Human-readable result summary.")
    files: list[IngestedFile] = Field(
        default_factory=list,
        description="Details of every successfully ingested PDF.",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "message": "2 PDF(s) uploaded and indexed successfully.",
                    "files": [
                        {
                            "file_name": "ab12cd34.pdf",
                            "original_name": "annual_report.pdf",
                            "document_id": "ab12cd34",
                            "chunks": 42,
                        }
                    ],
                }
            ]
        }
    }
