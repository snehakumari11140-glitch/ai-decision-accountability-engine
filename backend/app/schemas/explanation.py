from pydantic import BaseModel, ConfigDict


class Factor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    relevance: str


class Explanation(BaseModel):
    """The exact shape the AI must answer in."""

    model_config = ConfigDict(extra="forbid")

    summary: str
    factors: list[Factor]
    missing_information: list[str]