
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(
    title="RK AI Universal 3D Game Studio"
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
        "app": "RK AI Universal 3D Game Studio"
    }

@app.post("/create-game")
def create_game(data: GameIdea):

    idea = data.idea.strip()

    if not idea:
        return {
            "status": "error",
            "message": "Please enter a game idea",
            "next_step": "Write your game idea"
        }

    game = idea.lower()

    if any(word in game for word in ["car", "racing", "race"]):
        game_type = "3D Racing Game"

    elif any(word in game for word in ["football", "soccer"]):
        game_type = "3D Sports Game"

    elif any(word in game for word in ["city", "building"]):
        game_type = "3D City Simulator"

    elif any(word in game for word in ["space", "planet"]):
        game_type = "3D Space Game"

    elif any(word in game for word in ["survival", "forest"]):
        game_type = "3D Survival Game"

    elif any(word in game for word in ["adventure", "explore"]):
        game_type = "3D Adventure Game"

    else:
        game_type = "Custom 3D Game"

    return {
        "status": "success",
        "message": "Your game idea has been received!",
        "game_type": game_type,
        "original_idea": idea,
        "next_step": "Game design planning is ready. Actual 3D game generation is the next development stage."
    }
    
