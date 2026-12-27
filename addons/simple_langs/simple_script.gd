@tool
class_name SimpleScript
extends Node
## No que executa Portugol Game (.pgf), EasyScript (.es), MiniPython (.mip),
## MiniJavaScript (.mjs) e os dialetos didacticos C (.c), C++ (.cpp) e Lua (.lua).
## C/C++ e Lua sao subconjuntos traduzidos para a VM, nao compiladores nativos.
##
## Como usar:
##   1. Adicione este no como filho do no que deve ser controlado (ex.: seu personagem).
##   2. Em "Source File", escolha .pgf, .es, .mip, .mjs, .c, .cpp ou .lua
##      (ou use "Script Text" e selecione o Dialect Id).
##   3. O no alvo padrao e o pai (target_path = ".."), mas pode ser qualquer NodePath.
##
## O script roda "ao iniciar" assim que a cena comeca e "a cada frame" em _process.
## Acoes como mover, dizer, tocar som, etc. sao embutidas. Qualquer comando que
## nao exista nas tabelas e procurado como metodo no no alvo (veja _fallback).

signal started
signal finished
signal script_error(line: int, message: String)
signal said(text: String)
signal action_called(name: String, args: Array)

@export var source_file: String = ""
@export_enum("pt", "en", "py", "js", "c", "cpp", "lua") var dialect_id: String = ""
@export_multiline var script_text: String = ""
@export var auto_start: bool = true
@export var run_frame_event: bool = true
@export var run_in_editor: bool = false
@export var target_path: NodePath = ^".."
@export var custom_actions: Dictionary = {}
@export var log_actions: bool = false

var core: SimpleLangCore = null
var target: Node = null
var load_error: String = ""

var _was_busy: bool = false
var _key_names: Array = []
var _key_prev: Dictionary = {}
var _timers: Array = []

func _ready() -> void:
	_resolve_target()
	_build_core()
	if core == null:
		return
	_collect_key_events()
	_collect_timers()
	_connect_collide()
	started.emit()
	if auto_start and (run_in_editor or not Engine.is_editor_hint()):
		core.start()
		core.tick(0.0)
		_was_busy = core.is_busy()
		if not _was_busy:
			finished.emit()

func _process(delta: float) -> void:
	if core == null:
		return
	if Engine.is_editor_hint() and not run_in_editor:
		return
	core.tick(delta)
	_update_timers(delta)
	_update_keys()
	if run_frame_event and core.events.has("on_frame"):
		core.run_event("on_frame", [], "on_frame")
		core.tick(0.0)
	var busy := core.is_busy()
	if _was_busy and not busy:
		finished.emit()
	_was_busy = busy

# ------------------------------------------------------------------ publico

func run() -> void:
	if core == null:
		return
	core.clear_tasks()
	core.start()
	core.tick(0.0)
	_was_busy = core.is_busy()
	if not _was_busy:
		finished.emit()

func stop() -> void:
	auto_start = false
	run_frame_event = false
	_timers.clear()
	_was_busy = false
	if core != null:
		core.clear_tasks()

func reload() -> void:
	if core != null:
		core.clear_tasks()
	_was_busy = false
	_build_core()
	if core != null:
		_collect_key_events()
		_collect_timers()
		_connect_collide()

func call_event(ename: String, args: Array = []) -> void:
	if core == null:
		return
	core.run_event(ename, args)
	core.tick(0.0)

func eval(expr_text: String):
	if core == null:
		return null
	var toks := core._tokenize(expr_text)
	if toks.is_empty():
		return null
	return core.eval_tokens(toks, core.variables)

func get_variable(name: String):
	if core == null:
		return null
	return core.variables.get(name, null)

func set_variable(name: String, value) -> void:
	if core != null:
		core.variables[name] = value

# ------------------------------------------------------------------ inicio / parse

func _build_core() -> void:
	var did := dialect_id if not dialect_id.is_empty() else "pt"
	if not source_file.is_empty():
		var detected := SimpleLangDialects.detect_from_path(source_file)
		if not detected.is_empty():
			did = detected
	core = SimpleLangCore.new(did, self)
	load_error = ""
	if not script_text.is_empty():
		if not core.load_text(script_text, source_file):
			load_error = core.last_error
	elif not source_file.is_empty():
		if not core.load_file(source_file):
			load_error = core.last_error
	else:
		core = null
		load_error = "Defina 'source_file' ou 'script_text'."

func _resolve_target() -> void:
	var t := get_node_or_null(target_path)
	if t == null:
		var p := get_parent()
		t = p if p != null else self
	target = t

func on_core_error(line: int, message: String) -> void:
	push_error("[SimpleScript] linha %d: %s" % [line, message])
	script_error.emit(line, message)

# ------------------------------------------------------------------ gatilhos automáticos

func _collect_key_events() -> void:
	_key_names = []
	_key_prev = {}
	for ename in ["on_key", "on_key_up"]:
		if not core.events.has(ename):
			continue
		for e in core.events[ename]:
			if e["args"].size() > 0:
				var k := str(core.eval_tokens(e["args"][0], core.variables))
				if not _key_names.has(k):
					_key_names.append(k)

func _collect_timers() -> void:
	_timers = []
	for ename in ["on_timer", "every"]:
		if not core.events.has(ename):
			continue
		for event_index in range(core.events[ename].size()):
			var e: Dictionary = core.events[ename][event_index]
			var interval := 1.0
			if e["args"].size() > 0:
				interval = float(core.eval_tokens(e["args"][0], core.variables))
			if interval <= 0.0:
				interval = 0.001
			_timers.append({
				"name": ename,
				"event_index": event_index,
				"interval": interval,
				"elapsed": 0.0,
				"repeating": ename == "every",
			})

func _connect_collide() -> void:
	if target == null:
		return
	if target.has_signal("body_entered") and not target.is_connected("body_entered", _on_body_entered):
		target.connect("body_entered", _on_body_entered)
	if target.has_signal("area_entered") and not target.is_connected("area_entered", _on_area_entered):
		target.connect("area_entered", _on_area_entered)

func _update_timers(delta: float) -> void:
	if _timers.is_empty():
		return
	var finished: Array = []
	for st in _timers:
		st["elapsed"] = float(st["elapsed"]) + delta
		if float(st["elapsed"]) >= float(st["interval"]):
			if bool(st["repeating"]):
				st["elapsed"] = 0.0
			else:
				finished.append(st)
			var event_key := str(st["name"]) + "|" + str(st["event_index"])
			core.run_event_at(str(st["name"]), int(st["event_index"]), [], event_key)
			core.tick(0.0)
	for st in finished:
		_timers.erase(st)

func _update_keys() -> void:
	if _key_names.is_empty():
		return
	for key_name in _key_names:
		var code := _keycode(key_name)
		if code == KEY_NONE:
			continue
		var pressed := Input.is_key_pressed(code)
		var was: bool = bool(_key_prev.get(key_name, false))
		if pressed and not was:
			core.run_event_matching("on_key", [key_name], "on_key|" + key_name)
			core.tick(0.0)
		elif not pressed and was:
			core.run_event_matching("on_key_up", [key_name], "on_key_up|" + key_name)
			core.tick(0.0)
		_key_prev[key_name] = pressed

func _on_body_entered(body: Node) -> void:
	if core == null:
		return
	core.run_event("on_collide", [body], "on_collide")
	core.tick(0.0)

func _on_area_entered(area: Node) -> void:
	if core == null:
		return
	core.run_event("on_collide", [area], "on_collide")
	core.tick(0.0)

# ------------------------------------------------------------------ interface do núcleo

func is_key_pressed(key_name: String) -> bool:
	var code := _keycode(key_name)
	if code == KEY_NONE:
		return false
	return Input.is_key_pressed(code)

func get_mouse_x() -> float:
	return get_mouse_position().x

func get_mouse_y() -> float:
	return get_mouse_position().y

func get_mouse_position() -> Vector2:
	if target is CanvasItem:
		return (target as CanvasItem).get_global_mouse_position()
	if is_inside_tree():
		return get_viewport().get_mouse_position()
	return Vector2.ZERO

func get_time() -> float:
	return float(Time.get_ticks_msec()) / 1000.0

# ------------------------------------------------------------------ ações

func do_action(name: String, args: Array, line: int) -> void:
	if log_actions:
		print("[SimpleScript] ", name, " ", args)
	action_called.emit(name, args)
	match name:
		"say":
			var text := _join_args(args)
			print("[SimpleScript] ", text)
			said.emit(text)
		"move":
			var d := Vector2(_f(args, 0), _f(args, 1))
			if target is Node2D:
				(target as Node2D).position += d
			elif target is Node3D:
				(target as Node3D).position += Vector3(d.x, 0.0, d.y)
		"go_to":
			var p := Vector2(_f(args, 0), _f(args, 1))
			if target is Node2D:
				(target as Node2D).position = p
			elif target is Node3D:
				(target as Node3D).position = Vector3(p.x, (target as Node3D).position.y, p.y)
		"rotate":
			var n := _f(args, 0)
			if target is Node2D:
				(target as Node2D).rotation_degrees += n
			elif target is Node3D:
				(target as Node3D).rotation.y += deg_to_rad(n)
		"scale":
			var sx := _f(args, 0)
			var sy := sx if args.size() < 2 else _f(args, 1)
			if target is Node2D:
				(target as Node2D).scale *= Vector2(sx, sy)
			elif target is Node3D:
				(target as Node3D).scale *= Vector3(sx, sy, sx)
		"show":
			if target is CanvasItem:
				(target as CanvasItem).visible = true
		"hide":
			if target is CanvasItem:
				(target as CanvasItem).visible = false
		"set_text":
			_set_text(_join_args(args), line)
		"set_color":
			if target is CanvasItem:
				(target as CanvasItem).modulate = Color(_f(args, 0), _f(args, 1), _f(args, 2))
			else:
				_error(line, "O alvo nao e um CanvasItem (nao tem cor)")
		"set_animation":
			_set_animation(_s(args, 0), line)
		"play_sound":
			_play_sound(_s(args, 0), line)
		"stop_sound":
			_stop_sound()
		"spawn":
			_spawn(_s(args, 0), args, line)
		"destroy":
			if target != null and is_instance_valid(target):
				target.queue_free()
		"call":
			var m := _s(args, 0)
			var rest := _rest(args, 1)
			if target != null and is_instance_valid(target) and target.has_method(m):
				target.callv(m, rest)
			elif has_method(m):
				callv(m, rest)
			else:
				_error(line, "Metodo nao encontrado: " + m)
		"emit":
			var s := _s(args, 0)
			var rest2 := _rest(args, 1)
			if target != null and is_instance_valid(target) and target.has_signal(s):
				target.callv("emit_signal", [s] + rest2)
			else:
				_error(line, "Sinal nao encontrado: " + s)
		"beat":
			_beat(_f(args, 0))
		"shake":
			_shake(_f(args, 0))
		"flash":
			_flash()
		"dance":
			_dance(_s(args, 0), line)
		"look_at":
			var lp := Vector2(_f(args, 0), _f(args, 1))
			if target is Node2D:
				(target as Node2D).look_at(lp)
			elif target is Node3D:
				(target as Node3D).look_at(Vector3(lp.x, (target as Node3D).position.y, lp.y))
		"push":
			_push(Vector2(_f(args, 0), _f(args, 1)))
		"set_velocity":
			_set_velocity(Vector2(_f(args, 0), _f(args, 1)))
		_:
			_fallback(name, args, line)

func _fallback(name: String, args: Array, line: int) -> void:
	if custom_actions.has(name):
		var cb: Callable = custom_actions[name]
		cb.callv(args)
		return
	if target != null and is_instance_valid(target):
		if target.has_method("sl_" + name):
			target.callv("sl_" + name, args)
			return
		if target.has_method(name):
			target.callv(name, args)
			return
	if has_method("sl_" + name):
		callv("sl_" + name, args)
		return
	_error(line, "Comando desconhecido: " + name)

# ------------------------------------------------------------------ acoes auxiliares

func _join_args(args: Array) -> String:
	var text := ""
	for i in range(args.size()):
		if i > 0:
			text += " "
		text += str(args[i])
	return text

func _set_text(text: String, line: int) -> void:
	if target is Label:
		(target as Label).text = text
	elif target is Button:
		(target as Button).text = text
	elif target is LineEdit:
		(target as LineEdit).text = text
	elif target is TextEdit:
		(target as TextEdit).text = text
	elif target != null and is_instance_valid(target) and target.has_method("set_text"):
		target.callv("set_text", [text])
	else:
		_error(line, "O alvo nao tem texto")

func _set_animation(anim: String, line: int) -> void:
	if target is AnimatedSprite2D:
		(target as AnimatedSprite2D).play(anim)
	elif target is AnimatedSprite3D:
		(target as AnimatedSprite3D).play(anim)
	elif target != null and is_instance_valid(target) and target.has_method("play"):
		target.callv("play", [anim])
	else:
		_error(line, "O alvo nao tem animacao")

func _play_sound(path: String, line: int) -> void:
	if path.is_empty():
		return
	var stream := load(path)
	if stream == null:
		_error(line, "Som nao encontrado: " + path)
		return
	var player := AudioStreamPlayer.new()
	player.stream = stream
	add_child(player)
	player.play()
	if not player.finished.is_connected(player.queue_free):
		player.finished.connect(player.queue_free)

func _stop_sound() -> void:
	for child in get_children():
		if child is AudioStreamPlayer:
			(child as AudioStreamPlayer).stop()

func _spawn(path: String, args: Array, line: int) -> void:
	if path.is_empty():
		return
	var ps: PackedScene = load(path)
	if ps == null:
		_error(line, "Cena nao encontrada: " + path)
		return
	var inst := ps.instantiate()
	var parent: Node = self
	if target != null and is_instance_valid(target) and target.get_parent() != null:
		parent = target.get_parent()
	parent.add_child(inst)
	if inst is Node2D:
		(inst as Node2D).position = Vector2(_f(args, 1), _f(args, 2))
	elif inst is Node3D:
		(inst as Node3D).position = Vector3(_f(args, 1), 0.0, _f(args, 2))

func _beat(amount: float) -> void:
	if target is Node2D:
		var n2 := target as Node2D
		var base := n2.scale
		var tw := create_tween()
		tw.tween_property(n2, "scale", base * (1.0 + absf(amount) * 0.2), 0.08)
		tw.tween_property(n2, "scale", base, 0.12)
	elif target is Node3D:
		var n3 := target as Node3D
		var base3 := n3.scale
		var tw3 := create_tween()
		tw3.tween_property(n3, "scale", base3 * (1.0 + absf(amount) * 0.2), 0.08)
		tw3.tween_property(n3, "scale", base3, 0.12)

func _shake(amount: float) -> void:
	var a := absf(amount)
	if target is Node2D:
		var n2 := target as Node2D
		var base := n2.position
		var tw := create_tween()
		tw.tween_property(n2, "position", base + Vector2(a, 0.0), 0.03)
		tw.tween_property(n2, "position", base - Vector2(a, 0.0), 0.03)
		tw.tween_property(n2, "position", base, 0.03)

func _flash() -> void:
	if target is CanvasItem:
		var c := target as CanvasItem
		var tw := create_tween()
		tw.tween_property(c, "modulate:a", 0.2, 0.05)
		tw.tween_property(c, "modulate:a", 1.0, 0.1)

func _dance(anim: String, line: int) -> void:
	if target == null or not is_instance_valid(target):
		return
	if target is AnimatedSprite2D:
		(target as AnimatedSprite2D).play(anim)
		return
	if target.has_method("dance"):
		target.callv("dance", [anim])
	elif target.has_method("dancar"):
		target.callv("dancar", [anim])
	else:
		_error(line, "O alvo nao tem o metodo 'dance'/'dancar'")

func _push(v: Vector2) -> void:
	if target is CharacterBody2D:
		(target as CharacterBody2D).velocity += v
	elif target is CharacterBody3D:
		(target as CharacterBody3D).velocity += Vector3(v.x, 0.0, v.y)
	elif target is RigidBody2D:
		(target as RigidBody2D).linear_velocity += v

func _set_velocity(v: Vector2) -> void:
	if target is CharacterBody2D:
		(target as CharacterBody2D).velocity = v
	elif target is CharacterBody3D:
		(target as CharacterBody3D).velocity = Vector3(v.x, 0.0, v.y)
	elif target is RigidBody2D:
		(target as RigidBody2D).linear_velocity = v

# ------------------------------------------------------------------ utilidades

func _error(line: int, msg: String) -> void:
	on_core_error(line, msg)

func _f(args: Array, i: int) -> float:
	if i < args.size():
		return float(args[i])
	return 0.0

func _s(args: Array, i: int) -> String:
	if i < args.size():
		return str(args[i])
	return ""

func _rest(args: Array, start: int) -> Array:
	var out: Array = []
	for i in range(start, args.size()):
		out.append(args[i])
	return out

func _keycode(name: String) -> Key:
	var n := name.to_lower().strip_edges()
	if n.begins_with("key_"):
		n = n.substr(4)
	match n:
		"space", "espaco":
			return KEY_SPACE
		"enter", "return":
			return KEY_ENTER
		"esc", "escape":
			return KEY_ESCAPE
		"right", "direita":
			return KEY_RIGHT
		"left", "esquerda":
			return KEY_LEFT
		"up", "cima":
			return KEY_UP
		"down", "baixo":
			return KEY_DOWN
		"tab":
			return KEY_TAB
		"backspace":
			return KEY_BACKSPACE
		"delete":
			return KEY_DELETE
		"insert":
			return KEY_INSERT
		"shift":
			return KEY_SHIFT
		"ctrl", "control":
			return KEY_CTRL
		"alt":
			return KEY_ALT
		"home":
			return KEY_HOME
		"end":
			return KEY_END
		"pageup":
			return KEY_PAGEUP
		"pagedown":
			return KEY_PAGEDOWN
	if n.begins_with("f") and n.length() >= 2:
		var num := n.substr(1)
		if num.is_valid_int():
			var idx := int(num)
			if idx >= 1 and idx <= 12:
				return KEY_F1 + (idx - 1)
	if n.length() == 1:
		var c := n[0]
		if c >= "a" and c <= "z":
			return KEY_A + (c.unicode_at(0) - "a".unicode_at(0))
		if c >= "0" and c <= "9":
			return KEY_0 + (c.unicode_at(0) - "0".unicode_at(0))
	return KEY_NONE
