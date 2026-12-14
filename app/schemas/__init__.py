from pydantic import BaseModel, EmailStr, Field, NaiveDatetime, SecretStr


class Credentials(BaseModel):
    email: EmailStr
    password: SecretStr


class GroupDetails(BaseModel):
    model_config = {"str_strip_whitespace": True, "str_min_length": 1}

    name: str
    course: str
    description: str


class SessionDetails(BaseModel):
    model_config = {"str_strip_whitespace": True}

    topic: str = Field(min_length=1, max_length=300)
    starts_at: NaiveDatetime
    duration: int = Field(gt=0, le=1440)
    location: str = Field(min_length=1)
    agenda: str = ""
