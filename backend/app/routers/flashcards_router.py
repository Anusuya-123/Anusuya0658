"""
Flashcard set generation, listing, and weighted-review routes.
"""
import random
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from bson.errors import InvalidId

from app.auth import get_current_user
from app.database import sets_collection, cards_collection
from app.models import (
    GenerateFlashcardsRequest,
    FlashcardSetOut,
    FlashcardSetDetail,
    FlashcardOut,
    ReviewUpdateRequest,
)
from app.nlp_engine import generate_flashcards

router = APIRouter(prefix="/flashcards", tags=["flashcards"])

# Spaced-repetition-style weighting. Higher weight = shown more often.
DEFAULT_WEIGHT = 3.0
MIN_WEIGHT = 1.0
MAX_WEIGHT = 10.0


def _oid(id_str: str) -> ObjectId:
    try:
        return ObjectId(id_str)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid id.")


def _card_to_out(card: dict) -> FlashcardOut:
    return FlashcardOut(
        id=str(card["_id"]),
        question=card["question"],
        answer=card["answer"],
        status=card["status"],
        weight=card["weight"],
    )


@router.post("/generate", response_model=FlashcardSetDetail)
async def generate_set(payload: GenerateFlashcardsRequest, user: dict = Depends(get_current_user)):
    try:
        generated = generate_flashcards(payload.notes_text, payload.num_cards)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    set_doc = {
        "user_id": user["_id"],
        "title": payload.title.strip(),
        "source_text": payload.notes_text,
        "created_at": datetime.now(timezone.utc),
    }
    set_result = await sets_collection.insert_one(set_doc)
    set_id = set_result.inserted_id

    card_docs = [
        {
            "set_id": set_id,
            "user_id": user["_id"],
            "question": c["question"],
            "answer": c["answer"],
            "status": "unseen",
            "weight": DEFAULT_WEIGHT,
        }
        for c in generated
    ]
    insert_result = await cards_collection.insert_many(card_docs)

    cards_out = [
        FlashcardOut(id=str(cid), question=d["question"], answer=d["answer"], status="unseen", weight=DEFAULT_WEIGHT)
        for cid, d in zip(insert_result.inserted_ids, card_docs)
    ]

    return FlashcardSetDetail(
        id=str(set_id),
        title=set_doc["title"],
        created_at=set_doc["created_at"].isoformat(),
        card_count=len(cards_out),
        cards=cards_out,
    )


@router.get("/sets", response_model=list[FlashcardSetOut])
async def list_sets(user: dict = Depends(get_current_user)):
    cursor = sets_collection.find({"user_id": user["_id"]}).sort("created_at", -1)
    sets_out = []
    async for s in cursor:
        count = await cards_collection.count_documents({"set_id": s["_id"]})
        sets_out.append(
            FlashcardSetOut(
                id=str(s["_id"]),
                title=s["title"],
                created_at=s["created_at"].isoformat(),
                card_count=count,
            )
        )
    return sets_out


@router.get("/sets/{set_id}", response_model=FlashcardSetDetail)
async def get_set(set_id: str, user: dict = Depends(get_current_user)):
    set_doc = await sets_collection.find_one({"_id": _oid(set_id), "user_id": user["_id"]})
    if not set_doc:
        raise HTTPException(status_code=404, detail="Flashcard set not found.")

    cards = []
    async for c in cards_collection.find({"set_id": set_doc["_id"]}):
        cards.append(_card_to_out(c))

    return FlashcardSetDetail(
        id=str(set_doc["_id"]),
        title=set_doc["title"],
        created_at=set_doc["created_at"].isoformat(),
        card_count=len(cards),
        cards=cards,
    )


@router.get("/sets/{set_id}/review", response_model=list[FlashcardOut])
async def get_review_batch(set_id: str, user: dict = Depends(get_current_user)):
    """
    Builds a review queue using weighted random sampling WITH replacement,
    where each card's sampling weight increases every time it's marked
    "Not Known" and decreases when marked "Known". This makes cards the
    user struggles with literally appear more often within a review
    session, and across sessions over time, than cards they already know.
    """
    set_doc = await sets_collection.find_one({"_id": _oid(set_id), "user_id": user["_id"]})
    if not set_doc:
        raise HTTPException(status_code=404, detail="Flashcard set not found.")

    cards = [c async for c in cards_collection.find({"set_id": set_doc["_id"]})]
    if not cards:
        return []

    session_size = max(5, min(20, len(cards)))
    weights = [c["weight"] for c in cards]
    sampled = random.choices(cards, weights=weights, k=session_size)

    return [_card_to_out(c) for c in sampled]


@router.post("/review", response_model=FlashcardOut)
async def update_review(payload: ReviewUpdateRequest, user: dict = Depends(get_current_user)):
    card = await cards_collection.find_one({"_id": _oid(payload.card_id), "user_id": user["_id"]})
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found.")

    if payload.known:
        new_weight = max(MIN_WEIGHT, card["weight"] * 0.5)
        new_status = "known"
    else:
        new_weight = min(MAX_WEIGHT, card["weight"] * 2.0 + 1.0)
        new_status = "not_known"

    await cards_collection.update_one(
        {"_id": card["_id"]},
        {"$set": {"status": new_status, "weight": new_weight}},
    )

    updated = await cards_collection.find_one({"_id": card["_id"]})
    return _card_to_out(updated)
