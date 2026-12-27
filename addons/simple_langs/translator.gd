extends RefCounted
## Tradutor didactico de C, C++ e Lua para os tokens canônicos do EasyScript.
##
## Este não é um compilador C/C++ nem um runtime Lua completo. Ele reconhece um
## subconjunto usado nos exemplos e devolve linhas já normalizadas para a VM.
## Construções não suportadas geram erro com a linha original.

const TYPE_WORDS := [
	"int", "void", "float", "double", "char", "bool", "long", "short",
	"unsigned", "signed", "size_t", "auto", "const", "static", "extern",
	"register", "volatile",
]

var dialect_id: String = "c"
var source: String = ""
var scan_pos: int = 0
var scan_line: int = 1
var tokens: Array = []
var pos: int = 0
var lines: Array = []
var error: String = ""
var error_line: int = 0


func translate(id: String, text: String) -> Dictionary:
	dialect_id = id
	source = text
	scan_pos = 0
	scan_line = 1
	tokens = []
	pos = 0
	lines = []
	error = ""
	error_line = 0
	_tokenize()
	if not error.is_empty():
		return _result()
	if dialect_id == "lua":
		_prepare_lua()
	else:
		_c_sequence(0, false)
		if error.is_empty() and pos < tokens.size():
			_fail("Bloco nao fechado", int(tokens[pos].get("line", 1)))
	return _result()


func _result() -> Dictionary:
	return {
		"ok": error.is_empty(),
		"lines": lines if error.is_empty() else [],
		"error": error,
		"line": error_line,
	}


func _fail(message: String, line: int) -> void:
	if error.is_empty():
		error = message
		error_line = line


func _token(kind: String, value: String, line: int) -> Dictionary:
	return {"t": kind, "v": value, "line": line}


func _word(value: String, line: int) -> Dictionary:
	return _token("word", value, line)


func _sym(value: String, line: int) -> Dictionary:
	return _token("sym", value, line)


func _num(value: String, line: int) -> Dictionary:
	return _token("num", value, line)


func _is_word(token: Dictionary, value: String) -> bool:
	return token["t"] == "word" and str(token["v"]).to_lower() == value


func _is_sym(token: Dictionary, value: String) -> bool:
	return token["t"] == "sym" and str(token["v"]) == value


func _lower(token: Dictionary) -> String:
	return str(token["v"]).to_lower() if token["t"] == "word" else ""


func _is_word_char(c: String) -> bool:
	if c >= "a" and c <= "z":
		return true
	if c >= "A" and c <= "Z":
		return true
	if c >= "0" and c <= "9":
		return true
	if c == "_":
		return true
	return not c.is_empty() and c.unicode_at(0) > 127


# ------------------------------------------------------------------ lexer

func _tokenize() -> void:
	while scan_pos < source.length() and error.is_empty():
		var c := source[scan_pos]
		if c == " " or c == "\t" or c == "\r" or c == "\n":
			if c == "\n":
				scan_line += 1
			scan_pos += 1
			continue
		if dialect_id != "lua" and source.substr(scan_pos, 2) == "//":
			_skip_line()
			continue
		if dialect_id != "lua" and source.substr(scan_pos, 2) == "/*":
			_skip_c_comment()
			continue
		if dialect_id == "lua" and source.substr(scan_pos, 2) == "--":
			_skip_lua_comment()
			continue
		if dialect_id != "lua" and c == "#":
			_skip_line()
			continue
		if c == "\"" or c == "'":
			_read_string(c)
			continue
		if dialect_id == "lua" and source.substr(scan_pos, 2) == "[[":
			_read_long_string()
			continue
		if (c >= "0" and c <= "9") or (
			c == "." and scan_pos + 1 < source.length()
			and source[scan_pos + 1] >= "0" and source[scan_pos + 1] <= "9"
		):
			_read_number()
			continue
		if _is_word_char(c) and not (c >= "0" and c <= "9"):
			_read_word()
			continue
		_read_operator()


func _skip_line() -> void:
	while scan_pos < source.length() and source[scan_pos] != "\n":
		scan_pos += 1


func _skip_c_comment() -> void:
	var start_line := scan_line
	scan_pos += 2
	while scan_pos < source.length():
		if source.substr(scan_pos, 2) == "*/":
			scan_pos += 2
			return
		if source[scan_pos] == "\n":
			scan_line += 1
		scan_pos += 1
	_fail("Comentario /* nao foi fechado", start_line)


func _skip_lua_comment() -> void:
	if source.substr(scan_pos, 4) == "--[[":
		var start_line := scan_line
		scan_pos += 4
		while scan_pos < source.length():
			if source.substr(scan_pos, 2) == "]]":
				scan_pos += 2
				return
			if source[scan_pos] == "\n":
				scan_line += 1
			scan_pos += 1
		_fail("Comentario Lua longo nao foi fechado", start_line)
		return
	_skip_line()


func _read_string(quote: String) -> void:
	var start_line := scan_line
	scan_pos += 1
	var value := ""
	var closed := false
	while scan_pos < source.length():
		var c := source[scan_pos]
		if c == "\\" and scan_pos + 1 < source.length():
			var nxt := source[scan_pos + 1]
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
			scan_pos += 2
			continue
		if c == quote:
			scan_pos += 1
			closed = true
			break
		if c == "\n":
			_fail("String nao pode cruzar uma linha", start_line)
			return
		value += c
		scan_pos += 1
	if not closed:
		_fail("String nao foi fechada", start_line)
		return
	tokens.append(_token("str", value, start_line))


func _read_long_string() -> void:
	var start_line := scan_line
	scan_pos += 2
	var value := ""
	while scan_pos < source.length():
		if source.substr(scan_pos, 2) == "]]":
			scan_pos += 2
			tokens.append(_token("str", value, start_line))
			return
		var c := source[scan_pos]
		if c == "\n":
			value += "\n"
			scan_line += 1
		else:
			value += c
		scan_pos += 1
	_fail("String Lua longa nao foi fechada", start_line)


func _read_number() -> void:
	var start := scan_pos
	var dots := 0
	while scan_pos < source.length():
		var c := source[scan_pos]
		if c >= "0" and c <= "9":
			scan_pos += 1
		elif c == ".":
			dots += 1
			if dots > 1:
				_fail("Numero invalido", scan_line)
				return
			scan_pos += 1
		else:
			break
	tokens.append(_token("num", source.substr(start, scan_pos - start), scan_line))


func _read_word() -> void:
	var start := scan_pos
	while scan_pos < source.length() and _is_word_char(source[scan_pos]):
		scan_pos += 1
	tokens.append(_token("word", source.substr(start, scan_pos - start), scan_line))


func _read_operator() -> void:
	var operators := [
		"...", "==", "!=", "<=", ">=", "&&", "||", "++", "--", "+=", "-=",
		"*=", "/=", "->", "::", "..", "<<", ">>", "~=",
	]
	for op in operators:
		if source.substr(scan_pos, op.length()) == op:
			tokens.append(_sym(op, scan_line))
			scan_pos += op.length()
			return
	var c := source[scan_pos]
	if c in "()[]{},;=.<>+-*/%:!&|?~#":
		tokens.append(_sym(c, scan_line))
		scan_pos += 1
		return
	_fail("Caractere desconhecido: " + c, scan_line)
	scan_pos += 1


# ------------------------------------------------------------------ utilidades de tokens

func _sub(arr: Array, start: int, end: int) -> Array:
	var out: Array = []
	var first := max(start, 0)
	var last := min(end, arr.size())
	for i in range(first, last):
		out.append(arr[i])
	return out


func _split_top(arr: Array, delimiter: String) -> Array:
	var parts: Array = []
	var current: Array = []
	var depth := 0
	for token in arr:
		if token["t"] == "sym":
			if token["v"] in ["(", "[", "{"]:
				depth += 1
			elif token["v"] in [")", "]", "}"]:
				depth -= 1
			elif token["v"] == delimiter and depth == 0:
				parts.append(current)
				current = []
				continue
		current.append(token)
	parts.append(current)
	return parts


func _find_top(arr: Array, values: Array) -> int:
	var depth := 0
	for i in range(arr.size()):
		var token: Dictionary = arr[i]
		if token["t"] != "sym":
			continue
		if token["v"] in ["(", "[", "{"]:
			depth += 1
		elif token["v"] in [")", "]", "}"]:
			depth -= 1
		elif depth == 0 and token["v"] in values:
			return i
	return -1


func _outer_inner(arr: Array, line: int, label: String) -> Array:
	if arr.size() < 2 or not _is_sym(arr[0], "(") or not _is_sym(arr[arr.size() - 1], ")"):
		_fail("Faltou parentheses em " + label, line)
		return []
	var depth := 0
	for i in range(arr.size()):
		var token: Dictionary = arr[i]
		if token["t"] != "sym":
			continue
		if token["v"] == "(":
			depth += 1
		elif token["v"] == ")":
			depth -= 1
			if depth == 0 and i != arr.size() - 1:
				_fail("Tokens inesperados depois de " + label, line)
				return []
	if depth != 0:
		_fail("Parentheses nao fechadas em " + label, line)
		return []
	return _sub(arr, 1, arr.size() - 1)


func _condition(arr: Array, keyword_count: int, line: int, label: String) -> Array:
	if arr.size() <= keyword_count or not _is_sym(arr[keyword_count], "("):
		_fail("Use " + label + " (condicao)", line)
		return []
	var depth := 0
	var close := -1
	for i in range(keyword_count, arr.size()):
		var token: Dictionary = arr[i]
		if token["t"] != "sym":
			continue
		if token["v"] == "(":
			depth += 1
		elif token["v"] == ")":
			depth -= 1
			if depth == 0:
				close = i
				break
	if close != arr.size() - 1:
		_fail("Condicao incompleta em " + label, line)
		return []
	return _sub(arr, keyword_count + 1, close)


func _normalize(arr: Array) -> Array:
	var result: Array = []
	for token in arr:
		if token["t"] == "word":
			var low := str(token["v"]).to_lower()
			if low in ["null", "nil", "nullptr"]:
				result.append(_word("null", int(token.get("line", 0))))
			elif low in ["true", "false"]:
				result.append(_word(low, int(token.get("line", 0))))
			else:
				result.append(token)
			continue
		if token["t"] == "sym":
			var value := str(token["v"])
			if value == "~=":
				result.append(_sym("!=", int(token.get("line", 0))))
			elif value == "..":
				result.append(_sym("+", int(token.get("line", 0))))
			elif value == "{":
				result.append(_sym("[", int(token.get("line", 0))))
			elif value == "}":
				result.append(_sym("]", int(token.get("line", 0))))
			elif value in ["::", "->"]:
				_fail("Operador nativo nao suportado: " + value, int(token.get("line", 0)))
				return []
			else:
				result.append(token)
		else:
			result.append(token)
	return result


func _emit(arr: Array, indent: int, line: int, header: bool = false) -> void:
	if arr.is_empty() or not error.is_empty():
		return
	var normalized := _normalize(arr)
	if not error.is_empty():
		return
	if header:
		normalized.append(_sym(":", line))
	lines.append({"indent": indent * 4, "tokens": normalized, "line": line})


func _event_words(name: String) -> Array:
	match name.to_lower():
		"on_start", "main":
			return ["on", "start"]
		"on_frame":
			return ["every", "frame"]
		"on_key":
			return ["on", "key"]
		"on_key_up":
			return ["on", "key", "up"]
		"on_collide":
			return ["on", "collide"]
		"on_timer":
			return ["on", "timer"]
		"every":
			return ["every"]
	return []


func _skip_types(arr: Array) -> int:
	var i := 0
	while i < arr.size() and _lower(arr[i]) in TYPE_WORDS:
		i += 1
	while i < arr.size() and _is_sym(arr[i], "*"):
		i += 1
	return i


func _params(arr: Array, line: int) -> Array:
	if arr.is_empty() or (arr.size() == 1 and _is_word(arr[0], "void")):
		return []
	var result: Array = []
	for group in _split_top(arr, ","):
		if group.is_empty():
			continue
		var default_index := _find_top(group, ["="])
		var before: Array = _sub(group, 0, default_index) if default_index >= 0 else group
		var words: Array = []
		for token in before:
			if token["t"] == "word" and not TYPE_WORDS.has(_lower(token)):
				words.append(token)
		if words.is_empty():
			_fail("Parametro invalido", line)
			return []
		result.append(words[words.size() - 1])
	return result


# ------------------------------------------------------------------ C e C++

func _c_sequence(indent: int, expect_close: bool) -> void:
	while pos < tokens.size() and error.is_empty():
		if _is_sym(tokens[pos], "}"):
			if not expect_close:
				_fail("Chave } sem bloco aberto", int(tokens[pos].get("line", 1)))
				return
			pos += 1
			return
		if _is_sym(tokens[pos], ";"):
			pos += 1
			continue
		var collected: Array = []
		var paren := 0
		var bracket := 0
		while pos < tokens.size():
			var current: Dictionary = tokens[pos]
			if current["t"] == "sym":
				if current["v"] == "(":
					paren += 1
				elif current["v"] == ")":
					paren = max(0, paren - 1)
				elif current["v"] == "[":
					bracket += 1
				elif current["v"] == "]":
					bracket = max(0, bracket - 1)
				if paren == 0 and bracket == 0 and current["v"] in [";", "{", "}"]:
					break
			collected.append(current)
			pos += 1
		if pos >= tokens.size():
			if not collected.is_empty():
				_c_statement(collected, indent)
			if expect_close:
				_fail("Chave de bloco nao foi fechada", int(tokens[tokens.size() - 1].get("line", 1)))
			return
		var delimiter: Dictionary = tokens[pos]
		if _is_sym(delimiter, ";"):
			pos += 1
			if not collected.is_empty():
				_c_statement(collected, indent)
		elif _is_sym(delimiter, "{"):
			if collected.is_empty():
				_fail("Esperado cabecalho antes de {", int(delimiter.get("line", 1)))
				return
			if _find_top(collected, ["="]) >= 0:
				_fail("Listas com {} fora de uma expressao nao sao suportadas", int(delimiter.get("line", 1)))
				return
			pos += 1
			_c_header(collected, indent)
			_c_sequence(indent + 1, true)
		elif _is_sym(delimiter, "}"):
			if not collected.is_empty():
				_c_statement(collected, indent)
			if not expect_close:
				_fail("Chave } sem bloco aberto", int(delimiter.get("line", 1)))
				return
			pos += 1
			return


func _c_header(arr: Array, indent: int) -> void:
	if arr.is_empty() or not error.is_empty():
		return
	var first := _lower(arr[0])
	var line := int(arr[0].get("line", 1))
	if first == "if":
		var cond := _condition(arr, 1, line, "if")
		if not error.is_empty():
			return
		var out: Array = [_word("if", line)]
		out.append_array(cond)
		_emit(out, indent, line, true)
	elif first == "while":
		var cond := _condition(arr, 1, line, "while")
		if not error.is_empty():
			return
		var out: Array = [_word("while", line)]
		out.append_array(cond)
		_emit(out, indent, line, true)
	elif first == "for":
		_c_for(arr, indent)
	elif first == "else":
		if arr.size() == 1:
			_emit([_word("else", line)], indent, line, true)
		elif _is_word(arr[1], "if"):
			var cond := _condition(arr, 2, line, "else if")
			if not error.is_empty():
				return
			var out: Array = [_word("else", line), _word("if", line)]
			out.append_array(cond)
			_emit(out, indent, line, true)
		else:
			_fail("Else invalido", line)
	else:
		_c_function_or_event(arr, indent)


func _c_function_or_event(arr: Array, indent: int) -> void:
	var open_index := -1
	for i in range(arr.size()):
		if _is_sym(arr[i], "("):
			open_index = i
			break
	if open_index <= 0 or arr[open_index - 1]["t"] != "word":
		_fail("Cabecalho de funcao invalido", int(arr[0].get("line", 1)))
		return
	if not _is_sym(arr[arr.size() - 1], ")"):
		_fail("Faltou ) no cabecalho", int(arr[0].get("line", 1)))
		return
	var name: Dictionary = arr[open_index - 1]
	var line := int(name.get("line", 1))
	var inner := _sub(arr, open_index + 1, arr.size() - 1)
	if inner.size() == 1 and _is_word(inner[0], "void"):
		inner = []
	var event := _event_words(str(name["v"]))
	if not event.is_empty():
		var out: Array = []
		for word in event:
			out.append(_word(word, line))
		out.append_array(inner)
		_emit(out, indent, line, true)
		return
	var params := _params(inner, line)
	if not error.is_empty():
		return
	var out: Array = [_word("function", line), name, _sym("(", line)]
	for i in range(params.size()):
		if i > 0:
			out.append(_sym(",", line))
		out.append(params[i])
	out.append(_sym(")", line))
	_emit(out, indent, line, true)


func _c_declaration(arr: Array) -> Array:
	var type_end := _skip_types(arr)
	if type_end == 0 or type_end >= arr.size() or arr[type_end]["t"] != "word":
		return []
	var name: Dictionary = arr[type_end]
	var line := int(name.get("line", 1))
	var rest := _sub(arr, type_end + 1, arr.size())
	if rest.is_empty():
		return [_word("set", line), name, _sym("=", line), _num("0", line)]
	if not _is_sym(rest[0], "="):
		return []
	if _find_top(_sub(rest, 1, rest.size()), [","]) >= 0:
		_fail("Multiplas declaracoes na mesma linha nao sao suportadas", line)
		return []
	var out: Array = [_word("set", line), name]
	out.append_array(rest)
	return out


func _c_statement(arr: Array, indent: int) -> void:
	if arr.is_empty() or not error.is_empty():
		return
	var declaration := _c_declaration(arr)
	if not error.is_empty():
		return
	if not declaration.is_empty():
		_emit(declaration, indent, int(arr[0].get("line", 1)))
		return
	var line := int(arr[0].get("line", 1))
	var out := arr.duplicate()
	var first := _lower(arr[0])
	if first in ["printf", "puts", "print", "println"]:
		out[0] = _word("say", line)
	elif first == "sleep":
		out[0] = _word("wait", line)
	elif first in ["settext", "setcolor", "goto", "playsound", "setanimation"]:
		var aliases := {
			"settext": "set_text", "setcolor": "set_color", "goto": "go_to",
			"playsound": "play_sound", "setanimation": "set_animation",
		}
		out[0] = _word(aliases[first], line)
	if out.size() == 2 and out[0]["t"] == "word" and _is_sym(out[1], "++"):
		out = [out[0], _sym("=", line), out[0], _sym("+", line), _num("1", line)]
	elif out.size() == 2 and out[0]["t"] == "word" and _is_sym(out[1], "--"):
		out = [out[0], _sym("=", line), out[0], _sym("-", line), _num("1", line)]
	elif out.size() >= 2 and out[0]["t"] == "word" and _is_sym(out[1], "+="):
		out = [out[0], _sym("=", line), out[0], _sym("+", line)]
		out.append_array(_sub(arr, 2, arr.size()))
	elif out.size() >= 2 and out[0]["t"] == "word" and _is_sym(out[1], "-="):
		out = [out[0], _sym("=", line), out[0], _sym("-", line)]
		out.append_array(_sub(arr, 2, arr.size()))
	_emit(out, indent, line)


func _c_for(arr: Array, indent: int) -> void:
	if arr.size() < 2 or not _is_sym(arr[1], "(") or not _is_sym(arr[arr.size() - 1], ")"):
		_fail("Use for (...)", int(arr[0].get("line", 1)))
		return
	var inner := _sub(arr, 2, arr.size() - 1)
	if _find_top(inner, [";"]) >= 0:
		_c_classic_for(inner, indent)
	elif _find_top(inner, [":"]) >= 0:
		_c_range_for(inner, indent)
	else:
		_fail("For nao reconhecido", int(arr[0].get("line", 1)))


func _c_classic_for(arr: Array, indent: int) -> void:
	var parts := _split_top(arr, ";")
	var line := int(arr[0].get("line", 1))
	if parts.size() != 3:
		_fail("Use for (inicio; condicao; incremento)", line)
		return
	var init: Array = parts[0]
	var type_end := _skip_types(init)
	if type_end >= init.size() or init[type_end]["t"] != "word":
		_fail("Variavel do for invalida", line)
		return
	var variable: Dictionary = init[type_end]
	var equal := _find_top(init, ["="])
	if equal != type_end + 1:
		_fail("For classico precisa de variavel = valor", line)
		return
	var start := _sub(init, equal + 1, init.size())
	var condition: Array = parts[1]
	var op_index := _find_top(condition, ["<", "<=", ">", ">="])
	if op_index <= 0 or not _is_word(condition[0], str(variable["v"]).to_lower()):
		_fail("Condicao do for classica deve comparar a variavel", line)
		return
	var op := str(condition[op_index]["v"])
	var stop := _sub(condition, op_index + 1, condition.size())
	var increment: Array = parts[2]
	var step := 0
	if increment.size() == 2 and _is_word(increment[0], str(variable["v"]).to_lower()) and _is_sym(increment[1], "++"):
		step = 1
	elif increment.size() == 2 and _is_word(increment[0], str(variable["v"]).to_lower()) and _is_sym(increment[1], "--"):
		step = -1
	elif increment.size() == 2 and _is_sym(increment[0], "++") and _is_word(increment[1], str(variable["v"]).to_lower()):
		step = 1
	elif increment.size() == 2 and _is_sym(increment[0], "--") and _is_word(increment[1], str(variable["v"]).to_lower()):
		step = -1
	else:
		_fail("Use i++ ou i-- no incremento do for", line)
		return
	var adjusted: Array = []
	if step > 0:
		if op == "<":
			adjusted = stop
		elif op == "<=":
			adjusted = _offset(stop, "+", line)
		else:
			_fail("Incremento positivo requer < ou <=", line)
			return
	else:
		if op == ">":
			adjusted = stop
		elif op == ">=":
			adjusted = _offset(stop, "-", line)
		else:
			_fail("Incremento negativo requer > ou >=", line)
			return
	var out: Array = [_word("for", line), variable, _word("in", line), _word("range", line), _sym("(", line)]
	out.append_array(start)
	out.append(_sym(",", line))
	out.append_array(adjusted)
	out.append(_sym(",", line))
	out.append(_num(str(step), line))
	out.append(_sym(")", line))
	_emit(out, indent, line, true)


func _offset(arr: Array, op: String, line: int) -> Array:
	var out: Array = [_sym("(", line)]
	out.append_array(arr)
	out.append(_sym(")", line))
	out.append(_sym(op, line))
	out.append(_num("1", line))
	return out


func _c_range_for(arr: Array, indent: int) -> void:
	var colon := _find_top(arr, [":"])
	var line := int(arr[0].get("line", 1))
	if dialect_id != "cpp":
		_fail("For range-based e disponivel apenas em C++", line)
		return
	var left := _sub(arr, 0, colon)
	var type_end := _skip_types(left)
	if type_end >= left.size() or left[type_end]["t"] != "word":
		_fail("Variavel do for range-based invalida", line)
		return
	var variable: Dictionary = left[type_end]
	var values := _sub(arr, colon + 1, arr.size())
	var out: Array = [_word("for", line), variable, _word("in", line)]
	out.append_array(values)
	_emit(out, indent, line, true)


# ------------------------------------------------------------------ Lua

func _prepare_lua() -> void:
	var raw_lines := _lua_lines()
	var stack: Array = []
	var level := 0
	for line_tokens in raw_lines:
		if line_tokens.is_empty() or not error.is_empty():
			continue
		var first := _lower(line_tokens[0])
		var line := int(line_tokens[0].get("line", 1))
		if first == "end":
			if line_tokens.size() != 1 or stack.is_empty():
				_fail("End inesperado", line)
				return
			stack.pop_back()
			level = max(0, level - 1)
			continue
		if first in ["else", "elseif"]:
			if stack.is_empty() or stack.back() != "if":
				_fail("Else fora de um if", line)
				return
			if first == "else":
				if line_tokens.size() != 1:
					_fail("Else invalido", line)
					return
				_emit([_word("else", line)], level - 1, line, true)
			else:
				var cond := _lua_condition(line_tokens, "elseif", "then")
				if not error.is_empty():
					return
				var out: Array = [_word("else", line), _word("if", line)]
				out.append_array(cond)
				_emit(out, level - 1, line, true)
			continue
		if first == "function" or (first == "local" and line_tokens.size() > 1 and _is_word(line_tokens[1], "function")):
			_lua_function(line_tokens, level)
			if not error.is_empty():
				return
			stack.append("block")
			level += 1
			continue
		if first == "if":
			var cond := _lua_condition(line_tokens, "if", "then")
			if not error.is_empty():
				return
			var out: Array = [_word("if", line)]
			out.append_array(cond)
			_emit(out, level, line, true)
			stack.append("if")
			level += 1
			continue
		if first == "while":
			var cond := _lua_condition(line_tokens, "while", "do")
			if not error.is_empty():
				return
			var out: Array = [_word("while", line)]
			out.append_array(cond)
			_emit(out, level, line, true)
			stack.append("while")
			level += 1
			continue
		if first == "for":
			_lua_for(line_tokens, level)
			if not error.is_empty():
				return
			stack.append("for")
			level += 1
			continue
		if first in ["repeat", "until", "do"]:
			_fail("Estrutura Lua " + first + " ainda nao e suportada", line)
			return
		_lua_statement(line_tokens, level)
	if not error.is_empty():
		return
	if not stack.is_empty():
		_fail("Faltou end para fechar bloco Lua", int(tokens[tokens.size() - 1].get("line", 1)) if not tokens.is_empty() else 1)


func _lua_lines() -> Array:
	var result: Array = []
	var current: Array = []
	var current_line := 1
	var paren := 0
	var bracket := 0
	var brace := 0
	for token in tokens:
		if current.is_empty():
			current_line = int(token.get("line", current_line))
		elif int(token.get("line", current_line)) > current_line and paren == 0 and bracket == 0 and brace == 0:
			result.append(current)
			current = []
			current_line = int(token.get("line", current_line))
		if _is_sym(token, ";") and paren == 0 and bracket == 0 and brace == 0:
			if not current.is_empty():
				result.append(current)
				current = []
			continue
		current.append(token)
		if token["t"] == "sym":
			if token["v"] == "(":
				paren += 1
			elif token["v"] == ")":
				paren = max(0, paren - 1)
			elif token["v"] == "[":
				bracket += 1
			elif token["v"] == "]":
				bracket = max(0, bracket - 1)
			elif token["v"] == "{":
				brace += 1
			elif token["v"] == "}":
				brace = max(0, brace - 1)
	if not current.is_empty():
		result.append(current)
	return result


func _lua_condition(arr: Array, _keyword: String, terminator: String) -> Array:
	var index := -1
	for i in range(arr.size()):
		if _is_word(arr[i], terminator):
			index = i
	if index <= 1 or index != arr.size() - 1:
		_fail("Use uma condicao seguida de " + terminator, int(arr[0].get("line", 1)))
		return []
	return _sub(arr, 1, index)


func _lua_function(arr: Array, level: int) -> void:
	var line := int(arr[0].get("line", 1))
	var work := arr
	if _is_word(work[0], "local"):
		work = _sub(work, 1, work.size())
	if work.size() < 3 or not _is_word(work[0], "function") or work[1]["t"] != "word":
		_fail("Funcao Lua invalida", line)
		return
	var name: Dictionary = work[1]
	var inner := _outer_inner(_sub(work, 2, work.size()), line, "funcao")
	if not error.is_empty():
		return
	var event := _event_words(str(name["v"]))
	if not event.is_empty():
		var out: Array = []
		for word in event:
			out.append(_word(word, line))
		out.append_array(inner)
		_emit(out, level, line, true)
		return
	var params := _params(inner, line)
	if not error.is_empty():
		return
	var out: Array = [_word("function", line), name, _sym("(", line)]
	for i in range(params.size()):
		if i > 0:
			out.append(_sym(",", line))
		out.append(params[i])
	out.append(_sym(")", line))
	_emit(out, level, line, true)


func _lua_for(arr: Array, level: int) -> void:
	var line := int(arr[0].get("line", 1))
	var do_index := -1
	for i in range(arr.size()):
		if _is_word(arr[i], "do"):
			do_index = i
	if do_index < 0 or do_index != arr.size() - 1:
		_fail("Use for ... do", line)
		return
	var header := _sub(arr, 1, do_index)
	if header.size() < 2 or header[0]["t"] != "word":
		_fail("Variavel do for Lua invalida", line)
		return
	var variable: Dictionary = header[0]
	if _is_sym(header[1], "="):
		var values := _split_top(_sub(header, 2, header.size()), ",")
		if not (values.size() == 2 or values.size() == 3) or values[0].is_empty() or values[1].is_empty():
			_fail("For numerico Lua usa inicio, fim e passo", line)
			return
		var start: Array = values[0]
		var stop: Array = values[1]
		var step: Array = values[2] if values.size() == 3 else [_num("1", line)]
		var step_value := _literal_number(step)
		if step_value == 0.0:
			_fail("Passo do for nao pode ser zero", line)
			return
		var adjusted := _offset(stop, "+" if step_value > 0.0 else "-", line)
		var out: Array = [_word("for", line), variable, _word("in", line), _word("range", line), _sym("(", line)]
		out.append_array(start)
		out.append(_sym(",", line))
		out.append_array(adjusted)
		out.append(_sym(",", line))
		out.append_array(step)
		out.append(_sym(")", line))
		_emit(out, level, line, true)
		return
	if _is_word(header[1], "in"):
		var values := _sub(header, 2, header.size())
		if values.size() >= 3 and _is_word(values[0], "ipairs") and _is_sym(values[1], "("):
			values = _outer_inner(_sub(values, 1, values.size()), line, "ipairs")
		elif values.size() >= 3 and _is_word(values[0], "pairs") and _is_sym(values[1], "("):
			values = _outer_inner(_sub(values, 1, values.size()), line, "pairs")
		if error.is_empty():
			var out: Array = [_word("for", line), variable, _word("in", line)]
			out.append_array(values)
			_emit(out, level, line, true)
		return
	_fail("For Lua invalido", line)


func _literal_number(arr: Array) -> float:
	if arr.size() == 1 and arr[0]["t"] == "num":
		return float(arr[0]["v"])
	if arr.size() == 2 and _is_sym(arr[0], "-") and arr[1]["t"] == "num":
		return -float(arr[1]["v"])
	_fail("Passo do for Lua deve ser um numero literal", int(arr[0].get("line", 1)) if not arr.is_empty() else 1)
	return 0.0


func _lua_statement(arr: Array, level: int) -> void:
	if arr.is_empty() or not error.is_empty():
		return
	var line := int(arr[0].get("line", 1))
	var first := _lower(arr[0])
	var out := arr.duplicate()
	if first == "local":
		if arr.size() < 2 or arr[1]["t"] != "word":
			_fail("Declaracao local invalida", line)
			return
		if arr.size() == 2:
			out = [_word("set", line), arr[1], _sym("=", line), _word("null", line)]
		elif _is_sym(arr[2], "="):
			out = [_word("set", line), arr[1]]
			out.append_array(_sub(arr, 2, arr.size()))
		else:
			_fail("Local multiplo nao suportado", line)
			return
	elif first == "print":
		out[0] = _word("say", line)
	elif first == "sleep":
		out[0] = _word("wait", line)
	elif first in ["repeat", "until", "goto"]:
		_fail("Estrutura Lua " + first + " ainda nao e suportada", line)
		return
	_emit(out, level, line)
