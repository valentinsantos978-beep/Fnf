class_name SimpleLangCore
extends RefCounted

const DidacticTranslator = preload("res://addons/simple_langs/translator.gd")
## Nucleo do interpretador dos dialetos pt/en/py/js e dos dialetos didacticos
## C/C++/Lua, traduzidos para a sintaxe canonica pelo translator.gd.
##
## O nucleo faz tres coisas:
##   1. Converte o texto do script em uma arvore de instrucoes (parse).
##   2. Guarda variaveis, funcoes e eventos.
##   3. Executa as instrucoes, chamando o "host" (o no SimpleScript) para as acoes.
##
## O host precisa implementar:
##   do_action(name: String, args: Array, line: int) -> void
##   is_key_pressed(key_name: String) -> bool
##   get_mouse_x() -> float
##   get_mouse_y() -> float
##   get_time() -> float
##   on_core_error(line: int, message: String) -> void

signal script_error(line: int, message: String)

const VERSION := "1.0.0"

var dialect_id: String = "pt"
var dialect: Dictionary = {}
var host = null
var source_path: String = ""
var ast: Array = []
var events: Dictionary = {}
var functions: Dictionary = {}
var variables: Dictionary = {}
var last_error: String = ""
var last_error_line: int = -1
var max_steps: int = 1000000
var _tasks: Array = []
var _start_pending: bool = false

func _init(p_dialect_id: String = "pt", p_host: Node = null) -> void:
	dialect_id = p_dialect_id
	dialect = SimpleLangDialects.get_dialect(p_dialect_id)
	host = p_host

# ------------------------------------------------------------------ carregamento

func load_file(path: String) -> bool:
	source_path = path
	if not FileAccess.file_exists(path):
		_set_error(0, "Arquivo nao encontrado: " + path)
		return false
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		_set_error(0, "Nao foi possivel abrir: " + path)
		return false
	return parse(f.get_as_text())

func load_text(text: String, path: String = "") -> bool:
	source_path = path
	return parse(text)

func parse(text: String) -> bool:
	ast = []
	events = {}
	functions = {}
	variables = {}
	_tasks.clear()
	_start_pending = false
	last_error = ""
	last_error_line = -1
	dialect = SimpleLangDialects.get_dialect(dialect_id)
	var lines: Array = []
	if dialect_id in ["c", "cpp", "lua"]:
		var translator = DidacticTranslator.new()
		var translated: Dictionary = translator.translate(dialect_id, text)
		if not translated["ok"]:
			_set_error(int(translated.get("line", 0)), str(translated.get("error", "Traducao invalida")))
			return false
		dialect = SimpleLangDialects.get_dialect("en")
		lines = translated["lines"]
	elif dialect_id == "js":
		lines = _prepare_js_lines(text)
	else:
		lines = _prepare_lines(text)
	if not last_error.is_empty():
		return false
	var res := _parse_block(lines, 0, 0)
	if not last_error.is_empty():
		return false
	ast = res[0]
	return true

# ------------------------------------------------------------------ erros

func _set_error(line: int, msg: String) -> void:
	if not last_error.is_empty():
		return
	last_error = msg
	last_error_line = line
	if host != null and host.has_method("on_core_error"):
		host.on_core_error(line, msg)
	emit_signal("script_error", line, msg)

func _normal() -> Dictionary:
	return {"status": "normal", "value": null}

# ------------------------------------------------------------------ MiniJavaScript

func _js_token(kind: String, value: String, line: int) -> Dictionary:
	return {"t": kind, "v": value, "line": line}

## Lexer pequeno para o subconjunto de JavaScript. Os tokens->{ e } tambem
## sao usados para transformar blocos em indentacao para o parser comum.
func _tokenize_js(text: String) -> Array:
	var tokens: Array = []
	var i := 0
	var line := 1
	var size := text.length()
	while i < size:
		var c := text[i]
		if c == " " or c == "\t" or c == "\r" or c == "\n":
			if c == "\n":
				line += 1
			i += 1
			continue
		if c == "/" and i + 1 < size and text[i + 1] == "/":
			i += 2
			while i < size and text[i] != "\n":
				i += 1
			continue
		if c == "/" and i + 1 < size and text[i + 1] == "*":
			i += 2
			var closed_comment := false
			while i + 1 < size:
				if text[i] == "\n":
					line += 1
				if text[i] == "*" and text[i + 1] == "/":
					i += 2
					closed_comment = true
					break
				i += 1
			if not closed_comment:
				_set_error(line, "Comentario /* nao foi fechado")
				return []
			continue
		if c == "#":
			while i < size and text[i] != "\n":
				i += 1
			continue
		if c == "\"" or c == "'":
			var quote := c
			var start_line := line
			var value := ""
			i += 1
			var closed := false
			while i < size:
				var ch := text[i]
				if ch == "\\" and i + 1 < size:
					var nxt := text[i + 1]
					match nxt:
						"n":
							value += "\n"
						"t":
							value += "\t"
						"r":
							value += "\r"
						"\\":
							value += "\\"
						"\"":
							value += "\""
						"'":
							value += "'"
						_:
							value += nxt
					i += 2
					continue
				if ch == quote:
					closed = true
					i += 1
					break
				if ch == "\n":
					_set_error(start_line, "String nao pode cruzar uma linha")
					return []
				value += ch
				i += 1
			if not closed:
				_set_error(start_line, "String nao foi fechada")
				return []
			tokens.append(_js_token("str", value, start_line))
			continue
		if _is_digit(c) or (c == "." and i + 1 < size and _is_digit(text[i + 1])):
			var start_line := line
			var number := ""
			var dots := 0
			while i < size and (_is_digit(text[i]) or text[i] == "."):
				if text[i] == ".":
					dots += 1
					if dots > 1:
						_set_error(start_line, "Numero invalido: " + number + text[i])
						return []
				number += text[i]
				i += 1
			tokens.append(_js_token("num", number, start_line))
			continue
		if _is_word_char(c):
			var start_line := line
			var word := ""
			while i < size and _is_word_char(text[i]):
				word += text[i]
				i += 1
			tokens.append(_js_token("word", word, start_line))
			continue
		var three := text.substr(i, 3)
		if three == "===" or three == "!==":
			tokens.append(_js_token("sym", "==" if three == "===" else "!=", line))
			i += 3
			continue
		var two := text.substr(i, 2)
		if two in ["==", "!=", "<=", ">=", "&&", "||", "++", "--"]:
			tokens.append(_js_token("sym", two, line))
			i += 2
			continue
		if c in "()[]{},;=.<>+-*/%:!":
			tokens.append(_js_token("sym", c, line))
			i += 1
			continue
		_set_error(line, "Caractere desconhecido em MiniJavaScript: " + c)
		return []
	return tokens

func _js_last_is_operator(tokens: Array) -> bool:
	if tokens.is_empty():
		return true
	var tk: Dictionary = tokens.back()
	if tk["t"] == "sym" and tk["v"] in [
		"=", "+", "-", "*", "/", "%", "<", ">", "<=", ">=", "==", "!=",
		"&&", "||", "!", "(", "[", ".", ",", ":",
	]:
		return true
	return false

func _js_split_at_newline(tokens: Array, next_token: Dictionary) -> bool:
	if tokens.is_empty() or _js_last_is_operator(tokens):
		return false
	if next_token["t"] == "sym" and next_token["v"] == "{":
		return false
	return true

func _normalize_js_for(tokens: Array) -> Array:
	if tokens.size() < 4 or tokens[1]["t"] != "sym" or tokens[1]["v"] != "(":
		_set_error(int(tokens[0].get("line", 0)), "use for (item of lista) em MiniJavaScript")
		return []
	if tokens[tokens.size() - 1]["t"] != "sym" or tokens[tokens.size() - 1]["v"] != ")":
		_set_error(int(tokens[0].get("line", 0)), "Faltou ')' no for")
		return []
	var inner := _sub(tokens, 2, tokens.size() - 1)
	if not inner.is_empty() and inner[0]["t"] == "word" and inner[0]["v"].to_lower() in ["let", "const", "var"]:
		inner = _sub(inner, 1, inner.size())
	var depth := 0
	var keyword_index := -1
	for i in range(inner.size()):
		var tk: Dictionary = inner[i]
		if tk["t"] == "sym":
			if tk["v"] == "(" or tk["v"] == "[":
				depth += 1
			elif tk["v"] == ")" or tk["v"] == "]":
				depth -= 1
			elif tk["v"] == ";" and depth == 0:
				_set_error(int(tokens[0].get("line", 0)), "MiniJavaScript usa for (item of lista); nao use o for classico")
				return []
		if depth == 0 and tk["t"] == "word" and tk["v"].to_lower() in ["of", "in"]:
			keyword_index = i
			break
	if keyword_index <= 0 or keyword_index + 1 >= inner.size():
		_set_error(int(tokens[0].get("line", 0)), "use for (item of lista)")
		return []
	var variable: Dictionary = inner[keyword_index - 1]
	if variable["t"] != "word":
		_set_error(int(tokens[0].get("line", 0)), "nome invalido no for")
		return []
	var result: Array = [tokens[0], variable, _js_token("word", "in", int(tokens[0].get("line", 0)))]
	for j in range(keyword_index + 1, inner.size()):
		result.append(inner[j])
	return result

func _normalize_js_statement(tokens: Array, header: bool) -> Array:
	if tokens.is_empty():
		return []
	var result: Array = tokens.duplicate()
	if (
		result.size() >= 3
		and result[0]["t"] == "word" and result[0]["v"].to_lower() == "console"
		and result[1]["t"] == "sym" and result[1]["v"] == "."
		and result[2]["t"] == "word" and result[2]["v"].to_lower() == "log"
	):
		var replaced: Array = [_js_token("word", "print", int(result[0].get("line", 0)))]
		for j in range(3, result.size()):
			replaced.append(result[j])
		result = replaced
	if result.size() == 2 and result[0]["t"] == "word" and result[1]["t"] == "sym":
		if result[1]["v"] == "++" or result[1]["v"] == "--":
			var op := "+" if result[1]["v"] == "++" else "-"
			var line := int(result[0].get("line", 0))
			return [
				result[0], _js_token("sym", "=", line), result[0],
				_js_token("sym", op, line), _js_token("num", "1", line),
			]
	if header and result[0]["t"] == "word" and result[0]["v"].to_lower() == "for":
		return _normalize_js_for(result)
	return result

func _append_js_line(lines: Array, tokens: Array, indent: int, line: int, header: bool = false) -> void:
	if tokens.is_empty():
		return
	var normalized := _normalize_js_statement(tokens, header)
	if not last_error.is_empty():
		return
	if header:
		normalized.append(_js_token("sym", ":", line))
	lines.append({"indent": indent * 4, "tokens": normalized, "line": line})

func _prepare_js_lines(text: String) -> Array:
	var tokens := _tokenize_js(text)
	if not last_error.is_empty():
		return []
	var lines: Array = []
	var current: Array = []
	var current_line := 1
	var indent := 0
	var paren_depth := 0
	var bracket_depth := 0
	for tk in tokens:
		var kind: String = tk["t"]
		var value: String = tk["v"]
		if current.is_empty():
			current_line = int(tk.get("line", current_line))
		elif (
			int(tk.get("line", current_line)) > current_line
			and paren_depth == 0 and bracket_depth == 0
			and _js_split_at_newline(current, tk)
		):
			_append_js_line(lines, current, indent, current_line)
			current.clear()
			current_line = int(tk.get("line", current_line))
		if kind == "sym":
			if value == ";" and paren_depth == 0 and bracket_depth == 0:
				_append_js_line(lines, current, indent, current_line)
				current.clear()
				continue
			if value == "{" and paren_depth == 0 and bracket_depth == 0:
				if current.is_empty():
					_set_error(int(tk.get("line", 0)), "Esperado cabecalho antes de '{'")
					return []
				_append_js_line(lines, current, indent, current_line, true)
				current.clear()
				indent += 1
				continue
			if value == "}" and paren_depth == 0 and bracket_depth == 0:
				_append_js_line(lines, current, indent, current_line)
				current.clear()
				if indent <= 0:
					_set_error(int(tk.get("line", 0)), "Chave '}' sem bloco aberto")
					return []
				indent -= 1
				continue
			if current.is_empty():
				current_line = int(tk.get("line", current_line))
			current.append(tk)
			if value == "(":
				paren_depth += 1
			elif value == ")" and paren_depth > 0:
				paren_depth -= 1
			elif value == "[":
				bracket_depth += 1
			elif value == "]" and bracket_depth > 0:
				bracket_depth -= 1
			continue
		current.append(tk)
	if not current.is_empty():
		_append_js_line(lines, current, indent, current_line)
	if indent != 0:
		_set_error(current_line, "Chave de bloco nao foi fechada")
		return []
	return lines

# ------------------------------------------------------------------ preparacao

func _prepare_lines(text: String) -> Array:
	var out: Array = []
	var raw := text.split("\n")
	for i in range(raw.size()):
		var line_no := i + 1
		var line: String = raw[i].replace("\r", "").replace("\t", "    ")
		line = _strip_comment(line)
		if line.strip_edges().is_empty():
			continue
		var indent := 0
		while indent < line.length() and line[indent] == " ":
			indent += 1
		var content := line.substr(indent)
		if content.is_empty():
			continue
		var toks := _tokenize(content)
		if not last_error.is_empty():
			return []
		if toks.is_empty():
			continue
		out.append({"indent": indent, "tokens": toks, "line": line_no})
	return out

func _strip_comment(line: String) -> String:
	var in_str := false
	var i := 0
	while i < line.length():
		var c := line[i]
		if in_str:
			if c == "\\":
				i += 2
				continue
			if c == "\"":
				in_str = false
			i += 1
			continue
		if c == "\"":
			in_str = true
			i += 1
			continue
		if c == "#":
			return line.substr(0, i)
		if c == "/" and i + 1 < line.length() and line[i + 1] == "/":
			if i == 0 or line[i - 1] == " " or line[i - 1] == "\t":
				return line.substr(0, i)
		i += 1
	return line

func _tokenize(s: String) -> Array:
	var toks: Array = []
	var i := 0
	while i < s.length():
		var c := s[i]
		if c == " " or c == "\t":
			i += 1
			continue
		if c == "#":
			break
		if c == "/" and i + 1 < s.length() and s[i + 1] == "/":
			if i == 0 or s[i - 1] == " " or s[i - 1] == "\t":
				break
		if c == "\"":
			var str_val := ""
			i += 1
			var closed := false
			while i < s.length():
				var ch := s[i]
				if ch == "\\" and i + 1 < s.length():
					var nxt := s[i + 1]
					match nxt:
						"n":
							str_val += "\n"
						"t":
							str_val += "\t"
						"\\":
							str_val += "\\"
						"\"":
							str_val += "\""
						_:
							str_val += "\\" + nxt
					i += 2
					continue
				if ch == "\"":
					closed = true
					i += 1
					break
				str_val += ch
				i += 1
			if not closed:
				_set_error(0, "String nao foi fechada: \"" + str_val + "\"")
				return []
			toks.append({"t": "str", "v": str_val})
			continue
		if _is_digit(c) or (c == "." and i + 1 < s.length() and _is_digit(s[i + 1])):
			var num := ""
			var dot_count := 0
			while i < s.length() and (_is_digit(s[i]) or s[i] == "."):
				if s[i] == ".":
					dot_count += 1
					if dot_count > 1:
						_set_error(0, "Numero invalido: " + num + s[i])
						return []
				num += s[i]
				i += 1
			toks.append({"t": "num", "v": num})
			continue
		if _is_word_char(c):
			var w := ""
			while i < s.length() and _is_word_char(s[i]):
				w += s[i]
				i += 1
			toks.append({"t": "word", "v": w})
			continue
		var two := ""
		if i + 1 < s.length():
			two = s.substr(i, 2)
		if two in ["==", "!=", "<=", ">=", "&&", "||"]:
			toks.append({"t": "sym", "v": two})
			i += 2
			continue
		if c in "()[],=<>+-*/%:.!":
			toks.append({"t": "sym", "v": c})
			i += 1
			continue
		_set_error(0, "Caractere desconhecido: " + c)
		return []
	return toks

func _is_digit(c: String) -> bool:
	return c >= "0" and c <= "9"

func _is_word_char(c: String) -> bool:
	if c >= "a" and c <= "z":
		return true
	if c >= "A" and c <= "Z":
		return true
	if c >= "0" and c <= "9":
		return true
	if c == "_":
		return true
	return c.unicode_at(0) > 127

# ------------------------------------------------------------------ utilidades

func _sub(arr: Array, start: int, end: int) -> Array:
	var out: Array = []
	var e: int = min(end, arr.size())
	var s: int = max(start, 0)
	for i in range(s, e):
		out.append(arr[i])
	return out

func _find_colon(tokens: Array) -> int:
	var depth := 0
	for i in range(tokens.size()):
		var tk: Dictionary = tokens[i]
		if tk["t"] != "sym":
			continue
		match tk["v"]:
			"(", "[":
				depth += 1
			")", "]":
				depth -= 1
			":":
				if depth == 0:
					return i
	return -1

func _match_phrase(toks: Array, phrase: String) -> int:
	var words := phrase.split(" ")
	if toks.size() < words.size():
		return 0
	for i in range(words.size()):
		var tk: Dictionary = toks[i]
		if tk["t"] != "word" or tk["v"].to_lower() != words[i].to_lower():
			return 0
	return words.size()

## Retorna [token_canonico, quantos_tokens_consumiu] do maior casamento.
func _match_table(toks: Array, table: Dictionary) -> Array:
	var best: Array = []
	var best_len := 0
	for phrase in table:
		var n := _match_phrase(toks, phrase)
		if n > best_len:
			best_len = n
			best = [table[phrase], n]
	return best

func _keyword_of(word: String) -> String:
	var w := word.to_lower()
	for phrase in dialect["keywords"]:
		if phrase.to_lower() == w:
			return dialect["keywords"][phrase]
	return ""

func _tokens_to_string(tokens: Array) -> String:
	var parts: Array = []
	for tk in tokens:
		parts.append(str(tk["v"]))
	return " ".join(parts)

# ------------------------------------------------------------------ parse

func _parse_block(lines: Array, i: int, indent: int) -> Array:
	var stmts: Array = []
	while i < lines.size():
		var ln: Dictionary = lines[i]
		if ln["indent"] < indent:
			break
		if ln["indent"] > indent:
			_set_error(ln["line"], "Recuo (indentacao) inesperado")
			return [stmts, i]
		var res := _parse_statement(lines, i, indent)
		if not last_error.is_empty():
			return [stmts, i]
		if not (res[0] is Dictionary and (res[0] as Dictionary).is_empty()):
			stmts.append(res[0])
		i = res[1]
	return [stmts, i]

func _parse_body(lines: Array, i: int, indent: int) -> Array:
	if i < lines.size() and lines[i]["indent"] > indent:
		return _parse_block(lines, i, lines[i]["indent"])
	return [[], i]

func _parse_statement(lines: Array, i: int, indent: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var line_no: int = ln["line"]
	if toks.is_empty():
		return [{}, i + 1]

	# 1) eventos
	var ev: Array = _match_table(toks, dialect["events"])
	if not ev.is_empty():
		return _parse_event(lines, i, indent, ev[0], ev[1])

	# 2) definicao de variavel: "definir x = ..." / "set x = ..."
	if (
		toks.size() >= 3
		and toks[0]["t"] == "word"
		and toks[1]["t"] == "word"
		and toks[2]["t"] == "sym"
		and toks[2]["v"] == "="
		and _keyword_of(toks[0]["v"]) == "define"
	):
		return _parse_define(lines, i, indent)

	# Comandos de varias palavras que comecam com uma palavra-chave, como
	# "set text", devem ser reconocidos antes do bloco de estruturas.
	var multi_cmd: Array = _match_table(toks, dialect["commands"])
	if not multi_cmd.is_empty() and multi_cmd[1] > 1:
		return _parse_command(lines, i, multi_cmd[0], multi_cmd[1])

	# 3) palavras-chave de estrutura
	var kw: Array = _match_table(toks, dialect["keywords"])
	if not kw.is_empty():
		match kw[0]:
			"if":
				return _parse_if(lines, i, indent)
			"while":
				return _parse_while(lines, i, indent)
			"repeat":
				return _parse_repeat(lines, i, indent)
			"for":
				return _parse_for(lines, i, indent)
			"func":
				return _parse_func(lines, i, indent)
			"break":
				return [{"k": "break", "line": line_no}, i + 1]
			"continue":
				return [{"k": "continue", "line": line_no}, i + 1]
			"return":
				return _parse_return(lines, i, kw[1])
			"define":
				return _parse_define(lines, i, indent)
			"elif", "else":
				_set_error(line_no, "'senao' sem 'se' correspondente")
				return [{}, i]
			_:
				_set_error(line_no, "Expressao solta: " + _tokens_to_string(toks))
				return [{}, i]

	# 4) atribuicao: x = ...
	if toks.size() >= 2 and toks[0]["t"] == "word" and toks[1]["t"] == "sym" and toks[1]["v"] == "=":
		return _parse_assign(lines, i)

	# 5) comando conhecido
	var cmd: Array = _match_table(toks, dialect["commands"])
	if not cmd.is_empty():
		return _parse_command(lines, i, cmd[0], cmd[1])

	# 6) comando desconhecido: vira chamada de metodo no no alvo.
	# Se estiver entre parenteses, tambem pode ser uma funcao do script.
	if toks[0]["t"] == "word":
		if (
			toks.size() >= 2
			and toks[1]["t"] == "sym" and toks[1]["v"] == "("
			and toks[toks.size() - 1]["t"] == "sym" and toks[toks.size() - 1]["v"] == ")"
		):
			var inner := _sub(toks, 2, toks.size() - 1)
			var call_args := _split_args(inner, line_no)
			if not last_error.is_empty():
				return [{}, i]
			return [{
				"k": "function_call",
				"name": toks[0]["v"].to_lower(),
				"args": call_args,
				"line": line_no,
			}, i + 1]
		return _parse_command(lines, i, toks[0]["v"].to_lower(), 1)

	_set_error(line_no, "Instrucao nao reconhecida: " + _tokens_to_string(toks))
	return [{}, i]

func _parse_event(lines: Array, i: int, indent: int, event_name: String, consumed: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var rest := _sub(toks, consumed, toks.size())
	var colon := _find_colon(rest)
	if colon < 0:
		_set_error(ln["line"], "Faltou ':' no evento")
		return [{}, i]
	var event_args := _strip_outer_call(_sub(rest, 0, colon))
	var args := _split_args(event_args, ln["line"])
	if not last_error.is_empty():
		return [{}, i]
	var res := _parse_body(lines, i + 1, indent)
	if not last_error.is_empty():
		return [{}, i]
	var entry := {"body": res[0], "args": args, "line": ln["line"]}
	if not events.has(event_name):
		events[event_name] = []
	events[event_name].append(entry)
	return [{}, res[1]]

func _parse_if(lines: Array, i: int, indent: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var kw: Array = _match_table(toks, dialect["keywords"])
	var rest := _sub(toks, kw[1], toks.size())
	var colon := _find_colon(rest)
	if colon < 0:
		_set_error(ln["line"], "Faltou ':' no 'se'")
		return [{}, i]
	var stmt := {
		"k": "if",
		"cond": _sub(rest, 0, colon),
		"body": [],
		"elifs": [],
		"else_body": [],
		"line": ln["line"],
	}
	var res := _parse_body(lines, i + 1, indent)
	if not last_error.is_empty():
		return [{}, i]
	stmt["body"] = res[0]
	var next_i: int = res[1]
	while next_i < lines.size() and lines[next_i]["indent"] == indent:
		var l2: Dictionary = lines[next_i]
		var t2: Array = l2["tokens"]
		var kw2: Array = _match_table(t2, dialect["keywords"])
		if kw2.is_empty():
			break
		if kw2[0] == "elif":
			var rest2 := _sub(t2, kw2[1], t2.size())
			var c2 := _find_colon(rest2)
			if c2 < 0:
				_set_error(l2["line"], "Faltou ':' no 'senao se'")
				return [{}, i]
			var elif_stmt := {"cond": _sub(rest2, 0, c2), "body": [], "line": l2["line"]}
			var r2 := _parse_body(lines, next_i + 1, indent)
			if not last_error.is_empty():
				return [{}, i]
			elif_stmt["body"] = r2[0]
			(stmt["elifs"] as Array).append(elif_stmt)
			next_i = r2[1]
		elif kw2[0] == "else":
			var r3 := _parse_body(lines, next_i + 1, indent)
			if not last_error.is_empty():
				return [{}, i]
			stmt["else_body"] = r3[0]
			next_i = r3[1]
			break
		else:
			break
	return [stmt, next_i]

func _parse_while(lines: Array, i: int, indent: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var kw: Array = _match_table(toks, dialect["keywords"])
	var rest := _sub(toks, kw[1], toks.size())
	var colon := _find_colon(rest)
	if colon < 0:
		_set_error(ln["line"], "Faltou ':' no 'enquanto'")
		return [{}, i]
	var stmt := {"k": "while", "cond": _sub(rest, 0, colon), "body": [], "line": ln["line"]}
	var res := _parse_body(lines, i + 1, indent)
	if not last_error.is_empty():
		return [{}, i]
	stmt["body"] = res[0]
	return [stmt, res[1]]

func _parse_repeat(lines: Array, i: int, indent: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var kw: Array = _match_table(toks, dialect["keywords"])
	var rest := _sub(toks, kw[1], toks.size())
	var colon := _find_colon(rest)
	if colon < 0:
		_set_error(ln["line"], "Faltou ':' no 'repita'")
		return [{}, i]
	var stmt := {"k": "repeat", "count": _sub(rest, 0, colon), "body": [], "line": ln["line"]}
	var res := _parse_body(lines, i + 1, indent)
	if not last_error.is_empty():
		return [{}, i]
	stmt["body"] = res[0]
	return [stmt, res[1]]

func _parse_for(lines: Array, i: int, indent: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var kw: Array = _match_table(toks, dialect["keywords"])
	var consumed: int = kw[1]
	if consumed >= toks.size() or toks[consumed]["t"] != "word":
		_set_error(ln["line"], "Faltou a variavel do 'para cada'")
		return [{}, i]
	var var_name: String = toks[consumed]["v"]
	consumed += 1
	if consumed >= toks.size() or _keyword_of(toks[consumed]["v"]) != "in":
		_set_error(ln["line"], "Faltou 'em'/'in' no 'para cada'")
		return [{}, i]
	consumed += 1
	var rest := _sub(toks, consumed, toks.size())
	var colon := _find_colon(rest)
	if colon < 0:
		_set_error(ln["line"], "Faltou ':' no 'para cada'")
		return [{}, i]
	var stmt := {
		"k": "for",
		"var": var_name,
		"list": _sub(rest, 0, colon),
		"body": [],
		"line": ln["line"],
	}
	var res := _parse_body(lines, i + 1, indent)
	if not last_error.is_empty():
		return [{}, i]
	stmt["body"] = res[0]
	return [stmt, res[1]]

func _parse_func(lines: Array, i: int, indent: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var kw: Array = _match_table(toks, dialect["keywords"])
	var consumed: int = kw[1]
	if consumed >= toks.size() or toks[consumed]["t"] != "word":
		_set_error(ln["line"], "Faltou o nome da funcao")
		return [{}, i]
	var fname: String = toks[consumed]["v"]
	consumed += 1
	var params: Array = []
	if consumed < toks.size() and toks[consumed]["t"] == "sym" and toks[consumed]["v"] == "(":
		consumed += 1
		while consumed < toks.size():
			var tk: Dictionary = toks[consumed]
			if tk["t"] == "sym" and tk["v"] == ")":
				break
			if tk["t"] == "word":
				params.append(tk["v"])
			consumed += 1
		consumed += 1
	if consumed >= toks.size() or not (toks[consumed]["t"] == "sym" and toks[consumed]["v"] == ":"):
		_set_error(ln["line"], "Faltou ':' na funcao '" + fname + "'")
		return [{}, i]
	var res := _parse_body(lines, i + 1, indent)
	if not last_error.is_empty():
		return [{}, i]
	functions[fname.to_lower()] = {"params": params, "body": res[0], "line": ln["line"]}
	return [{"k": "func", "name": fname, "line": ln["line"]}, res[1]]

func _parse_define(lines: Array, i: int, _indent: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var kw: Array = _match_table(toks, dialect["keywords"])
	var consumed: int = kw[1]
	if consumed >= toks.size() or toks[consumed]["t"] != "word":
		_set_error(ln["line"], "Faltou o nome da variavel")
		return [{}, i]
	var name: String = toks[consumed]["v"]
	consumed += 1
	if consumed >= toks.size() or not (toks[consumed]["t"] == "sym" and toks[consumed]["v"] == "="):
		_set_error(ln["line"], "Faltou '=' na definicao de '" + name + "'")
		return [{}, i]
	consumed += 1
	var value_tokens := _sub(toks, consumed, toks.size())
	if value_tokens.is_empty():
		_set_error(ln["line"], "Faltou o valor de '" + name + "'")
		return [{}, i]
	return [{"k": "define", "name": name, "value": value_tokens, "line": ln["line"]}, i + 1]

func _parse_assign(lines: Array, i: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var name: String = toks[0]["v"]
	var value_tokens := _sub(toks, 2, toks.size())
	if value_tokens.is_empty():
		_set_error(ln["line"], "Faltou o valor de '" + name + "'")
		return [{}, i]
	return [{"k": "assign", "name": name, "value": value_tokens, "line": ln["line"]}, i + 1]

func _parse_return(lines: Array, i: int, consumed: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var rest := _sub(toks, consumed, toks.size())
	var stmt := {"k": "return", "value": [], "line": ln["line"]}
	if not rest.is_empty():
		var parts := _split_args(rest, ln["line"])
		if not last_error.is_empty():
			return [{}, i]
		if parts.size() > 1:
			_set_error(ln["line"], "'retorne' aceita apenas um valor")
			return [{}, i]
		if parts.size() == 1:
			stmt["value"] = parts[0]
	return [stmt, i + 1]

func _parse_command(lines: Array, i: int, p_name: String, consumed: int) -> Array:
	var ln: Dictionary = lines[i]
	var toks: Array = ln["tokens"]
	var rest := _sub(toks, consumed, toks.size())
	var args := _split_args(_strip_outer_call(rest), ln["line"])
	if not last_error.is_empty():
		return [{}, i]
	return [{"k": "call", "name": p_name, "args": args, "line": ln["line"]}, i + 1]

## Remove os parenteses que cercam uma lista completa de argumentos,
## por exemplo print("ola", "mundo") ou on_key("espaco").
func _strip_outer_call(tokens: Array) -> Array:
	if tokens.size() < 2:
		return tokens
	if not (tokens[0]["t"] == "sym" and tokens[0]["v"] == "("):
		return tokens
	if not (tokens[tokens.size() - 1]["t"] == "sym" and tokens[tokens.size() - 1]["v"] == ")"):
		return tokens
	var depth := 0
	for i in range(tokens.size()):
		var tk: Dictionary = tokens[i]
		if tk["t"] != "sym":
			continue
		if tk["v"] == "(":
			depth += 1
		elif tk["v"] == ")":
			depth -= 1
			if depth == 0 and i < tokens.size() - 1:
				return tokens
	return _sub(tokens, 1, tokens.size() - 1)

func _filter_separators(tokens: Array) -> Array:
	var out: Array = []
	var depth := 0
	for tk in tokens:
		if tk["t"] == "sym":
			match tk["v"]:
				"(", "[":
					depth += 1
				")", "]":
					depth -= 1
				",":
					if depth == 0:
						continue
		if depth == 0 and tk["t"] == "word" and tk["v"].to_lower() in ["em", "at", "in"]:
			continue
		out.append(tk)
	return out

## Divide os tokens em varias expressoes (uma para cada argumento).
func _split_args(tokens: Array, line_no: int) -> Array:
	var filtered := _filter_separators(tokens)
	var out: Array = []
	if filtered.is_empty():
		return out
	var p := ExprParser.new(filtered, {}, self, false)
	while p.has_more():
		var start: int = p.pos
		p.parse()
		if not last_error.is_empty():
			return []
		if p.pos == start:
			_set_error(line_no, "Nao entendi a expressao: " + _tokens_to_string(filtered))
			return []
		out.append(_sub(filtered, start, p.pos))
	return out

# ------------------------------------------------------------------ execucao

# A execucao usa uma maquina virtual com pilha de frames (como Python).
# Cada "tarefa" (um evento em execucao) tem sua propria pilha de controle.
# O no chama tick(delta) a cada frame; e isso que avanca a execucao.
# "esperar N" apenas guarda um tempo na tarefa, sem travar o jogo.

## Avanca a execucao de todas as tarefas em 'delta' segundos.
func tick(delta: float) -> void:
	if not last_error.is_empty():
		return

	# Initializadores do topo precisam terminar antes de on_start. Eles formam
	# uma tarefa comum e podem conter esperas sem travar o motor.
	if _start_pending:
		if _tasks.is_empty():
			_start_pending = false
			_start_event("on_start", [], false, "on_start")
			return
		var initial_task: Dictionary = _tasks[0]
		if float(initial_task["wait"]) > 0.0:
			initial_task["wait"] = maxf(0.0, float(initial_task["wait"]) - delta)
			if float(initial_task["wait"]) > 0.0:
				return
		_run_task(initial_task)
		if not last_error.is_empty():
			return
		if not (initial_task["stack"] as Array).is_empty():
			return
		_tasks.erase(initial_task)
		_start_pending = false
		_start_event("on_start", [], false, "on_start")

	if _tasks.is_empty():
		return
	var finished: Array = []
	for task in _tasks.duplicate():
		if float(task["wait"]) > 0.0:
			task["wait"] = maxf(0.0, float(task["wait"]) - delta)
			if float(task["wait"]) > 0.0:
				continue
		_run_task(task)
		if not last_error.is_empty():
			return
		if task["stack"].is_empty():
			finished.append(task)
	for t in finished:
		_tasks.erase(t)

func is_busy() -> bool:
	return not _tasks.is_empty()

## Remove todas as tarefas em execucao (usado por stop()/reload()).
func clear_tasks() -> void:
	_tasks.clear()
	_start_pending = false

func has_task(key: String) -> bool:
	for t in _tasks:
		if str(t.get("key", "")) == key:
			return true
	return false

func start() -> void:
	if _start_pending:
		return
	if ast.is_empty():
		_start_event("on_start", [], false, "on_start")
		return
	_start_pending = true
	var initial_task: Dictionary = {
		"name": "__top_level__",
		"key": "__top_level__",
		"line": 1,
		"scope": variables,
		"wait": 0.0,
		"did_wait": false,
		"stack": [{"body": ast, "ip": 0, "scope": variables, "kind": "block"}],
		"return_value": null,
	}
	_tasks.insert(0, initial_task)

func run_event(ename: String, args: Array, key: String = "") -> void:
	_start_event(ename, args, false, key)

func run_event_matching(ename: String, args: Array, key: String = "") -> void:
	_start_event(ename, args, true, key)

## Dispara somente o evento de indice index (usado pelos temporizadores).
func run_event_at(ename: String, index: int, args: Array, key: String = "") -> void:
	_start_event(ename, args, false, key, index)

func call_event(ename: String, args: Array = []) -> void:
	_start_event(ename, args, false, "")

func has_event(ename: String) -> bool:
	return events.has(ename)

func get_event_names() -> Array:
	return events.keys()

func get_function_names() -> Array:
	return functions.keys()

func get_variables() -> Dictionary:
	return variables

func _start_event(ename: String, args: Array, matching: bool, key: String, event_index: int = -1) -> void:
	if not events.has(ename):
		return
	if key != "" and has_task(key):
		return
	for i in range(events[ename].size()):
		var e: Dictionary = events[ename][i]
		if event_index >= 0 and i != event_index:
			continue
		if matching and not _event_matches(e, args):
			continue
		_bind_event_args(e, args)
		_tasks.append({
			"name": ename,
			"key": key if key != "" else ename,
			"line": e["line"],
			"scope": variables,
			"wait": 0.0,
			"did_wait": false,
			"stack": [{"body": e["body"], "ip": 0, "scope": variables, "kind": "block"}],
			"return_value": null,
		})

## So executa os blocos cujos argumentos declarados batem com os argumentos
## passados (usado em "ao apertar 'tecla'" / "on key 'space'").
func _event_matches(e: Dictionary, args: Array) -> bool:
	for j in range(e["args"].size()):
		if j >= args.size():
			return false
		if str(_eval(e["args"][j], variables)) != str(args[j]):
			return false
	return true

func _bind_event_args(e: Dictionary, args: Array) -> void:
	variables["__args__"] = args
	for j in range(e["args"].size()):
		var v = _eval(e["args"][j], variables)
		variables["__arg" + str(j) + "__"] = v

func _run_task(task: Dictionary) -> void:
	var guard := 0
	while not task["stack"].is_empty():
		guard += 1
		if guard > max_steps:
			_set_error(0, "Loop excedeu o limite de iteracoes (use 'esperar' dentro do loop)")
			return
		if float(task["wait"]) > 0.0:
			return
		var frame: Dictionary = task["stack"].back()
		var body: Array = frame["body"]
		if int(frame["ip"]) >= body.size():
			_finish_frame(frame, task)
			continue
		var stmt: Dictionary = body[int(frame["ip"])]
		frame["ip"] = int(frame["ip"]) + 1
		var st := _exec_stmt(stmt, frame, task)
		if not last_error.is_empty():
			return
		if float(task["wait"]) > 0.0:
			return
		var status: String = st["status"]
		if status == "break" or status == "continue":
			_handle_break_continue(status, task)
			continue
		if status == "return":
			_handle_return(task)
			continue

func _finish_frame(frame: Dictionary, task: Dictionary) -> void:
	if frame["kind"] == "loop":
		_restart_loop(frame, task)
	else:
		task["stack"].pop_back()

func _restart_loop(frame: Dictionary, task: Dictionary) -> void:
	match frame["loop_type"]:
		"while":
			if _truthy(_eval(frame["cond"], frame["scope"])):
				frame["ip"] = 0
			else:
				task["stack"].pop_back()
		"repeat":
			frame["count"] = int(frame["count"]) - 1
			if int(frame["count"]) > 0:
				frame["ip"] = 0
			else:
				task["stack"].pop_back()
		"for":
			frame["index"] = int(frame["index"]) + 1
			var lst: Array = frame["list"]
			if int(frame["index"]) < lst.size():
				_assign_var(frame["var"], lst[int(frame["index"])], frame["scope"], true)
				frame["ip"] = 0
			else:
				task["stack"].pop_back()

func _handle_break_continue(status: String, task: Dictionary) -> void:
	while not task["stack"].is_empty():
		var f: Dictionary = task["stack"].back()
		if f["kind"] == "loop":
			if status == "break":
				task["stack"].pop_back()
			else:
				_restart_loop(f, task)
			return
		if f["kind"] == "function":
			_set_error(0, "'pare'/'continue' fora de um loop")
			return
		task["stack"].pop_back()
	_set_error(0, "'pare'/'continue' fora de um loop")

func _handle_return(task: Dictionary) -> void:
	while not task["stack"].is_empty():
		var f: Dictionary = task["stack"].pop_back()
		if f["kind"] == "function":
			f["return_value"] = task["return_value"]
			return
	task["stack"].clear()

func _exec_stmt(stmt: Dictionary, frame: Dictionary, task: Dictionary) -> Dictionary:
	if not last_error.is_empty():
		return _normal()
	var line: int = stmt.get("line", 0)
	var scope: Dictionary = frame["scope"]
	match stmt["k"]:
		"function_call":
			var direct_args: Array = []
			for a in stmt["args"]:
				direct_args.append(_eval(a, scope))
			if not last_error.is_empty():
				return _normal()
			var direct_name: String = stmt["name"]
			if functions.has(direct_name):
				call_function(direct_name, direct_args)
			elif host == null:
				_set_error(line, "Nenhum host para executar a acao: " + direct_name)
			else:
				host.do_action(direct_name, direct_args, line)
			return _normal()
		"call":
			var args: Array = []
			for a in stmt["args"]:
				args.append(_eval(a, scope))
			if not last_error.is_empty():
				return _normal()
			var name: String = stmt["name"]
			if name == "wait":
				task["wait"] = maxf(0.0, float(args[0]) if args.size() > 0 else 0.0)
				task["did_wait"] = true
			else:
				if host == null:
					_set_error(line, "Nenhum host para executar a acao: " + name)
					return _normal()
				host.do_action(name, args, line)
			return _normal()
		"assign":
			_assign_var(stmt["name"], _eval(stmt["value"], scope), scope, false)
			return _normal()
		"define":
			_assign_var(stmt["name"], _eval(stmt["value"], scope), scope, true)
			return _normal()
		"return":
			task["return_value"] = _eval(stmt["value"], scope) if not stmt["value"].is_empty() else null
			return {"status": "return", "value": null}
		"break":
			return {"status": "break", "value": null}
		"continue":
			return {"status": "continue", "value": null}
		"if":
			return _exec_if(stmt, frame, task)
		"while":
			return _exec_while(stmt, frame, task)
		"repeat":
			return _exec_repeat(stmt, frame, task)
		"for":
			return _exec_for(stmt, frame, task)
		"func":
			return _normal()
	return _normal()

func _push_block(task: Dictionary, body: Array, scope: Dictionary) -> void:
	if body.is_empty():
		return
	task["stack"].append({"body": body, "ip": 0, "scope": scope, "kind": "block"})

func _exec_if(stmt: Dictionary, frame: Dictionary, task: Dictionary) -> Dictionary:
	var scope: Dictionary = frame["scope"]
	if _truthy(_eval(stmt["cond"], scope)):
		_push_block(task, stmt["body"], scope)
		return _normal()
	for e in stmt["elifs"]:
		if _truthy(_eval(e["cond"], scope)):
			_push_block(task, e["body"], scope)
			return _normal()
	if not stmt["else_body"].is_empty():
		_push_block(task, stmt["else_body"], scope)
	return _normal()

func _exec_while(stmt: Dictionary, frame: Dictionary, task: Dictionary) -> Dictionary:
	if not _truthy(_eval(stmt["cond"], frame["scope"])):
		return _normal()
	task["stack"].append({
		"body": stmt["body"],
		"ip": 0,
		"scope": frame["scope"],
		"kind": "loop",
		"loop_type": "while",
		"cond": stmt["cond"],
		"line": stmt["line"],
	})
	return _normal()

func _exec_repeat(stmt: Dictionary, frame: Dictionary, task: Dictionary) -> Dictionary:
	var n := int(_eval(stmt["count"], frame["scope"]))
	if n <= 0:
		return _normal()
	task["stack"].append({
		"body": stmt["body"],
		"ip": 0,
		"scope": frame["scope"],
		"kind": "loop",
		"loop_type": "repeat",
		"count": n,
		"line": stmt["line"],
	})
	return _normal()

func _exec_for(stmt: Dictionary, frame: Dictionary, task: Dictionary) -> Dictionary:
	var list = _eval(stmt["list"], frame["scope"])
	if list is String:
		var chars: Array = []
		var s: String = list
		for i in range(s.length()):
			chars.append(s[i])
		list = chars
	if not (list is Array):
		return _normal()
	if (list as Array).is_empty():
		return _normal()
	_assign_var(stmt["var"], (list as Array)[0], frame["scope"], true)
	task["stack"].append({
		"body": stmt["body"],
		"ip": 0,
		"scope": frame["scope"],
		"kind": "loop",
		"loop_type": "for",
		"list": list,
		"index": 0,
		"var": stmt["var"],
		"line": stmt["line"],
	})
	return _normal()

## Chama uma funcao definida no script (sincrona; nao pode usar 'esperar').
func call_function(fname: String, args: Array = []):
	var function_key := fname.to_lower()
	if not functions.has(function_key):
		_set_error(0, "Funcao nao encontrada: " + fname)
		return null
	var f: Dictionary = functions[function_key]
	var scope := {"__parent__": variables}
	for j in range(f["params"].size()):
		scope[f["params"][j]] = args[j] if j < args.size() else null
	var task := {
		"name": "",
		"key": "",
		"line": f["line"],
		"scope": scope,
		"wait": 0.0,
		"did_wait": false,
		"stack": [{"body": f["body"], "ip": 0, "scope": scope, "kind": "function", "return_value": null}],
		"return_value": null,
	}
	_run_task(task)
	if not last_error.is_empty():
		return null
	if float(task["wait"]) > 0.0:
		_set_error(f["line"], "'esperar' nao pode ser usado dentro de uma funcao")
		return null
	return task["return_value"]

# ------------------------------------------------------------------ variaveis / expressoes

func _scope_has(p_name: String, p_scope: Dictionary) -> bool:
	var s = p_scope
	while s != null:
		if s.has(p_name):
			return true
		s = s.get("__parent__", null)
	return false

func _lookup(p_name: String, p_scope: Dictionary):
	var s = p_scope
	while s != null:
		if s.has(p_name):
			return s[p_name]
		s = s.get("__parent__", null)
	return null

func _assign_var(p_name: String, p_value, p_scope: Dictionary, p_define: bool) -> void:
	if p_define:
		p_scope[p_name] = p_value
		return
	var s = p_scope
	while s != null:
		if s.has(p_name):
			s[p_name] = p_value
			return
		s = s.get("__parent__", null)
	p_scope[p_name] = p_value

func _truthy(v) -> bool:
	if v is bool:
		return v
	if v == null:
		return false
	if typeof(v) == TYPE_INT or typeof(v) == TYPE_FLOAT:
		return v != 0
	if typeof(v) == TYPE_STRING:
		return not (v as String).is_empty()
	if typeof(v) == TYPE_ARRAY:
		return not (v as Array).is_empty()
	return bool(v)

func eval_tokens(tokens: Array, scope: Dictionary = {}) -> Variant:
	if tokens.is_empty():
		return null
	return _eval(tokens, scope)

func _eval(tokens: Array, scope: Dictionary):
	if tokens.is_empty():
		return null
	var p := ExprParser.new(tokens, scope, self, true)
	var value = p.parse()
	if not last_error.is_empty():
		return null
	if p.has_more():
		_set_error(0, "Expressao invalida: " + _tokens_to_string(tokens))
		return null
	return value

# ------------------------------------------------------------------ interpretador de expressoes

class ExprParser:
	var toks: Array
	var pos: int = 0
	var scope: Dictionary
	var core = null
	var strict: bool = true

	func _init(p_toks: Array, p_scope: Dictionary, p_core, p_strict: bool = true) -> void:
		toks = p_toks
		scope = p_scope
		core = p_core
		strict = p_strict

	func has_more() -> bool:
		return pos < toks.size()

	func parse():
		if toks.is_empty():
			return null
		return _or()

	func _cur() -> Dictionary:
		if pos < toks.size():
			return toks[pos]
		return {"t": "eof", "v": ""}

	func _is_sym(v: String) -> bool:
		var t := _cur()
		return t["t"] == "sym" and t["v"] == v

	func _is_word(w: String) -> bool:
		var t := _cur()
		return t["t"] == "word" and t["v"].to_lower() == w

	func _advance() -> Dictionary:
		var t := _cur()
		pos += 1
		return t

	func _err(msg: String) -> void:
		if strict:
			core._set_error(0, msg)

	func _truthy(v) -> bool:
		return core._truthy(v)

	func _or():
		var v = _and()
		while _is_word("or") or _is_word("ou") or _is_sym("||"):
			_advance()
			var r = _and()
			v = _truthy(v) or _truthy(r)
		return v

	func _and():
		var v = _not()
		while _is_word("and") or _is_word("e") or _is_sym("&&"):
			_advance()
			var r = _not()
			v = _truthy(v) and _truthy(r)
		return v

	func _not():
		if _is_word("not") or _is_word("nao") or _is_word("não") or _is_sym("!"):
			_advance()
			return not _truthy(_not())
		return _compare()

	func _compare():
		var v = _add()
		while true:
			var op := ""
			if _is_sym("==") or _is_sym("!=") or _is_sym("<") or _is_sym(">") or _is_sym("<=") or _is_sym(">="):
				op = _advance()["v"]
			else:
				break
			var r = _add()
			match op:
				"==":
					v = v == r
				"!=":
					v = v != r
				"<":
					v = _cmp(v, r) < 0
				">":
					v = _cmp(v, r) > 0
				"<=":
					v = _cmp(v, r) <= 0
				">=":
					v = _cmp(v, r) >= 0
		return v

	func _cmp(a, b) -> float:
		if (typeof(a) == TYPE_INT or typeof(a) == TYPE_FLOAT) and (typeof(b) == TYPE_INT or typeof(b) == TYPE_FLOAT):
			return float(a) - float(b)
		var sa := str(a)
		var sb := str(b)
		if sa < sb:
			return -1.0
		if sa > sb:
			return 1.0
		return 0.0

	func _add():
		var v = _mul()
		while _is_sym("+") or _is_sym("-"):
			var op: String = _advance()["v"]
			var r = _mul()
			if op == "+":
				if typeof(v) == TYPE_STRING or typeof(r) == TYPE_STRING:
					v = str(v) + str(r)
				elif v == null or r == null:
					_err("Operacao com valor nulo")
					return null
				else:
					v = v + r
			else:
				if v == null or r == null:
					_err("Operacao com valor nulo")
					return null
				v = v - r
		return v

	func _mul():
		var v = _unary()
		while _is_sym("*") or _is_sym("/") or _is_sym("%"):
			var op: String = _advance()["v"]
			var r = _unary()
			if v == null or r == null:
				_err("Operacao com valor nulo")
				return null
			match op:
				"*":
					v = v * r
				"/":
					if float(r) == 0.0:
						_err("Divisao por zero")
						return 0.0
					v = float(v) / float(r)
				"%":
					if int(r) == 0:
						_err("Resto de divisao por zero")
						return 0
					v = int(v) % int(r)
		return v

	func _unary():
		if _is_sym("-"):
			_advance()
			return -_unary()
		if _is_sym("+"):
			_advance()
			return _unary()
		return _primary()

	func _primary():
		if pos >= toks.size():
			_err("Expressao incompleta")
			return null
		var t := _cur()
		if t["t"] == "num":
			_advance()
			var number := str(t["v"])
			if number.contains("."):
				return number.to_float()
			return number.to_int()
		if t["t"] == "str":
			_advance()
			return t["v"]
		if t["t"] == "sym" and t["v"] == "(":
			_advance()
			var v = _or()
			if not _is_sym(")"):
				_err("Faltou ')'")
				return null
			_advance()
			return v
		if t["t"] == "sym" and t["v"] == "[":
			_advance()
			var arr: Array = []
			while not _is_sym("]"):
				arr.append(_or())
				if _is_sym(","):
					_advance()
				elif not _is_sym("]"):
					_err("Faltou ',' ou ']'")
					return null
			_advance()
			return arr
		if t["t"] == "word":
			var w: String = t["v"]
			var lw := w.to_lower()
			if pos + 1 < toks.size() and toks[pos + 1]["t"] == "sym" and toks[pos + 1]["v"] == "(":
				_advance()
				_advance()
				var args: Array = []
				if not _is_sym(")"):
					while true:
						args.append(_or())
						if _is_sym(","):
							_advance()
							continue
						break
				if not _is_sym(")"):
					_err("Faltou ')' na funcao '" + w + "'")
					return null
				_advance()
				return _call_func(lw, args)
			if lw == "verdadeiro" or lw == "true":
				_advance()
				return true
			if lw == "falso" or lw == "false":
				_advance()
				return false
			if lw == "nulo" or lw == "null" or lw == "none":
				_advance()
				return null
			_advance()
			if not strict:
				return 0
			if not core._scope_has(w, scope):
				_err("Variavel nao definida: " + w)
				return null
			return core._lookup(w, scope)
		_err("Token inesperado: " + str(t["v"]))
		return null

	func _make_range(args: Array) -> Array:
		var start := 0
		var stop := 0
		var step := 1
		match args.size():
			1:
				stop = int(args[0])
			2:
				start = int(args[0])
				stop = int(args[1])
			3:
				start = int(args[0])
				stop = int(args[1])
				step = int(args[2])
			_:
				_err("range espera 1, 2 ou 3 argumentos")
				return []
		if step == 0:
			_err("range nao pode ter passo zero")
			return []
		var values: Array = []
		var n := start
		var guard := 0
		while (step > 0 and n < stop) or (step < 0 and n > stop):
			values.append(n)
			n += step
			guard += 1
			if guard > 100000:
				_err("range gerou mais de 100000 valores")
				break
		return values

	func _call_func(fname: String, args: Array):
		if not strict:
			return 0
		if core.functions.has(fname):
			return core.call_function(fname, args)
		match fname:
			"key", "tecla":
				if args.size() >= 1 and core.host != null:
					return core.host.is_key_pressed(str(args[0]))
				return false
			"mouse_x":
				return core.host.get_mouse_x() if core.host != null else 0.0
			"mouse_y":
				return core.host.get_mouse_y() if core.host != null else 0.0
			"time", "tempo":
				return core.host.get_time() if core.host != null else 0.0
			"abs":
				return absf(float(args[0])) if args.size() >= 1 else 0.0
			"min":
				return min(args[0], args[1]) if args.size() >= 2 else 0
			"max":
				return max(args[0], args[1]) if args.size() >= 2 else 0
			"round", "arredonda":
				return roundi(float(args[0])) if args.size() >= 1 else 0
			"random", "aleatorio", "aleatório":
				if args.size() >= 2:
					return randi_range(int(args[0]), int(args[1]))
				return randi_range(0, 100)
			"range":
				return _make_range(args)
			"length", "comprimento", "len":
				if args.size() >= 1 and args[0] is Array:
					return (args[0] as Array).size()
				if args.size() >= 1 and args[0] is String:
					return (args[0] as String).length()
				return 0
			"int":
				return int(args[0]) if args.size() >= 1 else 0
			"float":
				return float(args[0]) if args.size() >= 1 else 0.0
			"num", "numero", "número", "number":
				return float(args[0]) if args.size() >= 1 else 0.0
			"str", "texto", "string":
				return str(args[0]) if args.size() >= 1 else ""
			_:
				_err("Funcao desconhecida: " + fname)
				return null
		return null
