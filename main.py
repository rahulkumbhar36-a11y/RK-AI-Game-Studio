
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import io
import zipfile
import re

app = FastAPI(
    title="RK AI Universal 3D Game Studio",
    description="Create and modify 3D game starter projects"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------
# REQUEST MODELS
# -----------------------------

class GameIdea(BaseModel):
    idea: str


class GameModifyRequest(BaseModel):
    idea: str
    modification: str


# -----------------------------
# HOME API
# -----------------------------

@app.get("/")
def home():
    return {
        "status": "online",
        "app": "RK AI Universal 3D Game Studio",
        "version": "0.2.0",
        "features": [
            "Game Idea Planner",
            "Game Modification Request",
            "Godot 3D Starter Project ZIP"
        ]
    }


# -----------------------------
# GAME TYPE DETECTION
# -----------------------------

def detect_game_type(idea):

    game = idea.lower()

    if any(word in game for word in [
        "car", "racing", "race", "vehicle"
    ]):
        return "3D Racing Game"

    elif any(word in game for word in [
        "football", "soccer", "cricket", "basketball"
    ]):
        return "3D Sports Game"

    elif any(word in game for word in [
        "city", "building", "town"
    ]):
        return "3D City Simulator"

    elif any(word in game for word in [
        "space", "planet", "galaxy"
    ]):
        return "3D Space Game"

    elif any(word in game for word in [
        "survival", "forest", "zombie"
    ]):
        return "3D Survival Game"

    elif any(word in game for word in [
        "adventure", "explore", "quest"
    ]):
        return "3D Adventure Game"

    else:
        return "Custom 3D Game"


# -----------------------------
# CREATE GAME API
# -----------------------------

@app.post("/create-game")
def create_game(data: GameIdea):

    idea = data.idea.strip()

    if not idea:
        return {
            "status": "error",
            "message": "Please enter a game idea"
        }

    game_type = detect_game_type(idea)

    return {
        "status": "success",
        "message": "Your game idea has been received!",
        "game_type": game_type,
        "original_idea": idea,
        "next_step": "A Godot 3D starter project can be generated."
    }


# -----------------------------
# MODIFY GAME API
# -----------------------------

@app.post("/modify-game")
def modify_game(data: GameModifyRequest):

    idea = data.idea.strip()
    modification = data.modification.strip()

    if not idea or not modification:
        return {
            "status": "error",
            "message": "Game idea and modification are required"
        }

    updated_idea = (
        idea + "\nGame modification: " + modification
    )

    return {
        "status": "success",
        "message": "Modification request received successfully!",
        "updated_idea": updated_idea,
        "game_type": detect_game_type(idea),
        "next_step": "The modification is prepared for the game generator."
    }


# -----------------------------
# DOWNLOAD GAME PROJECT API
# -----------------------------

@app.post("/download-project")
def download_project(data: GameIdea):

    idea = data.idea.strip()

    if not idea:
        return {
            "status": "error",
            "message": "Game idea is empty"
        }

    safe_name = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        idea[:35]
    ).strip("_") or "RK_3D_Game"

    project_file = """
config_version=5

[application]
config/name="RK AI 3D Game"
run/main_scene="res://main.tscn"

[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
"""

    scene_file = """
[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node3D"]
script = ExtResource("1")
"""

    game_script = '''
extends Node3D

var player: CharacterBody3D
var speed = 6.0
var gravity = 18.0

func _ready():
    create_world()

func create_world():

    var light = DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-50, -30, 0)
    add_child(light)

    var camera = Camera3D.new()
    camera.position = Vector3(0, 7, 11)
    camera.look_at(Vector3.ZERO, Vector3.UP)
    camera.current = true
    add_child(camera)

    var floor_body = StaticBody3D.new()
    add_child(floor_body)

    var floor_mesh = MeshInstance3D.new()
    var box = BoxMesh.new()
    box.size = Vector3(24, 0.5, 24)
    floor_mesh.mesh = box
    floor_body.add_child(floor_mesh)

    var floor_shape = CollisionShape3D.new()
    var shape = BoxShape3D.new()
    shape.size = Vector3(24, 0.5, 24)
    floor_shape.shape = shape
    floor_body.add_child(floor_shape)

    player = CharacterBody3D.new()
    player.position = Vector3(0, 1, 0)
    add_child(player)

    var player_mesh = MeshInstance3D.new()
    var capsule = CapsuleMesh.new()
    capsule.radius = 0.45
    capsule.height = 1.8
    player_mesh.mesh = capsule
    player.add_child(player_mesh)

    var player_shape = CollisionShape3D.new()
    var capsule_shape = CapsuleShape3D.new()
    capsule_shape.radius = 0.45
    capsule_shape.height = 1.8
    player_shape.shape = capsule_shape
    player.add_child(player_shape)

func _physics_process(delta):

    if player == null:
        return

    var input = Input.get_vector(
        "ui_left",
        "ui_right",
        "ui_up",
        "ui_down"
    )

    player.velocity.x = input.x * speed
    player.velocity.z = input.y * speed

    if not player.is_on_floor():
        player.velocity.y -= gravity * delta
    else:
        player.velocity.y = 0

    player.move_and_slide()
'''

    readme = f"""
RK AI UNIVERSAL 3D GAME STUDIO

Your game idea:
{idea}

This is an automatically generated Godot starter project.

Included:
- 3D world
- Floor
- Player character
- Camera
- Basic movement

HOW TO OPEN:

1. Install Godot 4.
2. Extract this ZIP file.
3. Open Godot Project Manager.
4. Import project.godot.
5. Open and run the project.

Movement: Arrow keys.

IMPORTANT:
This is a starter template, not a complete customized game.
"""

    memory_file = io.BytesIO()

    with zipfile.ZipFile(
        memory_file,
        "w",
        zipfile.ZIP_DEFLATED
    ) as zip_file:

        zip_file.writestr(
            f"{safe_name}/project.godot",
            project_file
        )

        zip_file.writestr(
            f"{safe_name}/main.tscn",
            scene_file
        )

        zip_file.writestr(
            f"{safe_name}/main.gd",
            game_script
        )

        zip_file.writestr(
            f"{safe_name}/README.txt",
            readme
        )

    memory_file.seek(0)

    return StreamingResponse(
        memory_file,
        media_type="application/zip",
        headers={
            "Content-Disposition":
            f'attachment; filename="{safe_name}.zip"'
        }
    )
    
    
        
