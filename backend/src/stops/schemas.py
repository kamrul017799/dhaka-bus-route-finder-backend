from pydantic import BaseModel, Field

# Dhaka area: rejects coordinates that are wrong or swapped
LATITUDE = Field(ge=23.6, le=24.0, description="Dhaka latitude, e.g. 23.75750")
LONGITUDE = Field(ge=90.2, le=90.6, description="Dhaka longitude, e.g. 90.38930")


class StopCreate(BaseModel):
    name_en: str = Field(min_length=2, max_length=100)
    name_bn: str | None = Field(default=None, max_length=100)
    latitude: float = LATITUDE
    longitude: float = LONGITUDE
    area: str | None = Field(default=None, max_length=100)


class StopUpdate(BaseModel):
    """All fields optional: send only what changes."""

    name_en: str | None = Field(default=None, min_length=2, max_length=100)
    name_bn: str | None = Field(default=None, max_length=100)
    latitude: float | None = Field(default=None, ge=23.6, le=24.0)
    longitude: float | None = Field(default=None, ge=90.2, le=90.6)
    area: str | None = Field(default=None, max_length=100)


class StopOut(BaseModel):
    id: int
    name_en: str
    name_bn: str | None
    latitude: float
    longitude: float
    area: str | None

    model_config = {"from_attributes": True}