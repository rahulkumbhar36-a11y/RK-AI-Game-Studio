
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(
    title="RK AI 3D Game Studio",
    description="AI Game Creator Backend"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GameIdea(BaseModel):
    idea: str

@app.get("/")
def home():
    return {
        "status": "online",
        "app": "RK AI 3D Game Studio"
    }

@app.post("/create-game")
def create_game(data: GameIdea):

    idea = data.idea.strip()

    if not idea:
        return {"error": "Please enter a game idea"}

    return {
        "status": "success",
        "game_idea": idea,
        "game_type": "3D",
        "message": "Your 3D game idea received!",
        "next_step": "AI game generation will be connected next."
    }
    
