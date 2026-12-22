"""Shapes of the data that auth endpoints accept and return (validated by Pydantic)."""

from pydantic import BaseModel, EmailStr, field_validator

# Password policy (PRD FR-AUTH-03, NIST SP 800-63B Rev. 4, password-only sign-in):
# length is what matters; no forced uppercase/number/symbol rules.
PASSWORD_MIN_LENGTH = 15
PASSWORD_MAX_LENGTH = 128
DISPLAY_NAME_MAX_LENGTH = 100


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    display_name: str

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        # Spaces are allowed and kept: passphrases are encouraged.
        if len(value) < PASSWORD_MIN_LENGTH:
            raise ValueError(f"Password must be at least {PASSWORD_MIN_LENGTH} characters.")
        if len(value) > PASSWORD_MAX_LENGTH:
            raise ValueError(f"Password must be at most {PASSWORD_MAX_LENGTH} characters.")
        return value

    @field_validator("display_name")
    @classmethod
    def check_display_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Display name is required.")
        if len(value) > DISPLAY_NAME_MAX_LENGTH:
            raise ValueError(f"Display name must be at most {DISPLAY_NAME_MAX_LENGTH} characters.")
        return value


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until the token expires
