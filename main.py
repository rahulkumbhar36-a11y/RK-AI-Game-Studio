
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path
import tempfile
import zipfile
import re
import os

app = FastAPI(
    title="RK AI Universal 3D Game Studio",
    version="3.0.0",
    description="Universal 3D game project generator for Godot 4.8"
)

class GameRequest(BaseModel):
    idea: str
    game_type: str = "auto"

def detect_game_type(idea: str, requested: str = "auto"):
    requested = requested.lower().strip()

    if requested in ["runner", "racing", "space"]:
        return requested

    text = idea.lower()

    space_words = [
        "space", "spaceship", "rocket", "galaxy",
        "planet", "astronaut", "cosmic", "star"
    ]

    racing_words = [
        "racing", "race car", "car game", "vehicle",
        "driving", "drift", "track", "bike", "motorcycle"
    ]

    runner_words = [
        "runner", "running", "endless run", "jump",
        "samosa run", "obstacle", "parkour"
    ]

    if any(word in text for word in space_words):
        return "space"

    if any(word in text for word in racing_words):
        return "racing"

    if any(word in text for word in runner_words):
        return "runner"

    return "runner"


def make_project_name(idea: str):
    name = re.sub(r"[^a-zA-Z0-9]+", "_", idea).strip("_")
    return (name[:45] or "RK_3D_Game")


def generate_gdscript(game_type: str, idea: str):

    return r'''
extends Node3D

var game_type = "__GAME_TYPE__"
var game_speed = 12.0
var score = 0
var game_over = false
var player
var camera
var score_label
var message_label
var held = {
    "left": false,
    "right": false,
    "up": false,
    "down": false,
    "jump": false,
    "fire": false
}

var obstacles = []
var coins = []
var projectiles = []
var spawn_timer = 0.0
var fire_timer = 0.0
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
    var environment_node = WorldEnvironment.new()
    var environment = Environment.new()

    if game_type == "space":
        environment.background_mode = Environment.BG_COLOR
        environment.background_color = Color(0.005, 0.008, 0.035)
    else:
        environment.background_mode = Environment.BG_SKY
        environment.sky = Sky.new()

    environment_node.environment = environment
    add_child(environment_node)

    if game_type != "space":
        var floor_body = StaticBody3D.new()
        floor_body.name = "Ground"
        add_child(floor_body)

        var ground_mesh = MeshInstance3D.new()
        var box = BoxMesh.new()
        box.size = Vector3(12, 1, 500)
        ground_mesh.mesh = box
        ground_mesh.position = Vector3(0, -0.5, -180)
        floor_body.add_child(ground_mesh)

        var ground_collision = CollisionShape3D.new()
        var shape = BoxShape3D.new()
        shape.size = Vector3(12, 1, 500)
        ground_collision.shape = shape
        ground_collision.position = Vector3(0, -0.5, -180)
        floor_body.add_child(ground_collision)

    if game_type == "space":
        create_stars()
    else:
        create_road_markings()


func create_stars():
    for i in range(100):
        var star = MeshInstance3D.new()
        var mesh = SphereMesh.new()
        mesh.radius = 0.07
        mesh.height = 0.14
        star.mesh = mesh

        star.position = Vector3(
            rng.randf_range(-35, 35),
            rng.randf_range(-20, 20),
            rng.randf_range(-250, 10)
        )

        add_child(star)


func create_road_markings():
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
    capsule.radius = 0.45
    capsule.height = 1.8
    collision.shape = capsule
    collision.position.y = 0.9
    player.add_child(collision)

    if game_type == "racing":
        create_vehicle_model()
    elif game_type == "space":
        create_spaceship_model()
    else:
        create_runner_model()

    player.position = Vector3(0, 0, 0)


func create_runner_model():
    var body = MeshInstance3D.new()
    var capsule = CapsuleMesh.new()
    capsule.radius = 0.4
    capsule.height = 1.4
    body.mesh = capsule
    body.position.y = 1.0

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(0.1, 0.55, 1.0)
    body.material_override = material
    player.add_child(body)

    var head = MeshInstance3D.new()
    var sphere = SphereMesh.new()
    sphere.radius = 0.3
    head.mesh = sphere
    head.position.y = 1.95

    var head_material = StandardMaterial3D.new()
    head_material.albedo_color = Color(1.0, 0.75, 0.55)
    head.material_override = head_material
    player.add_child(head)


func create_vehicle_model():
    var car = MeshInstance3D.new()
    var mesh = BoxMesh.new()
    mesh.size = Vector3(1.8, 0.8, 3.0)
    car.mesh = mesh
    car.position.y = 0.65

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(0.9, 0.08, 0.08)
    car.material_override = material
    player.add_child(car)

    for x in [-0.85, 0.85]:
        for z in [-0.9, 0.9]:
            var wheel = MeshInstance3D.new()
            var wheel_mesh = CylinderMesh.new()
            wheel_mesh.top_radius = 0.3
            wheel_mesh.bottom_radius = 0.3
            wheel_mesh.height = 0.2
            wheel.mesh = wheel_mesh
            wheel.position = Vector3(x, 0.35, z)
            wheel.rotation.z = PI / 2
            player.add_child(wheel)


func create_spaceship_model():
    var ship = MeshInstance3D.new()
    var mesh = BoxMesh.new()
    mesh.size = Vector3(1.2, 0.5, 2.4)
    ship.mesh = mesh
    ship.position.y = 1.0

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(0.1, 0.8, 1.0)
    ship.material_override = material
    player.add_child(ship)

    var nose = MeshInstance3D.new()
    var nose_mesh = SphereMesh.new()
    nose_mesh.radius = 0.35
    nose.mesh = nose_mesh
    nose.position = Vector3(0, 1.0, -1.2)
    player.add_child(nose)


func create_camera():
    camera = Camera3D.new()
    add_child(camera)
    camera.current = true

    if game_type == "space":
        camera.position = Vector3(0, 5, 9)
    else:
        camera.position = Vector3(0, 6, 10)

    camera.look_at(Vector3.ZERO, Vector3.UP)


func create_ui():
    var layer = CanvasLayer.new()
    add_child(layer)

    score_label = Label.new()
    score_label.text = "SCORE: 0"
    score_label.position = Vector2(20, 20)
    score_label.add_theme_font_size_override("font_size", 28)
    layer.add_child(score_label)

    message_label = Label.new()
    message_label.text = ""
    message_label.position = Vector2(20, 65)
    message_label.add_theme_font_size_override("font_size", 25)
    layer.add_child(message_label)

    var controls = HBoxContainer.new()
    controls.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
    controls.offset_left = 10
    controls.offset_right = -10
    controls.offset_top = -95
    controls.offset_bottom = -10
    controls.alignment = BoxContainer.ALIGNMENT_CENTER
    controls.add_theme_constant_override("separation", 10)
    layer.add_child(controls)

    add_control_button(controls, "LEFT", "left")

    if game_type == "runner":
        add_control_button(controls, "JUMP", "jump")
        add_control_button(controls, "SLIDE", "down")
    elif game_type == "racing":
        add_control_button(controls, "BRAKE", "down")
        add_control_button(controls, "ACCEL", "up")
    else:
        add_control_button(controls, "UP", "up")
        add_control_button(controls, "DOWN", "down")
        add_control_button(controls, "FIRE", "fire")

    add_control_button(controls, "RIGHT", "right")

    var restart = Button.new()
    restart.text = "RESTART"
    restart.position = Vector2(20, 110)
    restart.pressed.connect(restart_game)
    layer.add_child(restart)


func add_control_button(parent, title, action):
    var button = Button.new()
    button.text = title
    button.custom_minimum_size = Vector2(75, 65)
    button.button_down.connect(
        func(): held[action] = true
    )
    button.button_up.connect(
        func(): held[action] = false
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

    if game_type == "runner":
        update_runner(delta, horizontal)
    elif game_type == "racing":
        update_racing(delta, horizontal)
    else:
        update_space(delta, horizontal)

    update_world(delta)
    check_objects()


func update_runner(delta, horizontal):
    player.velocity.x = horizontal * 8.0
    player.velocity.z = -game_speed

    if not player.is_on_floor():
        player.velocity.y -= 22.0 * delta

    if held["jump"] and player.is_on_floor():
        player.velocity.y = 9.0

    if held["down"] and player.is_on_floor():
        player.position.y = 0.0

    player.position.x = clamp(player.position.x, -4.0, 4.0)
    player.move_and_slide()


func update_racing(delta, horizontal):
    var acceleration = 1.0

    if held["down"]:
        acceleration = 0.5
    elif held["up"]:
        acceleration = 1.5

    game_speed = clamp(game_speed + (acceleration - 1.0) * 10.0 * delta, 7.0, 28.0)

    player.velocity.x = horizontal * 11.0
    player.velocity.z = -game_speed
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
        -game_speed
    )

    player.position.y = clamp(player.position.y, -3.0, 8.0)
    player.position.x = clamp(player.position.x, -9.0, 9.0)
    player.move_and_slide()

    fire_timer -= delta
    if held["fire"] and fire_timer <= 0.0:
        spawn_projectile()
        fire_timer = 0.25


func update_world(delta):
    spawn_timer -= delta

    if spawn_timer <= 0.0:
        spawn_object(player.position.z - 45.0)
        spawn_timer = 1.2

    camera.global_position = camera.global_position.lerp(
        player.global_position + Vector3(0, 5, 9),
        delta * 4.0
    )
    camera.look_at(player.global_position, Vector3.UP)

    score += int(game_speed * delta)
    score_label.text = "SCORE: " + str(score)


func spawn_object(z_position):
    var x_position = rng.randf_range(-3.5, 3.5)

    if game_type == "space":
        x_position = rng.randf_range(-8.0, 8.0)

    var obj = Node3D.new()
    obj.position = Vector3(x_position, 0, z_position)
    add_child(obj)

    var mesh_instance = MeshInstance3D.new()

    if rng.randf() > 0.5:
        var box = BoxMesh.new()
        box.size = Vector3(1.2, 1.5, 1.2)
        mesh_instance.mesh = box
    else:
        var sphere = SphereMesh.new()
        sphere.radius = 0.7
        mesh_instance.mesh = sphere

    var material = StandardMaterial3D.new()

    if game_type == "space":
        material.albedo_color = Color(0.8, 0.15, 0.9)
    elif game_type == "racing":
        material.albedo_color = Color(1.0, 0.25, 0.05)
    else:
        material.albedo_color = Color(0.9, 0.1, 0.1)

    mesh_instance.material_override = material
    obj.add_child(mesh_instance)

    obstacles.append(obj)

    if rng.randf() > 0.25:
        spawn_coin(
            x_position + rng.randf_range(-1.0, 1.0),
            z_position - 5.0
        )


func spawn_coin(x_position, z_position):
    var coin = Node3D.new()
    coin.position = Vector3(x_position, 1.2, z_position)
    add_child(coin)

    var mesh_instance = MeshInstance3D.new()
    var mesh = SphereMesh.new()
    mesh.radius = 0.35
    mesh.height = 0.7
    mesh_instance.mesh = mesh

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(1.0, 0.8, 0.05)
    mesh_instance.material_override = material

    coin.add_child(mesh_instance)
    coins.append(coin)


func spawn_projectile():
    var shot = MeshInstance3D.new()
    var mesh = SphereMesh.new()
    mesh.radius = 0.18
    shot.mesh = mesh

    var material = StandardMaterial3D.new()
    material.albedo_color = Color(0.1, 1.0, 1.0)
    shot.material_override = material

    shot.position = player.position + Vector3(0, 0.5, -2)
    add_child(shot)
    projectiles.append(shot)


func check_objects():
    for obj in obstacles.duplicate():
        if not is_instance_valid(obj):
            obstacles.erase(obj)
            continue

        if player.global_position.distance_to(obj.global_position) < 1.4:
            end_game()
            return

        if obj.position.z > player.position.z + 10:
            obstacles.erase(obj)
            obj.queue_free()

    for coin in coins.duplicate():
        if not is_instance_valid(coin):
            coins.erase(coin)
            continue

        if player.global_position.distance_to(coin.global_position) < 1.5:
            score += 50
            coins.erase(coin)
            coin.queue_free()

    for shot in projectiles.duplicate():
        if not is_instance_valid(shot):
            projectiles.erase(shot)
            continue

        shot.position.z -= 35.0 * get_physics_process_delta_time()

        if shot.position.z < player.position.z - 70:
            projectiles.erase(shot)
            shot.queue_free()
            continue

        for obj in obstacles.duplicate():
            if is_instance_valid(obj) and shot.global_position.distance_to(obj.global_position) < 1.2:
                obstacles.erase(obj)
                obj.queue_free()
                projectiles.erase(shot)
                shot.queue_free()
                score += 100
                break


func end_game():
    game_over = true
    message_label.text = "GAME OVER!  SCORE: " + str(score)


func restart_game():
    get_tree().reload_current_scene()
''' .replace("__GAME_TYPE__", game_type)


def build_project(idea: str, game_type: str, output_folder: Path):

    project_name = make_project_name(idea)

    output_folder.mkdir(parents=True, exist_ok=True)

    (output_folder / "project.godot").write_text(
        f'''config_version=5

[application]
config/name="{project_name}"
run/main_scene="res://main.tscn"
config/features=PackedStringArray("4.8", "GL Compatibility")

[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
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

    script = generate_gdscript(game_type, idea)

    (output_folder / "main.gd").write_text(
        script,
        encoding="utf-8"
    )

    (output_folder / "README.txt").write_text(
        f'''RK AI UNIVERSAL 3D GAME STUDIO V3.0

Game idea:
{idea}

Game type:
{game_type.upper()}

Engine:
Godot 4.8

Files:
project.godot
main.tscn
main.gd

Features:
- Procedural 3D game scene
- Player, vehicle or spaceship
- Follow camera
- Mobile touch controls
- Score system
- Obstacles
- Collectibles
- Restart button

Note:
This project uses procedural placeholder 3D models.
It does not contain a photorealistic human GLB model.

Open the project in Godot 4.8 to import and test it.
''',
        encoding="utf-8"
    )

    return project_name


@app.get("/")
def home():
    return {
        "service": "RK AI Universal 3D Game Studio",
        "version": "3.0.0",
        "engine": "Godot 4.8",
        "available_generators": [
            "Runner 3D",
            "Racing 3D",
            "Space 3D"
        ],
        "status": "online"
    }


@app.get("/health")
def health():
    return {"status": "healthy", "version": "3.0.0"}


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
        "message": "Game template selected successfully.",
        "download_endpoint": "/download-project"
    }


@app.post("/modify-game")
def modify_game(request: GameRequest):

    if not request.idea.strip():
        raise HTTPException(status_code=400, detail="Game idea is required")

    game_type = detect_game_type(request.idea, request.game_type)

    return {
        "success": True,
        "game_type": game_type,
        "message": "Updated game project can be generated using /download-project.",
        "idea": request.idea
    }


@app.post("/download-project")
def download_project(request: GameRequest):

    if not request.idea.strip():
        raise HTTPException(status_code=400, detail="Game idea is required")

    game_type = detect_game_type(request.idea, request.game_type)

    temp_dir = Path(tempfile.mkdtemp(prefix="rk_game_"))

    project_name = build_project(
        request.idea,
        game_type,
        temp_dir / "project"
    )

    zip_path = temp_dir / f"{project_name}.zip"

    with zipfile.ZipFile(
        zip_path,
        "w",
        zipfile.ZIP_DEFLATED
    ) as archive:

        for file_path in (temp_dir / "project").iterdir():
            if file_path.is_file():
                archive.write(
                    file_path,
                    arcname=file_path.name
                )

    return FileResponse(
        path=str(zip_path),
        filename=f"{project_name}.zip",
        media_type="application/zip"
    )
    
