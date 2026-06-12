from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        description="The user's natural-language question about the uploaded PDF(s).",
    )
    session_id: str | None = Field(
        None,
        description=(
            "Optional memory id. Pass the value returned by a previous call to "
            "keep multi-turn context. Omit to start a new conversation."
        ),
    )
    conversation_id: str | None = Field(
        None,
        description=(
            "Optional conversation id used to scope retrieval to the PDFs uploaded "
            "to this conversation. Omit to search across all documents."
        ),
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"question": "What is this PDF about?"},
                {
                    "question": "And who is the author?",
                    "session_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
                    "conversation_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
                },
            ]
        }
    }


class Citation(BaseModel):
    file_name: str | None = Field(None, description="Original name of the source PDF.")
    source: str | None = Field(None, description="Stored path of the source PDF.")
    page: int | None = Field(None, description="Zero-based page number the chunk came from.")
    snippet: str | None = Field(None, description="Short excerpt of the cited chunk.")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "file_name": "annual_report.pdf",
                    "source": "uploads/ab12cd34.pdf",
                    "page": 3,
                    "snippet": "Net revenue for the fiscal year grew 18% to ...",
                }
            ]
        }
    }


class ChatResponse(BaseModel):
    answer: str = Field(..., description="The grounded answer generated from retrieved context.")
    sources: list[Citation] = Field(
        default_factory=list,
        description="Citations (file + page) for the chunks used to answer.",
    )
    session_id: str = Field(..., description="Conversation id to reuse for follow-up questions.")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "answer": "This document is the company's 2025 annual financial report.",
                    "sources": [
                        {
                            "file_name": "annual_report.pdf",
                            "source": "uploads/ab12cd34.pdf",
                            "page": 0,
                            "snippet": "2025 Annual Report ...",
                        }
                    ],
                    "session_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
                }
            ]
        }
    }
