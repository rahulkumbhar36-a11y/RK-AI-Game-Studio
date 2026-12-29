from fastapi import FastAPI, HTTPException, UploadFile, File, Header
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path
from typing import Optional
import tempfile
import zipfile
import re
import json
import os
import urllib.request
import urllib.error
import secrets


app = FastAPI(
    title="RK AI Universal 3D Game Studio",
    version="5.0.0",
    description="3D game generation, Android APK build and delivery platform"
)


# ==========================================
# APK STORAGE
# ==========================================

APK_FOLDER = Path("/tmp/rk_ai_game_apks")
APK_FOLDER.mkdir(parents=True, exist_ok=True)

APK_FILE = APK_FOLDER / "RK-Generated-Game.apk"
APK_STATUS_FILE = APK_FOLDER / "build_status.json"


def save_build_status(status: str, message: str):

    APK_STATUS_FILE.write_text(
        json.dumps({
            "status": status,
            "message": message,
            "apk_available": APK_FILE.exists()
        }),
        encoding="utf-8"
    )


# ==========================================
# REQUEST MODELS
# ==========================================

class GameSettings(BaseModel):
    player_color: str = "#168CFF"
    obstacle_color: str = "#FF3030"
    coin_color: str = "#FFD700"
    environment: str = "default"

    game_speed: float = Field(default=12.0, ge=3, le=35)
    difficulty: str = "normal"

    player_scale: float = Field(default=1.0, ge=0.5, le=2.0)
    obstacle_density: int = Field(default=5, ge=1, le=15)
    coin_density: int = Field(default=5, ge=1, le=15)
    jump_height: float = Field(default=9.0, ge=4, le=16)


class GameRequest(BaseModel):
    idea: str
    game_type: str = "auto"
    settings: GameSettings = Field(default_factory=GameSettings)


# ==========================================
# GAME TYPE DETECTION
# ==========================================

def detect_game_type(idea: str, requested: str = "auto"):

    requested = requested.lower().strip()

    if requested in ["runner", "racing", "space"]:
        return requested

    text = idea.lower()

    if any(word in text for word in [
        "space", "spaceship", "rocket", "galaxy",
        "planet", "astronaut", "cosmic", "star"
    ]):
        return "space"

    if any(word in text for word in [
        "racing", "race car", "car game", "vehicle",
        "driving", "drift", "track", "bike", "motorcycle"
    ]):
        return "racing"

    return "runner"


def make_project_name(idea: str):

    name = re.sub(r"[^a-zA-Z0-9]+", "_", idea)
    name = name.strip("_")

    return name[:45] or "RK_3D_Game"


def clean_color(value: str, default: str):

    if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return value

    return default


# ==========================================
# TEXT BASED GAME EDITING
# ==========================================

def apply_text_edits(idea: str, settings: GameSettings):

    text = idea.lower()
    data = settings.model_dump()

    colors = {
        "red": "#FF3030",
        "blue": "#168CFF",
        "green": "#00D878",
        "yellow": "#FFD700",
        "purple": "#A855F7",
        "white": "#FFFFFF",
        "black": "#202020",
        "orange": "#FF8800"
    }

    for name, color in colors.items():
        if f"player {name}" in text or f"{name} player" in text:
            data["player_color"] = color

    if "very fast" in text or "increase speed" in text:
        data["game_speed"] = min(30, data["game_speed"] + 5)

    elif "slow" in text or "decrease speed" in text:
        data["game_speed"] = max(3, data["game_speed"] - 4)

    if "easy" in text:
        data["difficulty"] = "easy"
        data["obstacle_density"] = 3

    elif "hard" in text:
        data["difficulty"] = "hard"
        data["obstacle_density"] = 9

    if "more coins" in text:
        data["coin_density"] = 12

    elif "fewer coins" in text:
        data["coin_density"] = 2

    if "more obstacles" in text:
        data["obstacle_density"] = 12

    elif "fewer obstacles" in text:
        data["obstacle_density"] = 2

    if "night" in text:
        data["environment"] = "night"

    elif "city" in text:
        data["environment"] = "city"

    elif "forest" in text:
        data["environment"] = "forest"

    return GameSettings(**data)


# ==========================================
# GODOT GAME SCRIPT GENERATOR
# ==========================================

def generate_gdscript(game_type: str, settings: GameSettings):

    data = settings.model_dump()

    player_color = clean_color(data["player_color"], "#168CFF")
    obstacle_color = clean_color(data["obstacle_color"], "#FF3030")
    coin_color = clean_color(data["coin_color"], "#FFD700")

    return f'''
extends Node3D

const GAME_TYPE = {json.dumps(game_type)}
const PLAYER_COLOR = Color("{player_color}")
const OBSTACLE_COLOR = Color("{obstacle_color}")
const COIN_COLOR = Color("{coin_color}")

var game_speed = {data["game_speed"]}
var difficulty = {json.dumps(data["difficulty"])}
var environment_type = {json.dumps(data["environment"])}

var obstacle_density = {data["obstacle_density"]}
var coin_density = {data["coin_density"]}
var jump_height = {data["jump_height"]}
var player_scale = {data["player_scale"]}

var player
var camera
var score_label
var message_label

var score = 0
var game_over = false
var spawn_timer = 0.0

var held = {{
    "left": false,
    "right": false,
    "up": false,
    "down": false,
    "jump": false
}}

var obstacles = []
var coins = []

var rng = RandomNumberGenerator.new()


func _ready():

    rng.randomize()
    create_environment()
    create_player()
    create_camera()
    create_ui()

    for i in range(8):
        spawn_object(-25.0 - i * 12.0)


func create_environment():

    var world = WorldEnvironment.new()
    var env = Environment.new()

    env.background_mode = Environment.BG_COLOR

    if environment_type == "night":
        env.background_color = Color(0.005, 0.008, 0.04)
    elif environment_type == "city":
        env.background_color = Color(0.12, 0.15, 0.22)
    else:
        env.background_color = Color(0.08, 0.15, 0.2)

    world.environment = env
    add_child(world)

    var floor_body = StaticBody3D.new()
    add_child(floor_body)

    var ground = MeshInstance3D.new()
    var ground_mesh = BoxMesh.new()

    ground_mesh.size = Vector3(12, 1, 500)
    ground.mesh = ground_mesh
    ground.position = Vector3(0, -0.5, -180)

    floor_body.add_child(ground)

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(0.12, 0.14, 0.18)
    ground.material_override = material

    var collision = CollisionShape3D.new()
    var shape = BoxShape3D.new()

    shape.size = Vector3(12, 1, 500)
    collision.shape = shape
    collision.position = Vector3(0, -0.5, -180)

    floor_body.add_child(collision)

    for i in range(50):

        var mark = MeshInstance3D.new()
        var mesh = BoxMesh.new()

        mesh.size = Vector3(0.12, 0.04, 2)
        mark.mesh = mesh
        mark.position = Vector3(0, 0.03, -i * 8.0)

        add_child(mark)


func create_player():

    player = CharacterBody3D.new()
    player.name = "Player"
    add_child(player)

    var collision = CollisionShape3D.new()
    var capsule = CapsuleShape3D.new()

    capsule.radius = 0.45 * player_scale
    capsule.height = 1.8 * player_scale

    collision.shape = capsule
    collision.position.y = 0.9 * player_scale

    player.add_child(collision)

    var body = MeshInstance3D.new()

    if GAME_TYPE == "racing":

        var mesh = BoxMesh.new()
        mesh.size = Vector3(1.8, 0.8, 3.0)
        body.mesh = mesh
        body.position.y = 0.65

    elif GAME_TYPE == "space":

        var mesh = BoxMesh.new()
        mesh.size = Vector3(1.2, 0.5, 2.4)
        body.mesh = mesh
        body.position.y = 1.0

    else:

        var mesh = CapsuleMesh.new()
        mesh.radius = 0.4
        mesh.height = 1.4
        body.mesh = mesh
        body.position.y = 1.0

    body.scale = Vector3.ONE * player_scale

    var material = StandardMaterial3D.new()
    material.albedo_color = PLAYER_COLOR

    body.material_override = material
    player.add_child(body)


func create_camera():

    camera = Camera3D.new()
    add_child(camera)

    camera.current = true
    camera.position = Vector3(0, 6, 10)
    camera.look_at(Vector3.ZERO, Vector3.UP)


func create_ui():

    var layer = CanvasLayer.new()
    add_child(layer)

    score_label = Label.new()
    score_label.text = "SCORE: 0"
    score_label.position = Vector2(20, 20)
    score_label.add_theme_font_size_override("font_size", 26)
    layer.add_child(score_label)

    message_label = Label.new()
    message_label.position = Vector2(20, 60)
    message_label.add_theme_font_size_override("font_size", 24)
    layer.add_child(message_label)

    var controls = HBoxContainer.new()

    controls.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
    controls.offset_left = 5
    controls.offset_right = -5
    controls.offset_top = -85
    controls.offset_bottom = -5
    controls.alignment = BoxContainer.ALIGNMENT_CENTER

    layer.add_child(controls)

    add_control(controls, "LEFT", "left")

    if GAME_TYPE == "runner":
        add_control(controls, "JUMP", "jump")
        add_control(controls, "SLIDE", "down")

    elif GAME_TYPE == "racing":
        add_control(controls, "BRAKE", "down")
        add_control(controls, "ACCEL", "up")

    else:
        add_control(controls, "UP", "up")
        add_control(controls, "DOWN", "down")

    add_control(controls, "RIGHT", "right")

    var restart = Button.new()
    restart.text = "RESTART"
    restart.position = Vector2(20, 105)
    restart.pressed.connect(restart_game)

    layer.add_child(restart)


func add_control(parent, title, action):

    var button = Button.new()
    button.text = title
    button.custom_minimum_size = Vector2(70, 60)

    button.button_down.connect(
        func():
            held[action] = true
    )

    button.button_up.connect(
        func():
            held[action] = false
    )

    parent.add_child(button)


func _physics_process(delta):

    if game_over:
        return

    var horizontal = 0.0

    if held["left"]:
        horizontal -= 1.0

    if held["right"]:
        horizontal += 1.0

    if GAME_TYPE == "runner":
        update_runner(delta, horizontal)

    elif GAME_TYPE == "racing":
        update_racing(delta, horizontal)

    else:
        update_space(delta, horizontal)

    update_world(delta)
    check_objects()


func update_runner(delta, horizontal):

    player.velocity.x = horizontal * 8.0
    player.velocity.z = 0

    if not player.is_on_floor():
        player.velocity.y -= 22.0 * delta

    if held["jump"] and player.is_on_floor():
        player.velocity.y = jump_height

    player.position.x = clamp(player.position.x, -4.0, 4.0)

    player.move_and_slide()


func update_racing(delta, horizontal):

    player.velocity.x = horizontal * 11.0
    player.velocity.z = 0

    player.position.x = clamp(player.position.x, -4.5, 4.5)

    player.move_and_slide()


func update_space(delta, horizontal):

    var vertical = 0.0

    if held["up"]:
        vertical += 1.0

    if held["down"]:
        vertical -= 1.0

    player.velocity = Vector3(
        horizontal * 9.0,
        vertical * 7.0,
        0
    )

    player.position.x = clamp(player.position.x, -9.0, 9.0)
    player.position.y = clamp(player.position.y, -3.0, 8.0)

    player.move_and_slide()


func update_world(delta):

    spawn_timer -= delta

    if spawn_timer <= 0:

        spawn_object(-50.0)
        spawn_timer = max(0.4, 2.0 / float(obstacle_density))

    camera.global_position = camera.global_position.lerp(
        player.global_position + Vector3(0, 5, 9),
        delta * 4.0
    )

    camera.look_at(player.global_position, Vector3.UP)

    score += int(game_speed * delta)
    score_label.text = "SCORE: " + str(score)


func spawn_object(z_position):

    var x_position = rng.randf_range(-3.5, 3.5)

    if GAME_TYPE == "space":
        x_position = rng.randf_range(-8.0, 8.0)

    var obj = MeshInstance3D.new()
    var mesh = BoxMesh.new()

    mesh.size = Vector3(1.2, 1.5, 1.2)

    obj.mesh = mesh
    obj.position = Vector3(x_position, 0.8, z_position)

    var material = StandardMaterial3D.new()
    material.albedo_color = OBSTACLE_COLOR

    obj.material_override = material

    add_child(obj)
    obstacles.append(obj)

    if rng.randf() < float(coin_density) / 15.0:
        spawn_coin(x_position, z_position - 5.0)


func spawn_coin(x_position, z_position):

    var coin = MeshInstance3D.new()
    var mesh = SphereMesh.new()

    mesh.radius = 0.35
    coin.mesh = mesh

    coin.position = Vector3(x_position, 1.2, z_position)

    var material = StandardMaterial3D.new()
    material.albedo_color = COIN_COLOR

    coin.material_override = material

    add_child(coin)
    coins.append(coin)


func check_objects():

    for obj in obstacles.duplicate():

        if not is_instance_valid(obj):
            obstacles.erase(obj)
            continue

        obj.position.z += game_speed * get_physics_process_delta_time()

        if player.global_position.distance_to(obj.global_position) < 1.4:
            end_game()
            return

        if obj.position.z > 15:
            obstacles.erase(obj)
            obj.queue_free()

    for coin in coins.duplicate():

        if not is_instance_valid(coin):
            coins.erase(coin)
            continue

        coin.position.z += game_speed * get_physics_process_delta_time()

        if player.global_position.distance_to(coin.global_position) < 1.5:

            score += 50
            coins.erase(coin)
            coin.queue_free()

        elif coin.position.z > 15:

            coins.erase(coin)
            coin.queue_free()


func end_game():

    game_over = true
    message_label.text = "GAME OVER! SCORE: " + str(score)


func restart_game():

    get_tree().reload_current_scene()
'''


# ==========================================
# GODOT PROJECT BUILDER
# ==========================================


def build_project(request: GameRequest, output_folder: Path):

    game_type = detect_game_type(request.idea, request.game_type)
    project_name = make_project_name(request.idea)

    output_folder.mkdir(parents=True, exist_ok=True)

    (output_folder / "project.godot").write_text(
        f'''config_version=5

[application]
config/name="{project_name}"
run/main_scene="res://main.tscn"

[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
textures/vram_compression/import_etc2_astc=true
''',
        encoding="utf-8"
    )

    (output_folder / "main.tscn").write_text(
        '''[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node3D"]
script = ExtResource("1")
''',
        encoding="utf-8"
    )

    script = generate_gdscript(game_type, request.settings)

    (output_folder / "main.gd").write_text(
        script,
        encoding="utf-8"
    )

    (output_folder / "README.txt").write_text(
        f'''RK AI UNIVERSAL 3D GAME STUDIO V5.1

Game idea:
{request.idea}

Game type:
{game_type}

Engine:
Godot 4.8

Features:
- Procedural 3D game
- Player model
- Follow camera
- Mobile touch controls
- Score system
- Obstacles
- Collectible coins
- Restart system
- Android ETC2/ASTC texture compression

Settings:
{request.settings.model_dump_json(indent=2)}

Open this project using Godot 4.8.
Import and test before publishing.
''',
        encoding="utf-8"
    )

    return project_name, game_type
    


# ==========================================
# ZIP CREATOR
# ==========================================

def create_project_zip(request: GameRequest):

    temp_dir = Path(tempfile.mkdtemp(prefix="rk_game_"))
    project_dir = temp_dir / "project"

    project_name, game_type = build_project(request, project_dir)

    zip_path = temp_dir / f"{project_name}.zip"

    with zipfile.ZipFile(
        zip_path,
        "w",
        zipfile.ZIP_DEFLATED
    ) as archive:

        for file_path in project_dir.rglob("*"):

            if file_path.is_file():

                archive.write(
                    file_path,
                    arcname=file_path.relative_to(project_dir)
                )

    return zip_path, project_name, game_type


# ==========================================
# BASIC API
# ==========================================

@app.get("/")
def home():

    return {
        "service": "RK AI Universal 3D Game Studio",
        "version": "5.0.0",
        "engine": "Godot 4.8",
        "status": "online",
        "generators": ["Runner 3D", "Racing 3D", "Space 3D"],
        "features": [
            "Game generation",
            "Text editing",
            "Settings editing",
            "Project ZIP export",
            "GitHub APK build trigger",
            "APK upload and download",
            "Build status"
        ]
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "version": "5.0.0"
    }


# ==========================================
# CREATE GAME
# ==========================================

@app.post("/create-game")
def create_game(request: GameRequest):

    if not request.idea.strip():
        raise HTTPException(status_code=400, detail="Game idea is required")

    game_type = detect_game_type(request.idea, request.game_type)

    return {
        "success": True,
        "game_name": make_project_name(request.idea),
        "game_type": game_type,
        "engine": "Godot 4.8",
        "message": "Game configuration created successfully.",
        "download_endpoint": "/download-project",
        "settings": request.settings.model_dump()
    }


# ==========================================
# MODIFY GAME
# ==========================================

@app.post("/modify-game")
def modify_game(request: GameRequest):

    if not request.idea.strip():
        raise HTTPException(
            status_code=400,
            detail="Modification instructions are required"
        )

    updated_settings = apply_text_edits(request.idea, request.settings)

    game_type = detect_game_type(request.idea, request.game_type)

    return {
        "success": True,
        "game_type": game_type,
        "message": "Game settings updated.",
        "updated_settings": updated_settings.model_dump(),
        "download_endpoint": "/download-project"
    }


# ==========================================
# PROJECT ZIP DOWNLOAD
# ==========================================

@app.post("/download-project")
def download_project(request: GameRequest):

    if not request.idea.strip():
        raise HTTPException(status_code=400, detail="Game idea is required")

    zip_path, project_name, game_type = create_project_zip(request)

    return FileResponse(
        path=str(zip_path),
        filename=f"{project_name}.zip",
        media_type="application/zip"
    )


# ==========================================
# START GITHUB APK BUILD
# ==========================================

@app.post("/start-build")
def start_build(request: GameRequest):

    if not request.idea.strip():
        raise HTTPException(status_code=400, detail="Game idea is required")

    github_token = os.getenv("GH_TOKEN")

    if not github_token:
        raise HTTPException(
            status_code=500,
            detail="GitHub token is not configured."
        )

    url = (
        "https://api.github.com/repos/"
        "rahulkumbhar36-a11y/RK-AI-Game-Studio/"
        "actions/workflows/android-build.yml/dispatches"
    )

    payload = {
        "ref": "main",
        "inputs": {
            "idea": request.idea,
            "game_type": detect_game_type(
                request.idea,
                request.game_type
            )
        }
    }

    data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {github_token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:

        with urllib.request.urlopen(req, timeout=30) as response:

            if response.status == 204:

                save_build_status(
                    "building",
                    "GitHub has accepted the APK build request."
                )

                return {
                    "success": True,
                    "message": "GitHub APK build started.",
                    "game_type": payload["inputs"]["game_type"]
                }

            raise HTTPException(
                status_code=502,
                detail="Unexpected GitHub response."
            )

    except urllib.error.HTTPError as error:

        detail = error.read().decode("utf-8", errors="replace")

        raise HTTPException(
            status_code=error.code,
            detail=detail
        )

    except urllib.error.URLError as error:

        raise HTTPException(
            status_code=502,
            detail=f"GitHub connection failed: {error}"
        )


# ==========================================
# APK UPLOAD FROM GITHUB
# ==========================================

@app.post("/upload-apk")
async def upload_apk(
    file: UploadFile = File(...),
    x_upload_token: str = Header(default="")
):

    upload_token = os.getenv("APK_UPLOAD_TOKEN")

    if not upload_token:
        raise HTTPException(
            status_code=500,
            detail="APK upload token is not configured."
        )

    if not secrets.compare_digest(x_upload_token, upload_token):
        raise HTTPException(
            status_code=401,
            detail="Invalid upload token."
        )

    if not file.filename or not file.filename.lower().endswith(".apk"):
        raise HTTPException(
            status_code=400,
            detail="Only APK files are accepted."
        )

    temp_file = APK_FOLDER / "upload.tmp"

    try:

        total_size = 0
        max_size = 200 * 1024 * 1024

        with temp_file.open("wb") as destination:

            while True:

                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > max_size:
                    raise HTTPException(
                        status_code=413,
                        detail="APK exceeds the 200 MB upload limit."
                    )

                destination.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded APK is empty."
            )

        temp_file.replace(APK_FILE)

        save_build_status(
            "completed",
            "APK uploaded successfully."
        )

        return {
            "success": True,
            "message": "APK delivered successfully.",
            "download_endpoint": "/download-apk"
        }

    except HTTPException:
        temp_file.unlink(missing_ok=True)
        raise

    except Exception as error:

        temp_file.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail=f"APK upload failed: {error}"
        )

    finally:
        await file.close()


# ==========================================
# APK BUILD STATUS
# ==========================================

@app.get("/build-status")
def get_build_status():

    if not APK_STATUS_FILE.exists():

        return {
            "status": "waiting",
            "apk_available": False,
            "message": "No APK build has been delivered yet."
        }

    try:

        data = json.loads(
            APK_STATUS_FILE.read_text(encoding="utf-8")
        )

        data["apk_available"] = APK_FILE.exists()

        return data

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to read build status."
        )


# ==========================================
# APK DOWNLOAD
# ==========================================

@app.get("/download-apk")
def download_apk():

    if not APK_FILE.exists():

        raise HTTPException(
            status_code=404,
            detail="APK is not available yet."
        )

    return FileResponse(
        path=str(APK_FILE),
        filename="RK-Generated-Game.apk",
        media_type="application/vnd.android.package-archive"
    )


# ==========================================
# EXPORT STATUS
# ==========================================

@app.get("/export-status")
def export_status():

    return {
        "apk_export": "available" if APK_FILE.exists() else "waiting_for_build",
        "aab_export": "not_configured",
        "project_zip": "available",
        "apk_download_endpoint": "/download-apk",
        "build_status_endpoint": "/build-status"
    }
