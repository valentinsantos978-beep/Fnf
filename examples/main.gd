extends Node
## Galeria autocontida dos dialetos e das dimensoes 2D/3D.

const SimpleScriptScript = preload("res://addons/simple_langs/simple_script.gd")

var languages: Array = [
	{"name": "Portugol", "file": "motion.pgf", "color": Color(0.95, 0.45, 0.25)},
	{"name": "EasyScript", "file": "motion.es", "color": Color(0.30, 0.70, 0.95)},
	{"name": "MiniPython", "file": "motion.mip", "color": Color(0.95, 0.80, 0.25)},
	{"name": "MiniJS", "file": "motion.mjs", "color": Color(0.95, 0.55, 0.75)},
	{"name": "C", "file": "motion.c", "color": Color(0.45, 0.75, 0.95)},
	{"name": "C++", "file": "motion.cpp", "color": Color(0.65, 0.55, 0.95)},
	{"name": "Lua", "file": "motion.lua", "color": Color(0.40, 0.85, 0.55)},
]
var world_root: Node = null
var status_label: Label = null
var current_dimension: String = "2d"
var script_errors: Array = []


func _ready() -> void:
	_build_ui()
	_show_dimension("2d")


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := ColorRect.new()
	panel.color = Color(0.035, 0.045, 0.075, 0.96)
	panel.position = Vector2(12, 12)
	panel.size = Vector2(776, 108)
	layer.add_child(panel)
	var title := Label.new()
	title.text = "Simple Langs | sete dialetos | 2D e 3D"
	title.position = Vector2(12, 7)
	title.size = Vector2(750, 25)
	panel.add_child(title)
	var button_2d := Button.new()
	button_2d.text = "Ver 2D"
	button_2d.position = Vector2(12, 39)
	button_2d.size = Vector2(110, 32)
	button_2d.pressed.connect(_show_dimension.bind("2d"))
	panel.add_child(button_2d)
	var button_3d := Button.new()
	button_3d.text = "Ver 3D"
	button_3d.position = Vector2(132, 39)
	button_3d.size = Vector2(110, 32)
	button_3d.pressed.connect(_show_dimension.bind("3d"))
	panel.add_child(button_3d)
	status_label = Label.new()
	status_label.position = Vector2(12, 78)
	status_label.size = Vector2(750, 24)
	status_label.text = "Escolha uma dimensao. O exemplo spawn cria um objeto."
	panel.add_child(status_label)


func _show_dimension(dimension: String) -> void:
	current_dimension = dimension
	if world_root != null:
		remove_child(world_root)
		world_root.queue_free()
	world_root = Node.new()
	add_child(world_root)
	script_errors.clear()
	if dimension == "3d":
		_build_3d()
	else:
		_build_2d()
	status_label.text = "Dimensao %s | sete dialetos + spawn | sem assets externos" % dimension.to_upper()


func _attach_script(target: Node, file_name: String) -> void:
	var script = SimpleScriptScript.new()
	script.source_file = "res://examples/" + file_name
	script.target_path = ^".."
	script.log_actions = false
	script.script_error.connect(_on_script_error)
	target.add_child(script)


func _on_script_error(line: int, message: String) -> void:
	script_errors.append("linha %d: %s" % [line, message])
	if status_label != null:
		status_label.text = "Erro no script: linha %d: %s" % [line, message]


func _build_2d() -> void:
	var world := Node2D.new()
	world_root.add_child(world)
	var background := ColorRect.new()
	background.color = Color(0.10, 0.16, 0.24)
	background.position = Vector2(0, 130)
	background.size = Vector2(800, 350)
	world.add_child(background)
	for i in range(languages.size()):
		var item: Dictionary = languages[i]
		var target := Node2D.new()
		target.position = Vector2(55 + i * 95, 285)
		world.add_child(target)
		var shape := Polygon2D.new()
		shape.polygon = PackedVector2Array([
			Vector2(-18, -18), Vector2(18, -18), Vector2(18, 18), Vector2(-18, 18),
		])
		shape.color = item["color"]
		target.add_child(shape)
		var label := Label.new()
		label.text = item["name"]
		label.position = Vector2(-45, 30)
		label.size = Vector2(100, 25)
		target.add_child(label)
		_attach_script(target, str(item["file"]))
	var spawn_target := Node2D.new()
	spawn_target.position = Vector2(710, 390)
	world.add_child(spawn_target)
	var spawn_visual := ColorRect.new()
	spawn_visual.color = Color(1.0, 0.78, 0.12)
	spawn_visual.size = Vector2(24, 24)
	spawn_target.add_child(spawn_visual)
	var spawn_label := Label.new()
	spawn_label.text = "spawn"
	spawn_label.position = Vector2(-35, 30)
	spawn_target.add_child(spawn_label)
	_attach_script(spawn_target, "spawn_2d.pgf")


func _build_3d() -> void:
	var world := Node3D.new()
	world_root.add_child(world)
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.look_at_from_position(Vector3(0, 5, 13), Vector3(0, 1, 0), Vector3.UP)
	camera.current = true
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-45, -30, 0)
	world.add_child(light)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(15, 8)
	floor_mesh.mesh = plane
	var floor_material := StandardMaterial3D.new()
	floor_material.albedo_color = Color(0.12, 0.20, 0.28)
	floor_mesh.material_override = floor_material
	world.add_child(floor_mesh)
	for i in range(languages.size()):
		var item: Dictionary = languages[i]
		var target := Node3D.new()
		target.position = Vector3(-5.25 + i * 1.5, 1, 0)
		world.add_child(target)
		var mesh := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(0.72, 0.72, 0.72)
		mesh.mesh = box
		var material := StandardMaterial3D.new()
		material.albedo_color = item["color"]
		mesh.material_override = material
		target.add_child(mesh)
		var label := Label3D.new()
		label.text = item["name"]
		label.position = Vector3(0, 0.85, 0)
		target.add_child(label)
		_attach_script(target, str(item["file"]))
	var spawn_target := Node3D.new()
	spawn_target.position = Vector3(5.25, 1, 1.5)
	world.add_child(spawn_target)
	var spawn_mesh := MeshInstance3D.new()
	var spawn_box := BoxMesh.new()
	spawn_box.size = Vector3(0.5, 0.5, 0.5)
	spawn_mesh.mesh = spawn_box
	var spawn_material := StandardMaterial3D.new()
	spawn_material.albedo_color = Color(1.0, 0.78, 0.12)
	spawn_mesh.material_override = spawn_material
	spawn_target.add_child(spawn_mesh)
	var spawn_label := Label3D.new()
	spawn_label.text = "spawn"
	spawn_label.position = Vector3(0, 0.8, 0)
	spawn_target.add_child(spawn_label)
	_attach_script(spawn_target, "spawn_3d.lua")
