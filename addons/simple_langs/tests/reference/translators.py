"""Tradutores didacticos de C, C++ e Lua para a sintaxe canonica EasyScript.

Eles nao sao compiladores completos. O objetivo e aceitar um subconjunto util
para exemplos de jogos, com erros explicitos para construcoes nao suportadas.
"""

import json


EVENT_WORDS = {
    "on_start": ["on", "start"],
    "main": ["on", "start"],
    "on_frame": ["every", "frame"],
    "on_key": ["on", "key"],
    "on_key_up": ["on", "key", "up"],
    "on_collide": ["on", "collide"],
    "on_timer": ["on", "timer"],
    "every": ["every"],
}
TYPE_WORDS = {
    "int", "void", "float", "double", "char", "bool", "long", "short",
    "unsigned", "signed", "size_t", "auto", "const", "static", "extern",
    "register", "volatile",
}
MODIFIER_WORDS = {"const", "static", "extern", "register", "volatile"}


def _token(kind, value, line):
    return {"t": kind, "v": value, "line": line}


def _word(value, line=0):
    return _token("word", value, line)


def _sym(value, line=0):
    return _token("sym", value, line)


def _num(value, line=0):
    return _token("num", str(value), line)


def _lower(token):
    return token["v"].lower() if token["t"] == "word" else ""


def _is_word(token, value):
    return token["t"] == "word" and token["v"].lower() == value


def _is_sym(token, value):
    return token["t"] == "sym" and token["v"] == value


def _word_char(c):
    return c == "_" or c.isalnum() or ord(c) > 127


class Lexer:
    def __init__(self, text, dialect):
        self.text = text
        self.dialect = dialect
        self.pos = 0
        self.line = 1
        self.tokens = []
        self.error = ""
        self.error_line = 1

    def fail(self, message, line=None):
        if not self.error:
            self.error = message
            self.error_line = self.line if line is None else line

    def tokenize(self):
        text = self.text
        while self.pos < len(text) and not self.error:
            c = text[self.pos]
            if c.isspace():
                if c == "\n":
                    self.line += 1
                self.pos += 1
                continue
            if self.dialect in ("c", "cpp") and text.startswith("//", self.pos):
                self._skip_line()
                continue
            if self.dialect in ("c", "cpp") and text.startswith("/*", self.pos):
                self._skip_c_comment()
                continue
            if self.dialect == "lua" and text.startswith("--", self.pos):
                self._skip_lua_comment()
                continue
            if self.dialect in ("c", "cpp") and c == "#":
                self._skip_line()
                continue
            if c in ("\"", "'"):
                self._read_string(c)
                continue
            if self.dialect == "lua" and text.startswith("[[", self.pos):
                self._read_long_string()
                continue
            if c.isdigit() or (c == "." and self.pos + 1 < len(text)
                               and text[self.pos + 1].isdigit()):
                self._read_number()
                continue
            if _word_char(c) and not c.isdigit():
                self._read_word()
                continue
            self._read_operator()
        return self.tokens

    def _skip_line(self):
        while self.pos < len(self.text) and self.text[self.pos] != "\n":
            self.pos += 1

    def _skip_c_comment(self):
        start_line = self.line
        self.pos += 2
        while self.pos < len(self.text):
            if self.text.startswith("*/", self.pos):
                self.pos += 2
                return
            if self.text[self.pos] == "\n":
                self.line += 1
            self.pos += 1
        self.fail("Comentario /* nao foi fechado", start_line)

    def _skip_lua_comment(self):
        if self.text.startswith("--[[", self.pos):
            start_line = self.line
            self.pos += 4
            while self.pos < len(self.text):
                if self.text.startswith("]]", self.pos):
                    self.pos += 2
                    return
                if self.text[self.pos] == "\n":
                    self.line += 1
                self.pos += 1
            self.fail("Comentario Lua longo nao foi fechado", start_line)
            return
        self._skip_line()

    def _read_string(self, quote):
        start_line = self.line
        self.pos += 1
        value = ""
        escapes = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\",
                   "\"": "\"", "'": "'"}
        while self.pos < len(self.text):
            c = self.text[self.pos]
            if c == "\\" and self.pos + 1 < len(self.text):
                nxt = self.text[self.pos + 1]
                value += escapes.get(nxt, nxt)
                self.pos += 2
                continue
            if c == quote:
                self.pos += 1
                self.tokens.append(_token("str", value, start_line))
                return
            if c == "\n":
                self.fail("String nao pode cruzar uma linha", start_line)
                return
            value += c
            self.pos += 1
        self.fail("String nao foi fechada", start_line)

    def _read_long_string(self):
        start_line = self.line
        self.pos += 2
        value = ""
        while self.pos < len(self.text):
            if self.text.startswith("]]", self.pos):
                self.pos += 2
                self.tokens.append(_token("str", value, start_line))
                return
            c = self.text[self.pos]
            if c == "\n":
                value += "\n"
                self.line += 1
            else:
                value += c
            self.pos += 1
        self.fail("String Lua longa nao foi fechada", start_line)

    def _read_number(self):
        start = self.pos
        dots = 0
        while self.pos < len(self.text):
            c = self.text[self.pos]
            if c.isdigit():
                self.pos += 1
            elif c == ".":
                dots += 1
                if dots > 1:
                    self.fail("Numero invalido", self.line)
                    return
                self.pos += 1
            else:
                break
        self.tokens.append(_token("num", self.text[start:self.pos], self.line))

    def _read_word(self):
        start = self.pos
        while self.pos < len(self.text) and _word_char(self.text[self.pos]):
            self.pos += 1
        self.tokens.append(_token("word", self.text[start:self.pos], self.line))

    def _read_operator(self):
        for op in ("...", "==", "!=", "<=", ">=", "&&", "||", "++", "--",
                   "+=", "-=", "*=", "/=", "->", "::", "..", "<<", ">>", "~="):
            if self.text.startswith(op, self.pos):
                self.tokens.append(_sym(op, self.line))
                self.pos += len(op)
                return
        c = self.text[self.pos]
        if c in "()[]{},;=.<>+-*/%:!&|?~#":
            self.tokens.append(_sym(c, self.line))
            self.pos += 1
            return
        self.fail("Caractere desconhecido: " + c, self.line)
        self.pos += 1


class Writer:
    def __init__(self):
        self.lines = []

    @staticmethod
    def token_text(token):
        if token["t"] == "str":
            return json.dumps(token["v"], ensure_ascii=False)
        return str(token["v"])

    def emit(self, tokens, indent, line, header=False):
        if not tokens:
            return
        values = list(tokens)
        if header:
            values.append(_sym(":", line))
        text = " ".join(self.token_text(t) for t in values)
        self.lines.append("    " * indent + text)

    def text(self):
        return "\n".join(self.lines) + ("\n" if self.lines else "")


def _split_top(tokens, delimiter):
    parts = []
    current = []
    depth = 0
    for token in tokens:
        if token["t"] == "sym":
            if token["v"] in ("(", "[", "{"):
                depth += 1
            elif token["v"] in (")", "]", "}"):
                depth -= 1
            elif token["v"] == delimiter and depth == 0:
                parts.append(current)
                current = []
                continue
        current.append(token)
    parts.append(current)
    return parts


def _find_top(tokens, values):
    depth = 0
    for i, token in enumerate(tokens):
        if token["t"] != "sym":
            continue
        if token["v"] in ("(", "[", "{"):
            depth += 1
        elif token["v"] in (")", "]", "}"):
            depth -= 1
        elif depth == 0 and token["v"] in values:
            return i
    return -1


def _outer_inner(tokens, line, label):
    if len(tokens) < 2 or not _is_sym(tokens[0], "(") or not _is_sym(tokens[-1], ")"):
        raise ValueError("Faltou parentheses em " + label, line)
    depth = 0
    for i, token in enumerate(tokens):
        if token["t"] != "sym":
            continue
        if token["v"] == "(":
            depth += 1
        elif token["v"] == ")":
            depth -= 1
            if depth == 0 and i != len(tokens) - 1:
                raise ValueError("Tokens inesperados depois de " + label, line)
    if depth != 0:
        raise ValueError("Parentheses nao fechadas em " + label, line)
    return tokens[1:-1]


def _condition(tokens, keyword_count, line, label):
    if len(tokens) <= keyword_count or not _is_sym(tokens[keyword_count], "("):
        raise ValueError("Use " + label + " (condicao)", line)
    depth = 0
    close = -1
    for i in range(keyword_count, len(tokens)):
        token = tokens[i]
        if token["t"] != "sym":
            continue
        if token["v"] == "(":
            depth += 1
        elif token["v"] == ")":
            depth -= 1
            if depth == 0:
                close = i
                break
    if close != len(tokens) - 1:
        raise ValueError("Condicao incompleta em " + label, line)
    return tokens[keyword_count + 1:close]


def _normal_expression(tokens, lua=False):
    result = []
    for token in tokens:
        value = token["v"]
        if token["t"] == "word":
            low = value.lower()
            if low in ("null", "nil", "nullptr"):
                result.append(_word("null", token["line"]))
            elif low in ("true", "false"):
                result.append(_word(low, token["line"]))
            else:
                result.append(token)
            continue
        if token["t"] == "sym":
            if lua and value == "~=":
                result.append(_sym("!=", token["line"]))
            elif lua and value == "..":
                result.append(_sym("+", token["line"]))
            elif value == "{":
                result.append(_sym("[", token["line"]))
            elif value == "}":
                result.append(_sym("]", token["line"]))
            elif value in ("::", "->"):
                raise ValueError("Operador nativo nao suportado: " + value, token["line"])
            else:
                result.append(token)
        else:
            result.append(token)
    return result


def _skip_types(tokens):
    i = 0
    while i < len(tokens) and _lower(tokens[i]) in TYPE_WORDS:
        i += 1
    while i < len(tokens) and _is_sym(tokens[i], "*"):
        i += 1
    return i


def _declaration(tokens):
    i = _skip_types(tokens)
    if i >= len(tokens) or tokens[i]["t"] != "word":
        return None
    name = tokens[i]
    rest = tokens[i + 1:]
    if not rest:
        return [_word("set", name["line"]), name, _sym("=", name["line"]), _num(0, name["line"])]
    if _is_sym(rest[0], "="):
        if _find_top(rest[1:], {","}) >= 0:
            raise ValueError("Multiplas declaracoes na mesma linha nao são suportadas", name["line"])
        return [_word("set", name["line"]), name] + rest
    return None


def _params(tokens):
    if not tokens or (_len(tokens) == 1 and _lower(tokens[0]) == "void"):
        return []
    result = []
    for group in _split_top(tokens, ","):
        if not group:
            continue
        before_default = group[:_find_top(group, {"="})] if _find_top(group, {"="}) >= 0 else group
        words = [t for t in before_default if t["t"] == "word"
                 and _lower(t) not in TYPE_WORDS]
        if not words:
            raise ValueError("Parametro invalido", group[0]["line"])
        result.append(words[-1])
    return result


def _len(tokens):
    return len(tokens)


def _function_or_event(tokens, writer, indent):
    opens = [i for i, t in enumerate(tokens) if _is_sym(t, "(")]
    if not opens:
        raise ValueError("Cabecalho de funcao invalido", tokens[0]["line"])
    open_index = opens[0]
    if open_index == 0 or tokens[open_index - 1]["t"] != "word":
        raise ValueError("Nome de funcao invalido", tokens[0]["line"])
    close_index = len(tokens) - 1
    if not _is_sym(tokens[close_index], ")"):
        raise ValueError("Faltou ) no cabecalho", tokens[0]["line"])
    name_token = tokens[open_index - 1]
    name = name_token["v"]
    inner = tokens[open_index + 1:close_index]
    line = name_token["line"]
    event = EVENT_WORDS.get(name.lower())
    if event:
        if len(inner) == 1 and _is_word(inner[0], "void"):
            inner = []
        args = _normal_expression(inner)
        writer.emit([_word(w, line) for w in event] + args, indent, line, True)
        return
    params = _params(inner)
    values = [_word("function", line), name_token, _sym("(", line)]
    for i, param in enumerate(params):
        if i:
            values.append(_sym(",", line))
        values.append(param)
    values.append(_sym(")", line))
    writer.emit(values, indent, line, True)


def _range_call(start, stop, step, line):
    return ([_word("range", line), _sym("(", line)] + start
            + [_sym(",", line)] + stop + [_sym(",", line), _num(step, line), _sym(")", line)])


def _classic_for(header, writer, indent, cpp):
    parts = _split_top(header, ";")
    if len(parts) != 3:
        raise ValueError("Use for (inicio; condicao; incremento)", header[0]["line"])
    init = parts[0]
    type_index = _skip_types(init)
    if type_index >= len(init) or init[type_index]["t"] != "word":
        raise ValueError("Variavel do for invalida", header[0]["line"])
    var = init[type_index]
    equal = _find_top(init, {"="})
    if equal < 0 or equal != type_index + 1:
        raise ValueError("For classico precisa de variavel = valor", var["line"])
    start = init[equal + 1:]
    condition = parts[1]
    op_index = _find_top(condition, {"<", "<=", ">", ">="})
    if op_index <= 0 or _lower(condition[0]) != _lower(var):
        raise ValueError("Condicao do for classica deve comparar a variavel", var["line"])
    op = condition[op_index]["v"]
    stop = condition[op_index + 1:]
    increment = parts[2]
    if len(increment) == 2 and _lower(increment[0]) == _lower(var) and _is_sym(increment[1], "++"):
        step = 1
    elif len(increment) == 2 and _lower(increment[0]) == _lower(var) and _is_sym(increment[1], "--"):
        step = -1
    else:
        raise ValueError("Use i++ ou i-- no incremento do for", var["line"])
    if step > 0:
        if op == "<":
            adjusted = stop
        elif op == "<=":
            adjusted = [_sym("(", var["line"])] + stop + [_sym(")", var["line"]), _sym("+", var["line"]), _num(1, var["line"])]
        else:
            raise ValueError("Incremento positivo requer < ou <=", var["line"])
    else:
        if op == ">":
            adjusted = stop
        elif op == ">=":
            adjusted = [_sym("(", var["line"])] + stop + [_sym(")", var["line"]), _sym("-", var["line"]), _num(1, var["line"])]
        else:
            raise ValueError("Incremento negativo requer > ou >=", var["line"])
    writer.emit([_word("for", var["line"]), var, _word("in", var["line"])]
                + _range_call(start, adjusted, step, var["line"]), indent, var["line"], True)


def _range_for(header, writer, indent, cpp):
    colon = _find_top(header, {":"})
    if colon < 0:
        raise ValueError("For invalido", header[0]["line"])
    if not cpp:
        raise ValueError("For range-based e disponivel apenas em C++", header[0]["line"])
    left = header[:colon]
    type_index = _skip_types(left)
    if type_index >= len(left) or left[type_index]["t"] != "word":
        raise ValueError("Variavel do for range-based invalida", header[0]["line"])
    var = left[type_index]
    values = _normal_expression(header[colon + 1:])
    writer.emit([_word("for", var["line"]), var, _word("in", var["line"])] + values,
                indent, var["line"], True)


def _for_header(tokens, writer, indent, cpp):
    if len(tokens) < 2 or not _is_sym(tokens[1], "(") or not _is_sym(tokens[-1], ")"):
        raise ValueError("Use for (...)", tokens[0]["line"])
    inner = tokens[2:-1]
    if _find_top(inner, {";"}) >= 0:
        _classic_for(inner, writer, indent, cpp)
    elif _find_top(inner, {":"}) >= 0:
        _range_for(inner, writer, indent, cpp)
    else:
        raise ValueError("For nao reconhecido", tokens[0]["line"])


def _statement(tokens, writer, indent, cpp):
    if not tokens:
        return
    line = tokens[0]["line"]
    declaration = _declaration(tokens)
    if declaration is not None:
        writer.emit(declaration, indent, line)
        return
    first = _lower(tokens[0])
    if first in ("printf", "puts", "print", "println"):
        tokens = [_word("say", line)] + tokens[1:]
    elif first == "sleep":
        tokens = [_word("wait", line)] + tokens[1:]
    elif first in ("settext", "setcolor", "goTo".lower(), "playsound", "setanimation"):
        aliases = {"settext": "set_text", "setcolor": "set_color", "goto": "go_to",
                   "playsound": "play_sound", "setanimation": "set_animation"}
        tokens = [_word(aliases[first], line)] + tokens[1:]
    if len(tokens) == 2 and tokens[0]["t"] == "word" and _is_sym(tokens[1], "++"):
        tokens = [tokens[0], _sym("=", line), tokens[0], _sym("+", line), _num(1, line)]
    elif len(tokens) == 2 and tokens[0]["t"] == "word" and _is_sym(tokens[1], "--"):
        tokens = [tokens[0], _sym("=", line), tokens[0], _sym("-", line), _num(1, line)]
    elif len(tokens) >= 2 and tokens[0]["t"] == "word" and _is_sym(tokens[1], "+="):
        tokens = [tokens[0], _sym("=", line), tokens[0], _sym("+", line)] + tokens[2:]
    elif len(tokens) >= 2 and tokens[0]["t"] == "word" and _is_sym(tokens[1], "-="):
        tokens = [tokens[0], _sym("=", line), tokens[0], _sym("-", line)] + tokens[2:]
    tokens = _normal_expression(tokens)
    writer.emit(tokens, indent, line)


class CLikeTranslator:
    def __init__(self, tokens, cpp):
        self.tokens = tokens
        self.cpp = cpp
        self.pos = 0
        self.writer = Writer()

    def parse(self):
        self._sequence(0, False)
        if self.pos != len(self.tokens):
            raise ValueError("Bloco nao fechado", self.tokens[self.pos]["line"])
        return self.writer.text()

    def _sequence(self, indent, expect_close):
        while self.pos < len(self.tokens):
            token = self.tokens[self.pos]
            if _is_sym(token, "}"):
                if not expect_close:
                    raise ValueError("Chave } sem bloco aberto", token["line"])
                self.pos += 1
                return
            if _is_sym(token, ";"):
                self.pos += 1
                continue
            collected = []
            paren = 0
            bracket = 0
            while self.pos < len(self.tokens):
                current = self.tokens[self.pos]
                if current["t"] == "sym":
                    if current["v"] == "(":
                        paren += 1
                    elif current["v"] == ")":
                        paren = max(0, paren - 1)
                    elif current["v"] == "[":
                        bracket += 1
                    elif current["v"] == "]":
                        bracket = max(0, bracket - 1)
                    if paren == 0 and bracket == 0 and current["v"] in (";", "{", "}"):
                        break
                collected.append(current)
                self.pos += 1
            if self.pos >= len(self.tokens):
                if collected:
                    _statement(collected, self.writer, indent, self.cpp)
                if expect_close:
                    raise ValueError("Chave de bloco nao foi fechada", token["line"])
                return
            delimiter = self.tokens[self.pos]
            if _is_sym(delimiter, ";"):
                self.pos += 1
                if collected:
                    _statement(collected, self.writer, indent, self.cpp)
            elif _is_sym(delimiter, "{"):
                if not collected:
                    raise ValueError("Esperado cabecalho antes de {", delimiter["line"])
                if _find_top(collected, {"="}) >= 0:
                    raise ValueError("Listas com {} nao são suportadas neste ponto", delimiter["line"])
                self.pos += 1
                self._header(collected, indent)
                self._sequence(indent + 1, True)
            elif _is_sym(delimiter, "}"):
                if collected:
                    _statement(collected, self.writer, indent, self.cpp)
                if not expect_close:
                    raise ValueError("Chave } sem bloco aberto", delimiter["line"])
                self.pos += 1
                return

    def _header(self, tokens, indent):
        first = _lower(tokens[0])
        line = tokens[0]["line"]
        if first == "if":
            cond = _condition(tokens, 1, line, "if")
            self.writer.emit([_word("if", line)] + _normal_expression(cond), indent, line, True)
        elif first == "while":
            cond = _condition(tokens, 1, line, "while")
            self.writer.emit([_word("while", line)] + _normal_expression(cond), indent, line, True)
        elif first == "for":
            _for_header(tokens, self.writer, indent, self.cpp)
        elif first == "else":
            if len(tokens) == 1:
                self.writer.emit([_word("else", line)], indent, line, True)
            elif _lower(tokens[1]) == "if":
                cond = _condition(tokens, 2, line, "else if")
                self.writer.emit([_word("else", line), _word("if", line)]
                                 + _normal_expression(cond), indent, line, True)
            else:
                raise ValueError("Else invalido", line)
        else:
            _function_or_event(tokens, self.writer, indent)


def _lua_lines(tokens):
    lines = []
    current = []
    current_line = 1
    paren = bracket = brace = 0
    for token in tokens:
        if not current:
            current_line = token["line"]
        if (current and token["line"] > current_line and paren == 0
                and bracket == 0 and brace == 0):
            lines.append(current)
            current = []
            current_line = token["line"]
        if _is_sym(token, ";") and paren == 0 and bracket == 0 and brace == 0:
            if current:
                lines.append(current)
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
    if current:
        lines.append(current)
    return lines


def _lua_header_condition(tokens, keyword, terminator, line):
    indices = [i for i, t in enumerate(tokens) if _is_word(t, terminator)]
    if not indices or indices[-1] != len(tokens) - 1:
        raise ValueError("Use " + keyword + " ... " + terminator, line)
    index = indices[-1]
    if index <= 1:
        raise ValueError("Condicao vazia em " + keyword, line)
    return tokens[1:index]


def _lua_function(tokens, writer, level):
    line = tokens[0]["line"]
    if _lower(tokens[0]) == "local":
        tokens = tokens[1:]
    if len(tokens) < 3 or not _is_word(tokens[0], "function") or tokens[1]["t"] != "word":
        raise ValueError("Funcao Lua invalida", line)
    name = tokens[1]
    inner = _outer_inner(tokens[2:], line, "funcao")
    event = EVENT_WORDS.get(name["v"].lower())
    if event:
        writer.emit([_word(w, line) for w in event], level, line, True)
    else:
        params = _params(inner)
        values = [_word("function", line), name, _sym("(", line)]
        for i, param in enumerate(params):
            if i:
                values.append(_sym(",", line))
            values.append(param)
        values.append(_sym(")", line))
        writer.emit(values, level, line, True)


def _lua_for(tokens, writer, level):
    line = tokens[0]["line"]
    do_indices = [i for i, t in enumerate(tokens) if _is_word(t, "do")]
    if not do_indices or do_indices[-1] != len(tokens) - 1:
        raise ValueError("Use for ... do", line)
    header = tokens[1:do_indices[-1]]
    if len(header) < 3 or header[0]["t"] != "word":
        raise ValueError("Variavel do for Lua invalida", line)
    var = header[0]
    if _is_sym(header[1], "="):
        values = _split_top(header[2:], ",")
        if len(values) not in (2, 3) or any(not v for v in values):
            raise ValueError("For numerico Lua usa inicio, fim e passo", line)
        start, stop = values[0], values[1]
        step = values[2] if len(values) == 3 else [_num(1, line)]
        if len(step) != 1 or step[0]["t"] != "num":
            raise ValueError("Passo do for Lua deve ser um numero literal", line)
        step_number = float(step[0]["v"])
        if step_number == 0:
            raise ValueError("Passo do for nao pode ser zero", line)
        if step_number > 0:
            adjusted = [_sym("(", line)] + stop + [_sym(")", line), _sym("+", line), _num(1, line)]
        else:
            adjusted = [_sym("(", line)] + stop + [_sym(")", line), _sym("-", line), _num(1, line)]
        writer.emit([_word("for", line), var, _word("in", line)]
                    + _range_call(start, adjusted, step_number, line), level, line, True)
        return
    if _is_word(header[1], "in"):
        values = header[2:]
        if len(values) >= 4 and _is_word(values[0], "ipairs") and _is_sym(values[1], "("):
            values = _outer_inner(values[1:], line, "ipairs")
        elif len(values) >= 4 and _is_word(values[0], "pairs") and _is_sym(values[1], "("):
            values = _outer_inner(values[1:], line, "pairs")
        writer.emit([_word("for", line), var, _word("in", line)]
                    + _normal_expression(values, True), level, line, True)
        return
    raise ValueError("For Lua invalido", line)


def _lua_statement(tokens, writer, level, stack):
    if not tokens:
        return
    first = _lower(tokens[0])
    line = tokens[0]["line"]
    if first == "end":
        if len(tokens) != 1 or not stack:
            raise ValueError("End inesperado", line)
        stack.pop()
        return
    if first in ("else", "elseif"):
        if not stack or stack[-1] != "if":
            raise ValueError("Else fora de um if", line)
        header_level = level - 1
        if first == "else":
            if len(tokens) != 1:
                raise ValueError("Else invalido", line)
            writer.emit([_word("else", line)], header_level, line, True)
        else:
            cond = _lua_header_condition(tokens, "elseif", "then", line)
            writer.emit([_word("else", line), _word("if", line)]
                        + _normal_expression(cond, True), header_level, line, True)
        return
    if first == "function" or (first == "local" and len(tokens) > 1 and _is_word(tokens[1], "function")):
        _lua_function(tokens, writer, level)
        stack.append("block")
        return
    if first == "if":
        cond = _lua_header_condition(tokens, "if", "then", line)
        writer.emit([_word("if", line)] + _normal_expression(cond, True), level, line, True)
        stack.append("if")
        return
    if first == "while":
        cond = _lua_header_condition(tokens, "while", "do", line)
        writer.emit([_word("while", line)] + _normal_expression(cond, True), level, line, True)
        stack.append("while")
        return
    if first == "for":
        _lua_for(tokens, writer, level)
        stack.append("for")
        return
    if first in ("repeat", "until", "do"):
        raise ValueError("Estrutura Lua " + first + " ainda nao e suportada", line)
    if first == "local":
        if len(tokens) < 2 or tokens[1]["t"] != "word":
            raise ValueError("Declaracao local invalida", line)
        if len(tokens) == 2:
            tokens = [_word("set", line), tokens[1], _sym("=", line), _word("null", line)]
        elif _is_sym(tokens[2], "="):
            tokens = [_word("set", line), tokens[1]] + tokens[2:]
        else:
            raise ValueError("Local multiplo nao suportado", line)
    elif first == "print":
        tokens = [_word("say", line)] + tokens[1:]
    elif first == "sleep":
        tokens = [_word("wait", line)] + tokens[1:]
    tokens = _normal_expression(tokens, True)
    writer.emit(tokens, level, line)


def _translate_c_like(text, cpp):
    lexer = Lexer(text, "cpp" if cpp else "c")
    tokens = lexer.tokenize()
    if lexer.error:
        return {"ok": False, "error": lexer.error, "line": lexer.error_line}
    try:
        return {"ok": True, "text": CLikeTranslator(tokens, cpp).parse()}
    except ValueError as exc:
        message = exc.args[0] if exc.args else str(exc)
        line = exc.args[1] if len(exc.args) > 1 else 1
        return {"ok": False, "error": message, "line": line}


def _translate_lua(text):
    lexer = Lexer(text, "lua")
    tokens = lexer.tokenize()
    if lexer.error:
        return {"ok": False, "error": lexer.error, "line": lexer.error_line}
    writer = Writer()
    stack = []
    level = 0
    try:
        for line_tokens in _lua_lines(tokens):
            first = _lower(line_tokens[0])
            if first == "end":
                if len(line_tokens) != 1 or not stack:
                    raise ValueError("End inesperado", line_tokens[0]["line"])
                stack.pop()
                level -= 1
                continue
            if first in ("else", "elseif"):
                if not stack or stack[-1] != "if":
                    raise ValueError("Else fora de um if", line_tokens[0]["line"])
                _lua_statement(line_tokens, writer, level, stack)
                continue
            if first == "function" or (first == "local" and len(line_tokens) > 1
                                       and _is_word(line_tokens[1], "function")):
                _lua_function(line_tokens, writer, level)
                stack.append("block")
                level += 1
                continue
            if first == "if":
                cond = _lua_header_condition(line_tokens, "if", "then", line_tokens[0]["line"])
                writer.emit([_word("if", line_tokens[0]["line"])]
                            + _normal_expression(cond, True), level, line_tokens[0]["line"], True)
                stack.append("if")
                level += 1
                continue
            if first == "while":
                cond = _lua_header_condition(line_tokens, "while", "do", line_tokens[0]["line"])
                writer.emit([_word("while", line_tokens[0]["line"])]
                            + _normal_expression(cond, True), level, line_tokens[0]["line"], True)
                stack.append("while")
                level += 1
                continue
            if first == "for":
                _lua_for(line_tokens, writer, level)
                stack.append("for")
                level += 1
                continue
            if first in ("repeat", "until", "do"):
                raise ValueError("Estrutura Lua " + first + " ainda nao e suportada", line_tokens[0]["line"])
            if first == "local":
                if len(line_tokens) < 2 or line_tokens[1]["t"] != "word":
                    raise ValueError("Declaracao local invalida", line_tokens[0]["line"])
                if len(line_tokens) == 2:
                    line_tokens = [_word("set", line_tokens[0]["line"]), line_tokens[1],
                                   _sym("=", line_tokens[0]["line"]), _word("null", line_tokens[0]["line"])]
                elif _is_sym(line_tokens[2], "="):
                    line_tokens = [_word("set", line_tokens[0]["line"]), line_tokens[1]] + line_tokens[2:]
                else:
                    raise ValueError("Local multiplo nao suportado", line_tokens[0]["line"])
            elif first == "print":
                line_tokens = [_word("say", line_tokens[0]["line"])] + line_tokens[1:]
            elif first == "sleep":
                line_tokens = [_word("wait", line_tokens[0]["line"])] + line_tokens[1:]
            writer.emit(_normal_expression(line_tokens, True), level, line_tokens[0]["line"])
        if stack:
            raise ValueError("Faltou end para fechar bloco Lua", tokens[-1]["line"] if tokens else 1)
        return {"ok": True, "text": writer.text()}
    except ValueError as exc:
        message = exc.args[0] if exc.args else str(exc)
        line = exc.args[1] if len(exc.args) > 1 else 1
        return {"ok": False, "error": message, "line": line}


def translate(dialect, text):
    if dialect in ("c", "cpp"):
        return _translate_c_like(text, dialect == "cpp")
    if dialect == "lua":
        return _translate_lua(text)
    return {"ok": True, "text": text}
