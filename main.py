
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import io
import zipfile
import re

app = FastAPI(
    title="RK AI Universal 3D Game Studio",
    description="RK AI Godot 4.8 3D Game Generator",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


class GameIdea(BaseModel):
    idea: str


class GameModifyRequest(BaseModel):
    idea: str
    modification: str


def detect_game_type(idea):
    game = idea.lower()

    if any(x in game for x in [
        "runner", "running", "endless runner", "subway"
    ]):
        return "3D Endless Runner"

    if any(x in game for x in ["racing", "race", "car"]):
        return "3D Racing Game"

    if any(x in game for x in [
        "football", "soccer", "cricket", "basketball"
    ]):
        return "3D Sports Game"

    if any(x in game for x in ["city", "building", "town"]):
        return "3D City Simulator"

    if any(x in game for x in ["space", "planet", "galaxy"]):
        return "3D Space Game"

    if any(x in game for x in ["survival", "forest", "zombie"]):
        return "3D Survival Game"

    if any(x in game for x in ["adventure", "explore", "quest"]):
        return "3D Adventure Game"

    return "Custom 3D Game"


def create_game_plan(idea):
    return {
        "game_type": detect_game_type(idea),
        "engine": "Godot 4.8",
        "dimension": "3D",
        "platform": "Android and Desktop",
        "features": [
            "3D procedural human-style player",
            "Third person camera",
            "Three lane movement",
            "Mobile touch controls",
            "Jump and slide",
            "Endless road generation",
            "Coins and obstacles",
            "Collision detection",
            "Score and restart"
        ]
    }


@app.get("/")
def home():
    return {
        "status": "online",
        "app": "RK AI Universal 3D Game Studio",
        "version": "2.0.0"
    }


@app.get("/health")
def health():
    return {"status": "healthy", "version": "2.0.0"}


@app.post("/create-game")
def create_game(data: GameIdea):
    idea = data.idea.strip()

    if not idea:
        raise HTTPException(400, "Please enter a game idea")

    return {
        "status": "success",
        "original_idea": idea,
        "plan": create_game_plan(idea)
    }


@app.post("/modify-game")
def modify_game(data: GameModifyRequest):
    idea = data.idea.strip()
    modification = data.modification.strip()

    if not idea or not modification:
        raise HTTPException(
            400,
            "Game idea and modification are required"
        )

    updated = idea + "\nModification: " + modification

    return {
        "status": "success",
        "updated_idea": updated,
        "plan": create_game_plan(updated)
    }


def get_project_file():
    return '''config_version=5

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
    return '''[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node3D"]
script = ExtResource("1")
'''


def get_game_script():
    return r'''
extends Node3D

var player: CharacterBody3D
var camera: Camera3D
var score_label: Label
var game_over_label: Label
var restart_button: Button

var score := 0
var speed := 12.0
var gravity := 24.0
var jump_power := 10.0

var lane := 0
var lane_width := 3.0
var game_over := false

var sliding := false
var slide_timer := 0.0
var normal_height := 1.8

var last_spawn_z := -120.0
var randomizer := RandomNumberGenerator.new()

var player_material: StandardMaterial3D
var road_material: StandardMaterial3D
var coin_material: StandardMaterial3D
var obstacle_material: StandardMaterial3D


func _ready():
    randomizer.randomize()
    create_materials()
    create_world()
    create_player()
    create_camera()
    create_ui()
    create_initial_objects()


func create_materials():
    player_material = StandardMaterial3D.new()
    player_material.albedo_color = Color(0.08, 0.35, 0.95)
    player_material.metallic = 0.15
    player_material.roughness = 0.35

    road_material = StandardMaterial3D.new()
    road_material.albedo_color = Color(0.10, 0.12, 0.16)

    coin_material = StandardMaterial3D.new()
    coin_material.albedo_color = Color(1.0, 0.75, 0.05)
    coin_material.metallic = 0.65

    obstacle_material = StandardMaterial3D.new()
    obstacle_material.albedo_color = Color(0.95, 0.12, 0.06)


func create_world():
    var light = DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-45, -30, 0)
    light.light_energy = 1.5
    add_child(light)

    var environment_node = WorldEnvironment.new()
    var environment = Environment.new()
    environment.background_mode = Environment.BG_SKY

    var sky = Sky.new()
    sky.sky_material = ProceduralSkyMaterial.new()
    environment.sky = sky
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color(0.55, 0.65, 0.85)
    environment.ambient_light_energy = 0.8

    environment_node.environment = environment
    add_child(environment_node)

    var road = StaticBody3D.new()
    road.name = "Road"
    road.position.z = -90
    add_child(road)

    var road_mesh = MeshInstance3D.new()
    var road_box = BoxMesh.new()
    road_box.size = Vector3(10, 0.5, 220)
    road_mesh.mesh = road_box
    road_mesh.material_override = road_material
    road.add_child(road_mesh)

    var road_collision = CollisionShape3D.new()
    var road_shape = BoxShape3D.new()
    road_shape.size = Vector3(10, 0.5, 220)
    road_collision.shape = road_shape
    road.add_child(road_collision)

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

    var collision = CollisionShape3D.new()
    collision.name = "PlayerCollision"

    var capsule_shape = CapsuleShape3D.new()
    capsule_shape.radius = 0.42
    capsule_shape.height = normal_height

    collision.shape = capsule_shape
    collision.position.y = 0.9
    player.add_child(collision)

    create_human_model()


func add_capsule(parent: Node3D, part_name: String,
        position: Vector3, size: Vector3):
    var mesh_node = MeshInstance3D.new()
    mesh_node.name = part_name

    var mesh = CapsuleMesh.new()
    mesh.radius = size.x
    mesh.height = size.y
    mesh_node.mesh = mesh
    mesh_node.position = position
    mesh_node.material_override = player_material

    parent.add_child(mesh_node)
    return mesh_node


func create_human_model():
    var body = add_capsule(
        player, "Body", Vector3(0, 1.05, 0),
        Vector3(0.34, 0.95, 0.34)
    )

    var head = MeshInstance3D.new()
    head.name = "Head"
    var head_mesh = SphereMesh.new()
    head_mesh.radius = 0.27
    head_mesh.height = 0.54
    head.mesh = head_mesh
    head.position = Vector3(0, 1.85, 0)

    var skin = StandardMaterial3D.new()
    skin.albedo_color = Color(0.85, 0.62, 0.45)
    head.material_override = skin
    player.add_child(head)

    add_capsule(
        player, "LeftArm", Vector3(-0.48, 1.08, 0),
        Vector3(0.13, 0.72, 0.13)
    )

    add_capsule(
        player, "RightArm", Vector3(0.48, 1.08, 0),
        Vector3(0.13, 0.72, 0.13)
    )

    add_capsule(
        player, "LeftLeg", Vector3(-0.19, 0.35, 0),
        Vector3(0.16, 0.72, 0.16)
    )

    add_capsule(
        player, "RightLeg", Vector3(0.19, 0.35, 0),
        Vector3(0.16, 0.72, 0.16)
    )


func create_camera():
    camera = Camera3D.new()
    camera.name = "FollowCamera"
    camera.position = Vector3(0, 5, 9)
    camera.fov = 75
    add_child(camera)
    camera.current = true


func create_ui():
    var layer = CanvasLayer.new()
    add_child(layer)

    score_label = Label.new()
    score_label.text = "SCORE: 0"
    score_label.position = Vector2(25, 20)
    score_label.add_theme_font_size_override("font_size", 30)
    layer.add_child(score_label)

    game_over_label = Label.new()
    game_over_label.text = ""
    game_over_label.set_anchors_preset(Control.PRESET_CENTER)
    game_over_label.position = Vector2(-150, -80)
    game_over_label.size = Vector2(300, 120)
    game_over_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    game_over_label.add_theme_font_size_override("font_size", 36)
    layer.add_child(game_over_label)

    create_button(layer, "LEFT", 0.03, 0.82, 0.18, 0.96, move_left)
    create_button(layer, "RIGHT", 0.20, 0.82, 0.35, 0.96, move_right)
    create_button(layer, "JUMP", 0.77, 0.82, 0.96, 0.96, jump)
    create_button(layer, "SLIDE", 0.77, 0.66, 0.96, 0.80, slide)

    restart_button = Button.new()
    restart_button.text = "RESTART"
    restart_button.set_anchors_preset(Control.PRESET_CENTER)
    restart_button.position = Vector2(-75, 55)
    restart_button.size = Vector2(150, 55)
    restart_button.visible = false
    restart_button.pressed.connect(restart_game)
    layer.add_child(restart_button)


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


func create_initial_objects():
    for i in range(1, 22):
        var z = -float(i) * 5.5
        spawn_object(z)

    last_spawn_z = -121.0


func spawn_object(z: float):
    var selected_lane = randomizer.randi_range(-1, 1)
    var position = Vector3(selected_lane * lane_width, 0, z)

    if randomizer.randf() < 0.38:
        create_coin(position + Vector3(0, 1.25, 0))
    else:
        create_obstacle(position + Vector3(0, 0.8, 0))


func create_obstacle(pos: Vector3):
    var obstacle = StaticBody3D.new()
    obstacle.name = "Obstacle"
    obstacle.position = pos
    add_child(obstacle)

    var mesh = MeshInstance3D.new()
    var box = BoxMesh.new()
    box.size = Vector3(1.3, 1.6, 1.1)
    mesh.mesh = box
    mesh.material_override = obstacle_material
    obstacle.add_child(mesh)

    var collision = CollisionShape3D.new()
    var shape = BoxShape3D.new()
    shape.size = Vector3(1.3, 1.6, 1.1)
    collision.shape = shape
    obstacle.add_child(collision)


func create_coin(pos: Vector3):
    var coin = Area3D.new()
    coin.name = "Coin"
    coin.position = pos
    coin.collision_layer = 2
    coin.collision_mask = 1
    add_child(coin)

    var mesh = MeshInstance3D.new()
    var cylinder = CylinderMesh.new()
    cylinder.top_radius = 0.4
    cylinder.bottom_radius = 0.4
    cylinder.height = 0.12
    mesh.mesh = cylinder
    mesh.rotation.x = deg_to_rad(90)
    mesh.material_override = coin_material
    coin.add_child(mesh)

    var collision = CollisionShape3D.new()
    var sphere = SphereShape3D.new()
    sphere.radius = 0.8
    collision.shape = sphere
    coin.add_child(collision)

    coin.body_entered.connect(
        func(body):
            if body == player and not game_over:
                score += 10
                update_score()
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
    var shape = CapsuleShape3D.new()
    shape.radius = 0.42
    shape.height = 1.0
    collision.shape = shape
    collision.position.y = 0.5

    player.get_node("Body").scale.y = 0.6


func finish_slide():
    sliding = false

    var collision = player.get_node("PlayerCollision")
    var shape = CapsuleShape3D.new()
    shape.radius = 0.42
    shape.height = normal_height
    collision.shape = shape
    collision.position.y = 0.9

    player.get_node("Body").scale.y = 1.0


func update_score():
    score_label.text = "SCORE: " + str(score)


func _physics_process(delta):
    if game_over:
        return

    if not player.is_on_floor():
        player.velocity.y -= gravity * delta
    else:
        player.velocity.y = 0

    player.velocity.z = -speed

    var target_x = float(lane) * lane_width
    player.velocity.x = (target_x - player.position.x) * 10.0

    player.move_and_slide()

    for i in range(player.get_slide_collision_count()):
        var collision = player.get_slide_collision(i)
        if collision.get_collider().name == "Obstacle":
            end_game()
            return

    if sliding:
        slide_timer -= delta
        if slide_timer <= 0:
            finish_slide()

    camera.position = player.position + Vector3(0, 5, 9)
    camera.look_at(
        player.position + Vector3(0, 1, -5),
        Vector3.UP
    )

    score += int(speed * delta)
    update_score()

    if player.position.z < last_spawn_z + 65:
        for i in range(1, 9):
            last_spawn_z -= 5.5
            spawn_object(last_spawn_z)

    clean_old_objects()


func clean_old_objects():
    for child in get_children():
        if child is Node3D and (
            child.name == "Coin" or child.name == "Obstacle"
        ):
            if child.global_position.z > player.global_position.z + 12:
                child.queue_free()


func end_game():
    game_over = true
    game_over_label.text = "GAME OVER\nSCORE: " + str(score)
    restart_button.visible = true


func restart_game():
    get_tree().reload_current_scene()


func _unhandled_input(event):
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode == KEY_LEFT:
            move_left()
        elif event.keycode == KEY_RIGHT:
            move_right()
        elif event.keycode == KEY_SPACE:
            jump()
        elif event.keycode == KEY_DOWN:
            slide()
'''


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
    ).strip("_") or "RK_AI_3D_Game"

    files = {
        "project.godot": get_project_file(),
        "main.tscn": get_scene_file(),
        "main.gd": get_game_script(),
        "README.txt": f"""
RK AI GAME STUDIO V2.0

Game idea:
{idea}

Engine:
Godot 4.8

Included features:
- Procedural 3D human-style player
- Third-person following camera
- Three lane movement
- Jump and slide
- Endless road object spawning
- Collectible coins
- Obstacles and collision
- Score system
- Game over and restart
- Mobile touch controls
- Keyboard controls

HOW TO OPEN:

1. Extract the ZIP file.
2. Open Godot 4.8.
3. Select Import Existing Project.
4. Select this folder's project.godot.
5. Open the project and press Play.

IMPORTANT:
This is a procedural 3D starter game.
The human-style character is built from 3D shapes.
It is not a photorealistic human or an imported GLB model.

Android APK export requires Godot export templates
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
    
