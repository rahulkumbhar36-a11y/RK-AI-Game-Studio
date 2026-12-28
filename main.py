
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import io
import zipfile
import re

app = FastAPI(
    title="RK AI Universal 3D Game Studio",
    description="Generate Android-ready Godot 3D game starter projects",
    version="1.0.0"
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
# GAME DETECTION
# -----------------------------

def detect_game_type(idea):
    game = idea.lower()

    if any(x in game for x in [
        "endless runner", "runner", "running game",
        "subway runner", "obstacle runner"
    ]):
        return "3D Endless Runner"

    if any(x in game for x in [
        "racing", "race", "car", "vehicle"
    ]):
        return "3D Racing Game"

    if any(x in game for x in [
        "football", "soccer", "cricket", "basketball"
    ]):
        return "3D Sports Game"

    if any(x in game for x in [
        "city", "building", "town"
    ]):
        return "3D City Simulator"

    if any(x in game for x in [
        "space", "planet", "galaxy"
    ]):
        return "3D Space Game"

    if any(x in game for x in [
        "survival", "forest", "zombie"
    ]):
        return "3D Survival Game"

    if any(x in game for x in [
        "adventure", "explore", "quest"
    ]):
        return "3D Adventure Game"

    return "Custom 3D Game"


# -----------------------------
# GAME DESIGN PLANNER
# -----------------------------

def create_game_plan(idea):
    game_type = detect_game_type(idea)

    return {
        "game_type": game_type,
        "engine": "Godot 4",
        "dimension": "3D",
        "platform": "Android compatible",
        "features": [
            "3D player",
            "Third person camera",
            "Mobile touch controls",
            "Jump",
            "Slide",
            "Obstacles",
            "Coins",
            "Score system"
        ],
        "template": "RK 3D Runner Starter"
    }


# -----------------------------
# HOME
# -----------------------------

@app.get("/")
def home():
    return {
        "status": "online",
        "app": "RK AI Universal 3D Game Studio",
        "version": "1.0.0",
        "features": [
            "Smart Game Detection",
            "Game Idea Planner",
            "Game Modification API",
            "Godot 3D Runner Generator",
            "Android Touch Controls",
            "Camera Following",
            "Coins and Obstacles",
            "ZIP Project Download"
        ]
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# -----------------------------
# CREATE GAME
# -----------------------------

@app.post("/create-game")
def create_game(data: GameIdea):
    idea = data.idea.strip()

    if not idea:
        raise HTTPException(
            status_code=400,
            detail="Please enter a game idea"
        )

    return {
        "status": "success",
        "message": "Game design created successfully",
        "original_idea": idea,
        "plan": create_game_plan(idea)
    }


# -----------------------------
# MODIFY GAME
# -----------------------------

@app.post("/modify-game")
def modify_game(data: GameModifyRequest):
    idea = data.idea.strip()
    modification = data.modification.strip()

    if not idea or not modification:
        raise HTTPException(
            status_code=400,
            detail="Game idea and modification are required"
        )

    updated_idea = (
        idea + "\nModification: " + modification
    )

    return {
        "status": "success",
        "updated_idea": updated_idea,
        "plan": create_game_plan(updated_idea)
    }


# -----------------------------
# GODOT PROJECT FILES
# -----------------------------

def get_project_file():
    return '''
config_version=5

[application]
config/name="RK AI 3D Runner"
run/main_scene="res://main.tscn"

[display]
window/size/viewport_width=1280
window/size/viewport_height=720
window/stretch/mode="canvas_items"

[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
textures/default_filters/use_nearest_mipmap_filter=false
'''


def get_scene_file():
    return '''
[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node3D"]
script = ExtResource("1")
'''


def get_game_script():
    return r'''
extends Node3D

var player
var camera
var score_label
var game_over_label

var speed = 9.0
var gravity = 22.0
var jump_power = 9.0

var lane = 0
var lane_width = 3.0
var score = 0
var game_over = false

var slide_timer = 0.0
var normal_height = 1.8
var sliding = false

var randomizer = RandomNumberGenerator.new()


func _ready():
    randomizer.randomize()
    create_world()
    create_player()
    create_camera()
    create_ui()
    create_objects()


func create_world():

    var light = DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-45, -30, 0)
    light.light_energy = 1.5
    add_child(light)

    var environment = WorldEnvironment.new()
    var env = Environment.new()
    env.background_mode = Environment.BG_SKY
    env.sky = Sky.new()
    env.sky.sky_material = ProceduralSkyMaterial.new()
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color(0.55, 0.65, 0.85)
    environment.environment = env
    add_child(environment)

    var floor_body = StaticBody3D.new()
    floor_body.name = "Road"
    add_child(floor_body)

    var floor_mesh = MeshInstance3D.new()
    var box = BoxMesh.new()
    box.size = Vector3(10, 0.5, 220)
    floor_mesh.mesh = box

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(0.12, 0.14, 0.18)
    floor_mesh.material_override = material
    floor_body.add_child(floor_mesh)

    var floor_shape = CollisionShape3D.new()
    var shape = BoxShape3D.new()
    shape.size = Vector3(10, 0.5, 220)
    floor_shape.shape = shape
    floor_body.add_child(floor_shape)

    floor_body.position.z = -90

    for x in [-1.5, 1.5]:
        var line = MeshInstance3D.new()
        var line_mesh = BoxMesh.new()
        line_mesh.size = Vector3(0.08, 0.03, 220)
        line.mesh = line_mesh
        line.position = Vector3(x, 0.27, -90)

        var line_material = StandardMaterial3D.new()
        line_material.albedo_color = Color.WHITE
        line.material_override = line_material
        add_child(line)


func create_player():

    player = CharacterBody3D.new()
    player.name = "Player"
    player.position = Vector3(0, 0, 0)
    add_child(player)

    var mesh = MeshInstance3D.new()
    mesh.name = "PlayerMesh"

    var capsule = CapsuleMesh.new()
    capsule.radius = 0.45
    capsule.height = normal_height
    mesh.mesh = capsule
    mesh.position.y = 0.9

    var player_material = StandardMaterial3D.new()
    player_material.albedo_color = Color(0.1, 0.55, 1.0)
    player_material.metallic = 0.2
    mesh.material_override = player_material

    player.add_child(mesh)

    var collision = CollisionShape3D.new()
    collision.name = "PlayerCollision"

    var collision_shape = CapsuleShape3D.new()
    collision_shape.radius = 0.45
    collision_shape.height = normal_height

    collision.shape = collision_shape
    collision.position.y = 0.9
    player.add_child(collision)


func create_camera():

    camera = Camera3D.new()
    camera.position = Vector3(0, 5, 9)
    camera.fov = 75
    add_child(camera)
    camera.current = true


func create_ui():

    var layer = CanvasLayer.new()
    add_child(layer)

    score_label = Label.new()
    score_label.text = "SCORE: 0"
    score_label.position = Vector2(25, 25)
    score_label.add_theme_font_size_override("font_size", 30)
    layer.add_child(score_label)

    game_over_label = Label.new()
    game_over_label.text = ""
    game_over_label.set_anchors_preset(Control.PRESET_CENTER)
    game_over_label.add_theme_font_size_override("font_size", 42)
    layer.add_child(game_over_label)

    create_button(layer, "LEFT", 0.03, 0.82, 0.15, 0.12, move_left)
    create_button(layer, "RIGHT", 0.20, 0.82, 0.15, 0.12, move_right)
    create_button(layer, "JUMP", 0.76, 0.82, 0.20, 0.12, jump)
    create_button(layer, "SLIDE", 0.76, 0.68, 0.20, 0.11, slide)


func create_button(layer, title, left, top, right, bottom, action):

    var button = Button.new()
    button.text = title

    button.anchor_left = left
    button.anchor_top = top
    button.anchor_right = right
    button.anchor_bottom = bottom

    button.offset_left = 0
    button.offset_top = 0
    button.offset_right = 0
    button.offset_bottom = 0

    button.add_theme_font_size_override("font_size", 22)
    button.pressed.connect(action)

    layer.add_child(button)


func create_objects():

    for i in range(1, 35):

        var z = -float(i) * 5.5
        var selected_lane = randomizer.randi_range(-1, 1)

        if i % 3 == 0:
            create_coin(
                Vector3(selected_lane * lane_width, 1.2, z)
            )
        else:
            create_obstacle(
                Vector3(selected_lane * lane_width, 0.8, z)
            )


func create_obstacle(pos):

    var obstacle = StaticBody3D.new()
    obstacle.name = "Obstacle"
    obstacle.position = pos
    add_child(obstacle)

    var mesh = MeshInstance3D.new()
    var box = BoxMesh.new()
    box.size = Vector3(1.3, 1.6, 1.1)
    mesh.mesh = box

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(1.0, 0.15, 0.08)
    mesh.material_override = material

    obstacle.add_child(mesh)

    var collision = CollisionShape3D.new()
    var shape = BoxShape3D.new()
    shape.size = Vector3(1.3, 1.6, 1.1)
    collision.shape = shape
    obstacle.add_child(collision)


func create_coin(pos):

    var coin = Area3D.new()
    coin.position = pos
    coin.name = "Coin"
    add_child(coin)

    var mesh = MeshInstance3D.new()
    var cylinder = CylinderMesh.new()
    cylinder.top_radius = 0.4
    cylinder.bottom_radius = 0.4
    cylinder.height = 0.12
    mesh.mesh = cylinder
    mesh.rotation.x = deg_to_rad(90)

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(1, 0.8, 0.05)
    material.metallic = 0.7
    mesh.material_override = material

    coin.add_child(mesh)

    var collision = CollisionShape3D.new()
    var sphere = SphereShape3D.new()
    sphere.radius = 0.8
    collision.shape = sphere
    coin.add_child(collision)

    coin.body_entered.connect(
        func(body):
            if body == player:
                score += 10
                score_label.text = "SCORE: " + str(score)
                coin.queue_free()
    )


func move_left():

    if not game_over:
        lane = max(-1, lane - 1)


func move_right():

    if not game_over:
        lane = min(1, lane + 1)


func jump():

    if not game_over and player.is_on_floor():
        player.velocity.y = jump_power


func slide():

    if game_over or sliding:
        return

    sliding = true
    slide_timer = 0.8

    var collision = player.get_node("PlayerCollision")
    collision.shape.height = 1.0
    collision.position.y = 0.5

    player.get_node("PlayerMesh").scale.y = 0.55


func _physics_process(delta):

    if game_over:
        return

    if not player.is_on_floor():
        player.velocity.y -= gravity * delta
    else:
        player.velocity.y = 0

    player.velocity.z = -speed

    var target_x = lane * lane_width

    player.velocity.x = (target_x - player.position.x) * 9.0

    player.move_and_slide()

    for i in range(player.get_slide_collision_count()):
        var collision = player.get_slide_collision(i)
        if collision.get_collider().name == "Obstacle":
            end_game()
            return

    if sliding:
        slide_timer -= delta

        if slide_timer <= 0:
            sliding = false
            var shape = player.get_node("PlayerCollision")
            shape.shape.height = normal_height
            shape.position.y = 0.9
            player.get_node("PlayerMesh").scale.y = 1.0

    camera.position = player.position + Vector3(0, 5, 9)
    camera.look_at(player.position + Vector3(0, 1, -5), Vector3.UP)

    score += int(speed * delta)
    score_label.text = "SCORE: " + str(score)


func end_game():

    game_over = true
    game_over_label.text = "GAME OVER\nSCORE: " + str(score)


func _unhandled_input(event):

    if event is InputEventKey and event.pressed:
        if event.keycode == KEY_LEFT:
            move_left()
        elif event.keycode == KEY_RIGHT:
            move_right()
        elif event.keycode == KEY_SPACE:
            jump()
        elif event.keycode == KEY_DOWN:
            slide()
'''


# -----------------------------
# DOWNLOAD PROJECT
# -----------------------------

@app.post("/download-project")
def download_project(data: GameIdea):

    idea = data.idea.strip()

    if not idea:
        raise HTTPException(
            status_code=400,
            detail="Game idea cannot be empty"
        )

    safe_name = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        idea[:35]
    ).strip("_") or "RK_3D_Game"

    files = {
        "project.godot": get_project_file(),
        "main.tscn": get_scene_file(),
        "main.gd": get_game_script(),
        "README.txt": f"""
RK AI GAME STUDIO V1.0

Game idea:
{idea}

Generated project:
Godot 4 - 3D Endless Runner Starter

Features:
- 3D player capsule
- Third person camera following
- Android touch buttons
- Keyboard controls
- Jump and slide
- Obstacles
- Collectible coins
- Score system
- Game over detection

HOW TO RUN:

1. Extract this ZIP.
2. Open Godot 4.
3. Select Import.
4. Choose project.godot.
5. Run the main scene.

IMPORTANT:

This is a procedural 3D starter game.
The player is a placeholder capsule, not a realistic
human model. Other game genres and advanced AI assets
require additional generator modules.

Android export requires Godot Android export templates
and the required Android build tools.
"""
    }

    memory_file = io.BytesIO()

    try:
        with zipfile.ZipFile(
            memory_file,
            "w",
            zipfile.ZIP_DEFLATED
        ) as archive:

            for filename, content in files.items():
                archive.writestr(
                    f"{safe_name}/{filename}",
                    content
                )

        memory_file.seek(0)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Project generation failed: {str(error)}"
        )

    return StreamingResponse(
        memory_file,
        media_type="application/zip",
        headers={
            "Content-Disposition":
            f'attachment; filename="{safe_name}.zip"'
        }
    )
    
