from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

# ==========================================
# Fee Category Create Schema
# ==========================================


class FeeCategoryCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str = Field(
        min_length=2,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = " ".join(value.split())

        if len(value) < 2:
            raise ValueError("Category name must contain at least 2 characters")

        return value


# ==========================================
# Fee Category Update Schema
# ==========================================


class FeeCategoryUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:

        if value is None:
            return None

        value = " ".join(value.split())

        if len(value) < 2:
            raise ValueError("Category name must contain at least 2 characters")

        return value

    @model_validator(mode="after")
    def validate_update(self):

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided for update")

        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Category name cannot be null")

        if "is_active" in self.model_fields_set and self.is_active is None:
            raise ValueError("is_active cannot be null")

        return self


# ==========================================
# Fee Category Response Schema
# ==========================================


class FeeCategoryResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    name: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
