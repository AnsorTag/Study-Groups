from pydantic import BaseModel, EmailStr, Field, NaiveDatetime, SecretStr


class Credentials(BaseModel):
    email: EmailStr
    password: SecretStr


class GroupDetails(BaseModel):
    model_config = {"str_strip_whitespace": True, "str_min_length": 1}

    name: str
    course: str
    description: str


class AgendaRequest(BaseModel):
    model_config = {"str_strip_whitespace": True}

    topic: str = Field(min_length=1, max_length=300)
    duration: int = Field(gt=0, le=1440)


class AgendaDraft(AgendaRequest):
    # Carry unfinished scheduling fields through the editable preview.
    starts_at: str = ""
    location: str = ""


class SessionDetails(AgendaRequest):
    starts_at: NaiveDatetime
    location: str = Field(min_length=1)
    agenda: str = ""
