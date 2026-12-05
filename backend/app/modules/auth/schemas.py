
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=8, max_length=20)
    password: str = Field(min_length=8, max_length=128)

    role: Literal["customer", "business_owner"] = "customer"

    # Business information (required only for business owners)
    business_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    business_description: str | None = Field(
        default=None,
        max_length=2000,
    )

    @model_validator(mode="after")
    def validate_registration(self):
        if not self.email and not self.phone:
            raise ValueError("Email or phone is required")

        if self.role == "business_owner" and not self.business_name:
            raise ValueError(
                "Business name is required for business owners"
            )

        return self


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: str | None
    phone: str | None
    role: str
    is_active: bool


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
