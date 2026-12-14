from pydantic import BaseModel, EmailStr, SecretStr


class Credentials(BaseModel):
    email: EmailStr
    password: SecretStr
