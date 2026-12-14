import base64
import hashlib
import os
from urllib.parse import urlencode

import httpx
import jwt
from pydantic import BaseModel, EmailStr, Field, StrictBool


class Identity(BaseModel):
    sub: str = Field(min_length=1, max_length=255)
    email: EmailStr
    email_verified: StrictBool


class ProviderError(Exception):
    pass


def nonce(verifier: str) -> str:
    return hashlib.sha256(("nonce:" + verifier).encode()).hexdigest()


class GoogleClient:
    def __init__(self, base: str, transport: httpx.BaseTransport | None = None):
        self.client_id = os.getenv("GOOGLE_CLIENT_ID")
        self.secret = os.getenv("GOOGLE_CLIENT_SECRET")
        self.callback = base + "/auth/google/callback"
        self.transport = transport
        self.enabled = bool(self.client_id and self.secret)

    def authorize(self, state: str, verifier: str) -> str:
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
            "client_id": self.client_id, "redirect_uri": self.callback,
            "response_type": "code", "scope": "openid email", "state": state,
            "nonce": nonce(verifier), "prompt": "select_account",
            "code_challenge": challenge.decode().rstrip("="), "code_challenge_method": "S256",
        })

    def exchange(self, code: str, verifier: str) -> Identity:
        try:
            with httpx.Client(timeout=8, transport=self.transport) as client:
                response = client.post("https://oauth2.googleapis.com/token", data={
                    "client_id": self.client_id, "client_secret": self.secret,
                    "code": code, "code_verifier": verifier, "redirect_uri": self.callback,
                    "grant_type": "authorization_code",
                })
                token = response.raise_for_status().json()["id_token"]
                keys = client.get("https://www.googleapis.com/oauth2/v3/certs").raise_for_status()
                key = jwt.PyJWKSet.from_dict(keys.json())[jwt.get_unverified_header(token)["kid"]]
                claims = jwt.decode(token, key.key, algorithms=["RS256"], audience=self.client_id,
                                    issuer=["https://accounts.google.com", "accounts.google.com"],
                                    options={"require": ["exp", "iat", "sub", "nonce"], "strict_aud": True})
                if claims["nonce"] != nonce(verifier) or claims.get("azp", self.client_id) != self.client_id:
                    raise ProviderError
                return Identity.model_validate(claims)
        except (httpx.HTTPError, jwt.PyJWTError, ValueError, LookupError, TypeError, AttributeError):
            raise ProviderError from None
