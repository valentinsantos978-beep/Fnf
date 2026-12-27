extends SceneTree
## Smoke test executavel com Godot headless, semDependencias de assets.

const CoreScript = preload("res://addons/simple_langs/simple_langs.gd")


class Host extends Node:
	var actions: Array = []

	func do_action(action_name: String, args: Array, _line: int) -> void:
		actions.append([action_name, args])

	func is_key_pressed(_key_name: String) -> bool:
		return false

	func get_mouse_x() -> float:
		return 0.0

	func get_mouse_y() -> float:
		return 0.0

	func get_time() -> float:
		return 0.0


var failures: Array = []
var checked: int = 0


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	_test_cores()
	_test_void_event()
	if not failures.is_empty():
		_finish()
		return
	var packed: PackedScene = load("res://main.tscn")
	if packed == null:
		failures.append("main.tscn nao carregou")
		_finish()
		return
	var scene = packed.instantiate()
	root.add_child(scene)
	await process_frame
	await process_frame
	_check_scene_errors(scene, "2D")
	_check_coin(scene, "Coin2D")
	scene._show_dimension("3d")
	await process_frame
	await process_frame
	_check_scene_errors(scene, "3D")
	_check_coin(scene, "Coin3D")
	scene.queue_free()
	await process_frame
	_finish()


func _test_cores() -> void:
	var cases := [
		["pt", "res://examples/motion.pgf"],
		["en", "res://examples/motion.es"],
		["py", "res://examples/motion.mip"],
		["js", "res://examples/motion.mjs"],
		["c", "res://examples/motion.c"],
		["cpp", "res://examples/motion.cpp"],
		["lua", "res://examples/motion.lua"],
		["pt", "res://examples/spawn_2d.pgf"],
		["lua", "res://examples/spawn_3d.lua"],
		["c", "res://addons/simple_langs/examples/exemplo.c"],
		["cpp", "res://addons/simple_langs/examples/exemplo.cpp"],
		["lua", "res://addons/simple_langs/examples/exemplo.lua"],
	]
	for item in cases:
		var host := Host.new()
		var core = CoreScript.new(str(item[0]), host)
		var ok: bool = core.load_file(str(item[1]))
		checked += 1
		if not ok:
			failures.append("%s: %s" % [item[1], core.last_error])
			host.free()
			continue
		core.start()
		for _i in range(20):
			core.tick(0.01)
		if not core.last_error.is_empty():
			failures.append("%s execucao: %s" % [item[1], core.last_error])
		host.free()
	for path in ["x.c", "x.cpp", "x.cc", "x.cxx", "x.lua"]:
		var expected: String = "cpp" if path.get_extension() in ["cpp", "cc", "cxx"] else path.get_extension()
		if SimpleLangDialects.detect_from_path(path) != expected:
			failures.append("deteccao invalida para " + path)


func _test_void_event() -> void:
	var host := Host.new()
	var core = CoreScript.new("c", host)
	checked += 1
	if not core.load_text("void on_start(void) { puts(\"ok\"); }"):
		failures.append("C void event: " + core.last_error)
	else:
		core.start()
		core.tick(0.0)
		if not core.last_error.is_empty() or host.actions.size() != 1:
			failures.append("C void event executou incorretamente")
	host.free()


func _check_scene_errors(scene, dimension: String) -> void:
	checked += 1
	if not scene.script_errors.is_empty():
		failures.append("%s: %s" % [dimension, str(scene.script_errors)])


func _check_coin(scene, coin_name: String) -> void:
	checked += 1
	var found := false
	for node in scene.world_root.find_children("*", "Node", true, false):
		if str(node.name).begins_with(coin_name):
			found = true
			break
	if not found:
		failures.append("Objeto nao criado: " + coin_name)


func _finish() -> void:
	if failures.is_empty():
		print("GODOT_SMOKE_OK: %d verificacoes" % checked)
		quit(0)
	else:
		for failure in failures:
			push_error("GODOT_SMOKE: " + str(failure))
		print("GODOT_SMOKE_FAILED: %d erros" % failures.size())
		quit(1)
