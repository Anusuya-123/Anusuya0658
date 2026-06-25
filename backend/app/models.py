"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: str
    name: Optional[str] = None


class GenerateFlashcardsRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    notes_text: str = Field(min_length=40, description="Paragraph of study notes")
    num_cards: int = Field(default=8, ge=3, le=20)


class FlashcardOut(BaseModel):
    id: str
    question: str
    answer: str
    status: str
    weight: float


class FlashcardSetOut(BaseModel):
    id: str
    title: str
    created_at: str
    card_count: int


class FlashcardSetDetail(FlashcardSetOut):
    cards: list[FlashcardOut]


class ReviewUpdateRequest(BaseModel):
    card_id: str
    known: bool
