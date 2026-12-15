"""Configuration and public contracts."""
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    groq_api_key: SecretStr | None = None
    qdrant_url: HttpUrl
    qdrant_api_key: SecretStr = Field(min_length=1)
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr | None = None
    collection: str = "askabhi_bge_m3"
    chat_model: str = "openai/gpt-oss-120b"
    fallback_model: str = "openai/gpt-oss-20b"
    embed_model: str = "@cf/baai/bge-m3"
    top_k: int = Field(5, ge=1, le=12)
    min_score: float = Field(.45, ge=0, le=1)
    max_tokens: int = Field(1536, ge=64, le=2048)
    timeout: int = Field(30, ge=1, le=120)
    rpm: int = Field(20, ge=1)
    kb: Path = Path("knowledge_base")


class Source(BaseModel):
    file: str = Field(max_length=120)
    heading: str = Field(max_length=500)


class PreviousTurn(BaseModel):
    """One optional browser-supplied turn, used only to resolve references."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=500)
    answer: str = Field(min_length=1, max_length=3000)
    sources: list[Source] = Field(default_factory=list, max_length=12)


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=500)
    previous: PreviousTurn | None = None


class Response(BaseModel):
    status: Literal["answered", "out_of_scope", "insufficient_context", "restricted"]
    answer: str = Field(min_length=1, max_length=3000)
    sources: list[Source] = Field(default_factory=list)

    @model_validator(mode="after")
    def cited(self) -> Self:
        if (self.status == "answered") != bool(self.sources):
            raise ValueError("Only answers require evidence")
        return self
