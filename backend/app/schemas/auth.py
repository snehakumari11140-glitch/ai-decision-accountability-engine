from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.schemas.user import Email, Name, Password

Slug = Annotated[str, StringConstraints(max_length=63, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]


class RegisterRequest(BaseModel):
    """Creates a new organization together with its first administrator."""

    model_config = ConfigDict(extra="forbid")

    organization_name: Name
    organization_slug: Slug
    email: Email
    full_name: Name
    password: Password


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"