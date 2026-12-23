"""HITHarmony API.   Run from the project root:   uvicorn src.main:app --reload
Interactive docs:  http://127.0.0.1:8000/docs
"""
import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from .algorithms.preprocessing import load_restaurants

from . import database as db
from .schemas import (GroupCreate, GroupRecommendRequest, RecommendRequest, RecommendResponse)
from .service import dropdown_options, run_recommendation


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.df = load_restaurants(save=False)      # load and clean the dataset once
    db.init_db()
    yield


app = FastAPI(title="HITHarmony", description="Group restaurant recommendation API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173",     # Vite
                   "http://localhost:3000", "http://127.0.0.1:3000"],    # Create React App
    allow_methods=["*"],
    allow_headers=["*"],
)


def _users(models):
    return [u.model_dump(exclude_none=True) for u in models]


@app.get("/health")
def health(request: Request):
    return {"status": "ok", "restaurants": len(request.app.state.df)}


@app.get("/options")
def options(request: Request):
    """Cuisines, ambience types, etc. for the preference form."""
    return dropdown_options(request.app.state.df)


@app.post("/recommend", response_model=RecommendResponse)
def recommend(body: RecommendRequest, request: Request):
    """One-off recommendation. Nothing is saved."""
    return run_recommendation(request.app.state.df, _users(body.users),
                              body.method, body.alpha, body.top_k)


# ---------- saved groups ----------

@app.post("/groups", status_code=201)
def create_group(body: GroupCreate, conn: sqlite3.Connection = Depends(db.get_conn)):
    return db.create_group(conn, body.name, _users(body.users))


@app.get("/groups")
def list_groups(conn: sqlite3.Connection = Depends(db.get_conn)):
    return db.list_groups(conn)


@app.get("/groups/{group_id}")
def get_group(group_id: int, conn: sqlite3.Connection = Depends(db.get_conn)):
    group = db.get_group(conn, group_id)
    if not group:
        raise HTTPException(404, "Group not found")
    return group


@app.delete("/groups/{group_id}", status_code=204)
def delete_group(group_id: int, conn: sqlite3.Connection = Depends(db.get_conn)):
    if not db.delete_group(conn, group_id):
        raise HTTPException(404, "Group not found")


@app.post("/groups/{group_id}/recommend", response_model=RecommendResponse)
def recommend_for_group(group_id: int, request: Request,
                        body: GroupRecommendRequest = GroupRecommendRequest(),
                        conn: sqlite3.Connection = Depends(db.get_conn)):
    """Recommend for a saved group and keep the result in its history."""
    group = db.get_group(conn, group_id)
    if not group:
        raise HTTPException(404, "Group not found")
    result = run_recommendation(request.app.state.df, group["users"],
                                body.method, body.alpha, body.top_k)
    db.save_recommendation(conn, group_id, body.method, body.alpha, result)
    return result


@app.get("/groups/{group_id}/history")
def group_history(group_id: int, conn: sqlite3.Connection = Depends(db.get_conn)):
    if not db.get_group(conn, group_id):
        raise HTTPException(404, "Group not found")
    return db.get_history(conn, group_id)