"""Request and response models (validated automatically by FastAPI)."""
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from ML.config import ALPHA, TOP_K

Method = Literal["average", "least_misery", "most_pleasure", "borda"]

# User names become DataFrame columns inside the engine, so they must not clash with these.
RESERVED_NAMES = {"name", "cuisine", "price_level", "rating", "location",
                  "Rank", "GroupScore", "Fairness", "Jain", "FinalScore"}


class UserPref(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    cuisines: list[str] = []
    budget: int | None = Field(default=None, ge=1, le=4)        # max acceptable price level
    diet: Literal["none", "vegetarian", "vegan"] = "none"
    min_rating: float | None = Field(default=None, ge=0, le=5)
    ambience: str | None = None
    meal_type: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    max_distance_km: float | None = Field(default=None, gt=0)


def _check_users(users):
    for u in users:
        u.name = u.name.strip()
    names = [u.name for u in users]
    if len(set(names)) != len(names):
        raise ValueError("User names must be unique within a group.")
    bad = [n for n in names if n in RESERVED_NAMES]
    if bad:
        raise ValueError(f"These user names are reserved: {bad}")


class RecommendRequest(BaseModel):
    users: list[UserPref] = Field(min_length=2, max_length=10)
    method: Method = "average"
    alpha: float = Field(default=ALPHA, ge=0, le=1)
    top_k: int = Field(default=TOP_K, ge=1, le=20)

    @model_validator(mode="after")
    def _users_ok(self):
        _check_users(self.users)
        return self


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    users: list[UserPref] = Field(min_length=2, max_length=10)

    @model_validator(mode="after")
    def _users_ok(self):
        _check_users(self.users)
        return self


class GroupRecommendRequest(BaseModel):
    method: Method = "average"
    alpha: float = Field(default=ALPHA, ge=0, le=1)
    top_k: int = Field(default=TOP_K, ge=1, le=20)


class Recommendation(BaseModel):
    rank: int
    restaurant_id: str
    name: str
    cuisine: str
    price_level: int
    rating: float
    location: str | None
    lat: float | None
    lon: float | None
    user_scores: dict[str, float]          # each member's score (1-5)
    group_score: float
    fairness: float
    final_score: float
    explanation: str


class RecommendResponse(BaseModel):
    method: str
    alpha: float
    notes: list[str]                       # e.g. "Vegetarian-friendly restaurants only"
    recommendations: list[Recommendation]  # empty if no restaurant passes the hard constraints