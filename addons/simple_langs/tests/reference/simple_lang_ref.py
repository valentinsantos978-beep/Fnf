"""
Referencia em Python do nucleo SimpleLangCore (addons/simple_langs/simple_langs.gd).

Este arquivo e uma traducao direta da logica do interpretador GDScript, feita para
testar o design da linguagem (parser + maquina virtual) sem precisar do motor Godot.
Se voce mudar o interpretador, mude aqui tambem (e vice-versa).

Uso:
    from simple_lang_ref import SimpleLangRef, MockHost
"""

try:
    from .translators import translate
except ImportError:
    from translators import translate


DIALECTS = {
    "pt": {
        "name": "Portugol Game",
        "extension": "pgf",
        "events": {
            "ao iniciar": "on_start",
            "a cada frame": "on_frame",
            "ao apertar": "on_key",
            "ao soltar": "on_key_up",
            "ao colidir": "on_collide",
            "ao tempo": "on_timer",
            "a cada": "every",
        },
        "keywords": {
            "se": "if", "senao se": "elif", "senao": "else",
            "enquanto": "while", "repita": "repeat", "para cada": "for", "em": "in",
            "pare": "break", "continue": "continue", "continuar": "continue",
            "retorne": "return", "retornar": "return", "definir": "define",
            "funcao": "func", "função": "func",
            "verdadeiro": "true", "falso": "false", "nulo": "null",
            "e": "and", "ou": "or", "nao": "not", "não": "not",
        },
        "commands": {
            "dizer": "say", "falar": "say", "esperar": "wait", "aguardar": "wait",
            "mover": "move", "ir para": "go_to", "girar": "rotate", "escalar": "scale",
            "mostrar": "show", "esconder": "hide",
            "mudar texto": "set_text", "mudar cor": "set_color",
            "mudar animacao": "set_animation", "mudar animação": "set_animation",
            "tocar som": "play_sound", "parar som": "stop_sound",
            "criar": "spawn", "destruir": "destroy", "chamar": "call", "emitir": "emit",
            "batida": "beat", "pulso": "beat", "tremer": "shake",
            "faisca": "flash", "faísca": "flash", "dancar": "dance", "dançar": "dance",
            "olhar para": "look_at", "empurrar": "push", "definir velocidade": "set_velocity",
        },
        "funcs": {
            "tecla": "key", "mouse_x": "mouse_x", "mouse_y": "mouse_y",
            "abs": "abs", "min": "min", "max": "max", "arredonda": "round",
            "aleatorio": "random", "aleatório": "random", "comprimento": "length",
            "tempo": "time", "numero": "num", "número": "num", "texto": "str",
        },
    },
    "en": {
        "name": "EasyScript",
        "extension": "es",
        "events": {
            "on start": "on_start", "every frame": "on_frame", "on key": "on_key",
            "on key up": "on_key_up", "on collide": "on_collide",
            "on timer": "on_timer", "every": "every",
        },
        "keywords": {
            "if": "if", "else if": "elif", "elif": "elif", "else": "else",
            "while": "while", "repeat": "repeat", "for": "for", "in": "in",
            "break": "break", "continue": "continue", "return": "return",
            "set": "define", "let": "define", "function": "func", "func": "func",
            "true": "true", "false": "false", "null": "null",
            "and": "and", "or": "or", "not": "not",
        },
        "commands": {
            "say": "say", "print": "say", "wait": "wait", "move": "move",
            "go to": "go_to", "rotate": "rotate", "scale": "scale", "show": "show",
            "hide": "hide", "set text": "set_text", "set color": "set_color",
            "set animation": "set_animation", "play sound": "play_sound",
            "stop sound": "stop_sound", "spawn": "spawn", "destroy": "destroy",
            "call": "call", "emit": "emit", "beat": "beat", "shake": "shake",
            "flash": "flash", "dance": "dance", "look at": "look_at", "push": "push",
            "set velocity": "set_velocity",
        },
        "funcs": {
            "key": "key", "mouse_x": "mouse_x", "mouse_y": "mouse_y",
            "abs": "abs", "min": "min", "max": "max", "round": "round",
            "random": "random", "length": "length", "time": "time",
            "num": "num", "str": "str",
        },
    },
    "py": {
        "name": "MiniPython", "extension": "mip",
        "events": {
            "on_start": "on_start", "on frame": "on_frame", "on_frame": "on_frame",
            "on key": "on_key", "on_key": "on_key",
            "on key up": "on_key_up", "on_key_up": "on_key_up",
            "on collide": "on_collide", "on_collide": "on_collide",
            "on timer": "on_timer", "on_timer": "on_timer", "every": "every",
        },
        "keywords": {
            "if": "if", "elif": "elif", "else": "else", "while": "while",
            "for": "for", "in": "in", "break": "break", "continue": "continue",
            "return": "return", "def": "func", "true": "true", "false": "false",
            "none": "null", "and": "and", "or": "or", "not": "not",
        },
        "commands": {
            "print": "say", "say": "say", "wait": "wait", "sleep": "wait",
            "move": "move", "go to": "go_to", "go_to": "go_to", "rotate": "rotate",
            "scale": "scale", "show": "show", "hide": "hide", "set text": "set_text",
            "set_text": "set_text", "set color": "set_color", "set_color": "set_color",
            "set animation": "set_animation", "set_animation": "set_animation",
            "play sound": "play_sound", "play_sound": "play_sound",
            "stop sound": "stop_sound", "stop_sound": "stop_sound", "spawn": "spawn",
            "destroy": "destroy", "call": "call", "emit": "emit", "beat": "beat",
            "shake": "shake", "flash": "flash", "dance": "dance", "look at": "look_at",
            "look_at": "look_at", "push": "push", "set velocity": "set_velocity",
            "set_velocity": "set_velocity",
        },
        "funcs": {
            "key": "key", "mouse_x": "mouse_x", "mouse_y": "mouse_y", "abs": "abs",
            "min": "min", "max": "max", "round": "round", "random": "random",
            "range": "range", "len": "length", "length": "length", "time": "time",
            "int": "int", "float": "float", "num": "num", "str": "str",
        },
    },
    "js": {
        "name": "MiniJavaScript", "extension": "mjs",
        "events": {
            "on_start": "on_start", "on frame": "on_frame", "on_frame": "on_frame",
            "on key": "on_key", "on_key": "on_key",
            "on key up": "on_key_up", "on_key_up": "on_key_up",
            "on collide": "on_collide", "on_collide": "on_collide",
            "on timer": "on_timer", "on_timer": "on_timer", "every": "every",
        },
        "keywords": {
            "if": "if", "else if": "elif", "elif": "elif", "else": "else",
            "while": "while", "for": "for", "in": "in", "of": "in",
            "break": "break", "continue": "continue", "return": "return",
            "let": "define", "const": "define", "var": "define",
            "function": "func", "func": "func", "true": "true", "false": "false",
            "null": "null", "and": "and", "or": "or", "not": "not",
        },
        "commands": {
            "print": "say", "say": "say", "wait": "wait", "move": "move",
            "go to": "go_to", "go_to": "go_to", "rotate": "rotate", "scale": "scale",
            "show": "show", "hide": "hide", "set text": "set_text", "set_text": "set_text",
            "set color": "set_color", "set_color": "set_color",
            "set animation": "set_animation", "set_animation": "set_animation",
            "play sound": "play_sound", "play_sound": "play_sound",
            "stop sound": "stop_sound", "stop_sound": "stop_sound", "spawn": "spawn",
            "destroy": "destroy", "call": "call", "emit": "emit", "beat": "beat",
            "shake": "shake", "flash": "flash", "dance": "dance", "look at": "look_at",
            "look_at": "look_at", "push": "push", "set velocity": "set_velocity",
            "set_velocity": "set_velocity",
        },
        "funcs": {
            "key": "key", "mouse_x": "mouse_x", "mouse_y": "mouse_y", "abs": "abs",
            "min": "min", "max": "max", "round": "round", "random": "random",
            "range": "range", "len": "length", "length": "length", "time": "time",
            "int": "int", "float": "float", "num": "num", "number": "num",
            "str": "str", "string": "str",
        },
    },
}


def _is_digit(c):
    return "0" <= c <= "9"


def _is_word_char(c):
    if "a" <= c <= "z" or "A" <= c <= "Z" or _is_digit(c) or c == "_":
        return True
    return ord(c) > 127


class SimpleLangRef:
    def __init__(self, dialect_id="pt", host=None):
        self.dialect_id = dialect_id
        self.dialect = DIALECTS.get(dialect_id, DIALECTS["en"])
        self.host = host
        self.source_path = ""
        self.ast = []
        self.events = {}
        self.functions = {}
        self.variables = {}
        self.last_error = ""
        self.last_error_line = -1
        self._tasks = []
        self._start_pending = False
        self.max_steps = 1000000

    # -------------------------------------------------------------- erros
    def _set_error(self, line, msg):
        if not self.last_error:
            self.last_error = msg
            self.last_error_line = line

    @staticmethod
    def _normal():
        return {"status": "normal", "value": None}

    # -------------------------------------------------------------- MiniJavaScript
    @staticmethod
    def _js_token(kind, value, line):
        return {"t": kind, "v": value, "line": line}

    def _tokenize_js(self, text):
        tokens = []
        i = 0
        line = 1
        size = len(text)
        while i < size:
            c = text[i]
            if c.isspace():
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
                closed = False
                while i + 1 < size:
                    if text[i] == "\n":
                        line += 1
                    if text[i] == "*" and text[i + 1] == "/":
                        i += 2
                        closed = True
                        break
                    i += 1
                if not closed:
                    self._set_error(line, "Comentario /* nao foi fechado")
                    return []
                continue
            if c == "#":
                while i < size and text[i] != "\n":
                    i += 1
                continue
            if c in ("\"", "'"):
                quote = c
                start_line = line
                value = ""
                i += 1
                closed = False
                while i < size:
                    ch = text[i]
                    if ch == "\\" and i + 1 < size:
                        nxt = text[i + 1]
                        value += {"n": "\n", "t": "\t", "r": "\r",
                                  "\\": "\\", "\"": "\"", "'": "'"}.get(nxt, nxt)
                        i += 2
                        continue
                    if ch == quote:
                        closed = True
                        i += 1
                        break
                    if ch == "\n":
                        self._set_error(start_line, "String nao pode cruzar uma linha")
                        return []
                    value += ch
                    i += 1
                if not closed:
                    self._set_error(start_line, "String nao foi fechada")
                    return []
                tokens.append(self._js_token("str", value, start_line))
                continue
            if _is_digit(c) or (c == "." and i + 1 < size and _is_digit(text[i + 1])):
                start_line = line
                number = ""
                dots = 0
                while i < size and (_is_digit(text[i]) or text[i] == "."):
                    if text[i] == ".":
                        dots += 1
                        if dots > 1:
                            self._set_error(start_line, "Numero invalido: " + number + text[i])
                            return []
                    number += text[i]
                    i += 1
                tokens.append(self._js_token("num", number, start_line))
                continue
            if _is_word_char(c):
                start_line = line
                word = ""
                while i < size and _is_word_char(text[i]):
                    word += text[i]
                    i += 1
                tokens.append(self._js_token("word", word, start_line))
                continue
            three = text[i:i + 3]
            if three in ("===", "!=="):
                tokens.append(self._js_token("sym", "==" if three == "===" else "!=", line))
                i += 3
                continue
            two = text[i:i + 2]
            if two in ("==", "!=", "<=", ">=", "&&", "||", "++", "--"):
                tokens.append(self._js_token("sym", two, line))
                i += 2
                continue
            if c in "()[]{},;=.<>+-*/%:!":
                tokens.append(self._js_token("sym", c, line))
                i += 1
                continue
            self._set_error(line, "Caractere desconhecido em MiniJavaScript: " + c)
            return []
        return tokens

    @staticmethod
    def _js_last_is_operator(tokens):
        if not tokens:
            return True
        tk = tokens[-1]
        if tk["t"] == "sym" and tk["v"] in (
                "=", "+", "-", "*", "/", "%", "<", ">", "<=", ">=", "==", "!=",
                "&&", "||", "!", "(", "[", ".", ",", ":"):
            return True
        return False

    def _js_split_at_newline(self, tokens, next_token):
        if not tokens or self._js_last_is_operator(tokens):
            return False
        if next_token["t"] == "sym" and next_token["v"] == "{":
            return False
        return True

    def _normalize_js_for(self, tokens):
        if len(tokens) < 4 or tokens[1]["t"] != "sym" or tokens[1]["v"] != "(":
            self._set_error(tokens[0].get("line", 0), "use for (item of lista) em MiniJavaScript")
            return []
        if tokens[-1]["t"] != "sym" or tokens[-1]["v"] != ")":
            self._set_error(tokens[0].get("line", 0), "Faltou ')' no for")
            return []
        inner = tokens[2:-1]
        if inner and inner[0]["t"] == "word" and inner[0]["v"].lower() in ("let", "const", "var"):
            inner = inner[1:]
        depth = 0
        keyword_index = -1
        for i, tk in enumerate(inner):
            if tk["t"] == "sym":
                if tk["v"] in ("(", "["):
                    depth += 1
                elif tk["v"] in (")", "]"):
                    depth -= 1
                elif tk["v"] == ";" and depth == 0:
                    self._set_error(tokens[0].get("line", 0),
                                    "MiniJavaScript usa for (item of lista); nao use o for classico")
                    return []
            if depth == 0 and tk["t"] == "word" and tk["v"].lower() in ("of", "in"):
                keyword_index = i
                break
        if keyword_index <= 0 or keyword_index + 1 >= len(inner):
            self._set_error(tokens[0].get("line", 0), "use for (item of lista)")
            return []
        variable = inner[keyword_index - 1]
        if variable["t"] != "word":
            self._set_error(tokens[0].get("line", 0), "nome invalido no for")
            return []
        result = [tokens[0], variable, self._js_token("word", "in", tokens[0].get("line", 0))]
        result.extend(inner[keyword_index + 1:])
        return result

    def _normalize_js_statement(self, tokens, header):
        if not tokens:
            return []
        result = list(tokens)
        if (len(result) >= 3 and result[0]["t"] == "word"
                and result[0]["v"].lower() == "console"
                and result[1]["t"] == "sym" and result[1]["v"] == "."
                and result[2]["t"] == "word" and result[2]["v"].lower() == "log"):
            result = [self._js_token("word", "print", result[0].get("line", 0))] + result[3:]
        if len(result) == 2 and result[0]["t"] == "word" and result[1]["t"] == "sym":
            if result[1]["v"] in ("++", "--"):
                op = "+" if result[1]["v"] == "++" else "-"
                line = result[0].get("line", 0)
                return [result[0], self._js_token("sym", "=", line), result[0],
                        self._js_token("sym", op, line), self._js_token("num", "1", line)]
        if header and result[0]["t"] == "word" and result[0]["v"].lower() == "for":
            return self._normalize_js_for(result)
        return result

    def _append_js_line(self, lines, tokens, indent, line, header=False):
        if not tokens:
            return
        normalized = self._normalize_js_statement(tokens, header)
        if self.last_error:
            return
        if header:
            normalized.append(self._js_token("sym", ":", line))
        lines.append({"indent": indent * 4, "tokens": normalized, "line": line})

    def _prepare_js_lines(self, text):
        tokens = self._tokenize_js(text)
        if self.last_error:
            return []
        lines = []
        current = []
        current_line = 1
        indent = 0
        paren_depth = 0
        bracket_depth = 0
        for tk in tokens:
            kind = tk["t"]
            value = tk["v"]
            if not current:
                current_line = tk.get("line", current_line)
            if current and (tk.get("line", current_line) > current_line
                    and paren_depth == 0 and bracket_depth == 0
                    and self._js_split_at_newline(current, tk)):
                self._append_js_line(lines, current, indent, current_line)
                current = []
                current_line = tk.get("line", current_line)
            if kind == "sym":
                if value == ";" and paren_depth == 0 and bracket_depth == 0:
                    self._append_js_line(lines, current, indent, current_line)
                    current = []
                    continue
                if value == "{" and paren_depth == 0 and bracket_depth == 0:
                    if not current:
                        self._set_error(tk.get("line", 0), "Esperado cabecalho antes de '{'")
                        return []
                    self._append_js_line(lines, current, indent, current_line, True)
                    current = []
                    indent += 1
                    continue
                if value == "}" and paren_depth == 0 and bracket_depth == 0:
                    self._append_js_line(lines, current, indent, current_line)
                    current = []
                    if indent <= 0:
                        self._set_error(tk.get("line", 0), "Chave '}' sem bloco aberto")
                        return []
                    indent -= 1
                    continue
                if not current:
                    current_line = tk.get("line", current_line)
                current.append(tk)
                if value == "(":
                    paren_depth += 1
                elif value == ")":
                    paren_depth = max(0, paren_depth - 1)
                elif value == "[":
                    bracket_depth += 1
                elif value == "]":
                    bracket_depth = max(0, bracket_depth - 1)
                continue
            current.append(tk)
        if current:
            self._append_js_line(lines, current, indent, current_line)
        if indent != 0:
            self._set_error(current_line, "Chave de bloco nao foi fechada")
            return []
        return lines

    # -------------------------------------------------------------- parse
    def parse(self, text):
        self.ast = []
        self.events = {}
        self.functions = {}
        self.variables = {}
        self._tasks.clear()
        self._start_pending = False
        self.last_error = ""
        self.last_error_line = -1
        if self.dialect_id in ("c", "cpp", "lua"):
            translated = translate(self.dialect_id, text)
            if not translated["ok"]:
                self._set_error(translated.get("line", 0), translated.get("error", "Traducao invalida"))
                return False
            self.dialect = DIALECTS["en"]
            lines = self._prepare_lines(translated["text"])
        elif self.dialect_id == "js":
            lines = self._prepare_js_lines(text)
        else:
            lines = self._prepare_lines(text)
        if self.last_error:
            return False
        stmts, _i = self._parse_block(lines, 0, 0)
        if self.last_error:
            return False
        self.ast = stmts
        return True

    def _prepare_lines(self, text):
        out = []
        raw = text.split("\n")
        for i, rawline in enumerate(raw):
            line_no = i + 1
            line = rawline.replace("\r", "").replace("\t", "    ")
            line = self._strip_comment(line)
            if line.strip() == "":
                continue
            indent = 0
            while indent < len(line) and line[indent] == " ":
                indent += 1
            content = line[indent:]
            if content == "":
                continue
            toks = self._tokenize(content)
            if self.last_error:
                return []
            if not toks:
                continue
            out.append({"indent": indent, "tokens": toks, "line": line_no})
        return out

    def _strip_comment(self, line):
        in_str = False
        i = 0
        while i < len(line):
            c = line[i]
            if in_str:
                if c == "\\":
                    i += 2
                    continue
                if c == '"':
                    in_str = False
                i += 1
                continue
            if c == '"':
                in_str = True
                i += 1
                continue
            if c == "#":
                return line[:i]
            if c == "/" and i + 1 < len(line) and line[i + 1] == "/":
                if i == 0 or line[i - 1] in " \t":
                    return line[:i]
            i += 1
        return line

    def _tokenize(self, s):
        toks = []
        i = 0
        while i < len(s):
            c = s[i]
            if c in " \t":
                i += 1
                continue
            if c == "#":
                break
            if c == "/" and i + 1 < len(s) and s[i + 1] == "/":
                if i == 0 or s[i - 1] in " \t":
                    break
            if c == '"':
                str_val = ""
                i += 1
                closed = False
                while i < len(s):
                    ch = s[i]
                    if ch == "\\" and i + 1 < len(s):
                        nxt = s[i + 1]
                        str_val += {"n": "\n", "t": "\t", "\\": "\\", '"': '"'}.get(nxt, "\\" + nxt)
                        i += 2
                        continue
                    if ch == '"':
                        closed = True
                        i += 1
                        break
                    str_val += ch
                    i += 1
                if not closed:
                    self._set_error(0, 'String nao foi fechada: "%s"' % str_val)
                    return []
                toks.append({"t": "str", "v": str_val})
                continue
            if _is_digit(c) or (c == "." and i + 1 < len(s) and _is_digit(s[i + 1])):
                num = ""
                dot_count = 0
                while i < len(s) and (_is_digit(s[i]) or s[i] == "."):
                    if s[i] == ".":
                        dot_count += 1
                        if dot_count > 1:
                            self._set_error(0, "Numero invalido: " + num + s[i])
                            return []
                    num += s[i]
                    i += 1
                toks.append({"t": "num", "v": num})
                continue
            if _is_word_char(c):
                w = ""
                while i < len(s) and _is_word_char(s[i]):
                    w += s[i]
                    i += 1
                toks.append({"t": "word", "v": w})
                continue
            two = s[i:i + 2]
            if two in ["==", "!=", "<=", ">=", "&&", "||"]:
                toks.append({"t": "sym", "v": two})
                i += 2
                continue
            if c in "()[],=<>+-*/%:.!":
                toks.append({"t": "sym", "v": c})
                i += 1
                continue
            self._set_error(0, "Caractere desconhecido: " + c)
            return []
        return toks

    # -------------------------------------------------------------- util
    @staticmethod
    def _sub(arr, start, end):
        return arr[max(start, 0):min(end, len(arr))]

    def _find_colon(self, tokens):
        depth = 0
        for i, tk in enumerate(tokens):
            if tk["t"] != "sym":
                continue
            if tk["v"] in ("(", "["):
                depth += 1
            elif tk["v"] in (")", "]"):
                depth -= 1
            elif tk["v"] == ":" and depth == 0:
                return i
        return -1

    @staticmethod
    def _match_phrase(toks, phrase):
        words = phrase.split(" ")
        if len(toks) < len(words):
            return 0
        for i, w in enumerate(words):
            if toks[i]["t"] != "word" or toks[i]["v"].lower() != w.lower():
                return 0
        return len(words)

    def _match_table(self, toks, table):
        best = []
        best_len = 0
        for phrase, canonical in table.items():
            n = self._match_phrase(toks, phrase)
            if n > best_len:
                best_len = n
                best = [canonical, n]
        return best

    def _keyword_of(self, word):
        w = word.lower()
        for phrase, canonical in self.dialect["keywords"].items():
            if phrase.lower() == w:
                return canonical
        return ""

    @staticmethod
    def _tokens_to_string(tokens):
        return " ".join(str(t["v"]) for t in tokens)

    # -------------------------------------------------------------- parser
    def _parse_block(self, lines, i, indent):
        stmts = []
        while i < len(lines):
            ln = lines[i]
            if ln["indent"] < indent:
                break
            if ln["indent"] > indent:
                self._set_error(ln["line"], "Recuo (indentacao) inesperado")
                return stmts, i
            stmt, i = self._parse_statement(lines, i, indent)
            if self.last_error:
                return stmts, i
            if stmt:
                stmts.append(stmt)
        return stmts, i

    def _parse_body(self, lines, i, indent):
        if i < len(lines) and lines[i]["indent"] > indent:
            return self._parse_block(lines, i, lines[i]["indent"])
        return [], i

    def _parse_statement(self, lines, i, indent):
        ln = lines[i]
        toks = ln["tokens"]
        line_no = ln["line"]
        if not toks:
            return {}, i + 1

        ev = self._match_table(toks, self.dialect["events"])
        if ev:
            return self._parse_event(lines, i, indent, ev[0], ev[1])

        if (len(toks) >= 3 and toks[0]["t"] == "word" and toks[1]["t"] == "word"
                and toks[2]["t"] == "sym" and toks[2]["v"] == "="
                and self._keyword_of(toks[0]["v"]) == "define"):
            return self._parse_define(lines, i, indent)

        multi_cmd = self._match_table(toks, self.dialect["commands"])
        if multi_cmd and multi_cmd[1] > 1:
            return self._parse_command(lines, i, multi_cmd[0], multi_cmd[1])

        kw = self._match_table(toks, self.dialect["keywords"])
        if kw:
            k = kw[0]
            if k == "if":
                return self._parse_if(lines, i, indent)
            if k == "while":
                return self._parse_while(lines, i, indent)
            if k == "repeat":
                return self._parse_repeat(lines, i, indent)
            if k == "for":
                return self._parse_for(lines, i, indent)
            if k == "func":
                return self._parse_func(lines, i, indent)
            if k == "break":
                return {"k": "break", "line": line_no}, i + 1
            if k == "continue":
                return {"k": "continue", "line": line_no}, i + 1
            if k == "return":
                return self._parse_return(lines, i, kw[1])
            if k == "define":
                return self._parse_define(lines, i, indent)
            if k in ("elif", "else"):
                self._set_error(line_no, "'senao' sem 'se' correspondente")
                return {}, i
            self._set_error(line_no, "Expressao solta: " + self._tokens_to_string(toks))
            return {}, i

        if (len(toks) >= 2 and toks[0]["t"] == "word"
                and toks[1]["t"] == "sym" and toks[1]["v"] == "="):
            return self._parse_assign(lines, i)

        cmd = self._match_table(toks, self.dialect["commands"])
        if cmd:
            return self._parse_command(lines, i, cmd[0], cmd[1])

        if toks[0]["t"] == "word":
            if (len(toks) >= 2 and toks[1]["t"] == "sym" and toks[1]["v"] == "("
                    and toks[-1]["t"] == "sym" and toks[-1]["v"] == ")"):
                inner = self._sub(toks, 2, len(toks) - 1)
                call_args = self._split_args(inner, line_no)
                if self.last_error:
                    return {}, i
                return {"k": "function_call", "name": toks[0]["v"].lower(),
                        "args": call_args, "line": line_no}, i + 1
            return self._parse_command(lines, i, toks[0]["v"].lower(), 1)

        self._set_error(line_no, "Instrucao nao reconhecida: " + self._tokens_to_string(toks))
        return {}, i

    def _parse_event(self, lines, i, indent, event_name, consumed):
        ln = lines[i]
        toks = ln["tokens"]
        rest = self._sub(toks, consumed, len(toks))
        colon = self._find_colon(rest)
        if colon < 0:
            self._set_error(ln["line"], "Faltou ':' no evento")
            return {}, i
        event_args = self._strip_outer_call(rest[:colon])
        args = self._split_args(event_args, ln["line"])
        if self.last_error:
            return {}, i
        body, next_i = self._parse_body(lines, i + 1, indent)
        if self.last_error:
            return {}, i
        self.events.setdefault(event_name, []).append(
            {"body": body, "args": args, "line": ln["line"]})
        return {}, next_i

    def _parse_if(self, lines, i, indent):
        ln = lines[i]
        toks = ln["tokens"]
        kw = self._match_table(toks, self.dialect["keywords"])
        rest = self._sub(toks, kw[1], len(toks))
        colon = self._find_colon(rest)
        if colon < 0:
            self._set_error(ln["line"], "Faltou ':' no 'se'")
            return {}, i
        stmt = {"k": "if", "cond": rest[:colon], "body": [], "elifs": [],
                "else_body": [], "line": ln["line"]}
        body, next_i = self._parse_body(lines, i + 1, indent)
        if self.last_error:
            return {}, i
        stmt["body"] = body
        while next_i < len(lines) and lines[next_i]["indent"] == indent:
            l2 = lines[next_i]
            t2 = l2["tokens"]
            kw2 = self._match_table(t2, self.dialect["keywords"])
            if not kw2:
                break
            if kw2[0] == "elif":
                rest2 = self._sub(t2, kw2[1], len(t2))
                c2 = self._find_colon(rest2)
                if c2 < 0:
                    self._set_error(l2["line"], "Faltou ':' no 'senao se'")
                    return {}, i
                elif_stmt = {"cond": rest2[:c2], "body": [], "line": l2["line"]}
                b2, n2 = self._parse_body(lines, next_i + 1, indent)
                if self.last_error:
                    return {}, i
                elif_stmt["body"] = b2
                stmt["elifs"].append(elif_stmt)
                next_i = n2
            elif kw2[0] == "else":
                b3, n3 = self._parse_body(lines, next_i + 1, indent)
                if self.last_error:
                    return {}, i
                stmt["else_body"] = b3
                next_i = n3
                break
            else:
                break
        return stmt, next_i

    def _parse_while(self, lines, i, indent):
        ln = lines[i]
        toks = ln["tokens"]
        kw = self._match_table(toks, self.dialect["keywords"])
        rest = self._sub(toks, kw[1], len(toks))
        colon = self._find_colon(rest)
        if colon < 0:
            self._set_error(ln["line"], "Faltou ':' no 'enquanto'")
            return {}, i
        stmt = {"k": "while", "cond": rest[:colon], "body": [], "line": ln["line"]}
        body, next_i = self._parse_body(lines, i + 1, indent)
        if self.last_error:
            return {}, i
        stmt["body"] = body
        return stmt, next_i

    def _parse_repeat(self, lines, i, indent):
        ln = lines[i]
        toks = ln["tokens"]
        kw = self._match_table(toks, self.dialect["keywords"])
        rest = self._sub(toks, kw[1], len(toks))
        colon = self._find_colon(rest)
        if colon < 0:
            self._set_error(ln["line"], "Faltou ':' no 'repita'")
            return {}, i
        stmt = {"k": "repeat", "count": rest[:colon], "body": [], "line": ln["line"]}
        body, next_i = self._parse_body(lines, i + 1, indent)
        if self.last_error:
            return {}, i
        stmt["body"] = body
        return stmt, next_i

    def _parse_for(self, lines, i, indent):
        ln = lines[i]
        toks = ln["tokens"]
        kw = self._match_table(toks, self.dialect["keywords"])
        consumed = kw[1]
        if consumed >= len(toks) or toks[consumed]["t"] != "word":
            self._set_error(ln["line"], "Faltou a variavel do 'para cada'")
            return {}, i
        var_name = toks[consumed]["v"]
        consumed += 1
        if consumed >= len(toks) or self._keyword_of(toks[consumed]["v"]) != "in":
            self._set_error(ln["line"], "Faltou 'em'/'in' no 'para cada'")
            return {}, i
        consumed += 1
        rest = self._sub(toks, consumed, len(toks))
        colon = self._find_colon(rest)
        if colon < 0:
            self._set_error(ln["line"], "Faltou ':' no 'para cada'")
            return {}, i
        stmt = {"k": "for", "var": var_name, "list": rest[:colon], "body": [],
                "line": ln["line"]}
        body, next_i = self._parse_body(lines, i + 1, indent)
        if self.last_error:
            return {}, i
        stmt["body"] = body
        return stmt, next_i

    def _parse_func(self, lines, i, indent):
        ln = lines[i]
        toks = ln["tokens"]
        kw = self._match_table(toks, self.dialect["keywords"])
        consumed = kw[1]
        if consumed >= len(toks) or toks[consumed]["t"] != "word":
            self._set_error(ln["line"], "Faltou o nome da funcao")
            return {}, i
        fname = toks[consumed]["v"]
        consumed += 1
        params = []
        if consumed < len(toks) and toks[consumed]["t"] == "sym" and toks[consumed]["v"] == "(":
            consumed += 1
            while consumed < len(toks):
                tk = toks[consumed]
                if tk["t"] == "sym" and tk["v"] == ")":
                    break
                if tk["t"] == "word":
                    params.append(tk["v"])
                consumed += 1
            consumed += 1
        if consumed >= len(toks) or not (toks[consumed]["t"] == "sym" and toks[consumed]["v"] == ":"):
            self._set_error(ln["line"], "Faltou ':' na funcao '%s'" % fname)
            return {}, i
        body, next_i = self._parse_body(lines, i + 1, indent)
        if self.last_error:
            return {}, i
        self.functions[fname.lower()] = {"params": params, "body": body, "line": ln["line"]}
        return {"k": "func", "name": fname, "line": ln["line"]}, next_i

    def _parse_define(self, lines, i, indent):
        ln = lines[i]
        toks = ln["tokens"]
        kw = self._match_table(toks, self.dialect["keywords"])
        consumed = kw[1]
        if consumed >= len(toks) or toks[consumed]["t"] != "word":
            self._set_error(ln["line"], "Faltou o nome da variavel")
            return {}, i
        name = toks[consumed]["v"]
        consumed += 1
        if consumed >= len(toks) or not (toks[consumed]["t"] == "sym" and toks[consumed]["v"] == "="):
            self._set_error(ln["line"], "Faltou '=' na definicao de '%s'" % name)
            return {}, i
        consumed += 1
        value_tokens = self._sub(toks, consumed, len(toks))
        if not value_tokens:
            self._set_error(ln["line"], "Faltou o valor de '%s'" % name)
            return {}, i
        return {"k": "define", "name": name, "value": value_tokens, "line": ln["line"]}, i + 1

    def _parse_assign(self, lines, i):
        ln = lines[i]
        toks = ln["tokens"]
        name = toks[0]["v"]
        value_tokens = self._sub(toks, 2, len(toks))
        if not value_tokens:
            self._set_error(ln["line"], "Faltou o valor de '%s'" % name)
            return {}, i
        return {"k": "assign", "name": name, "value": value_tokens, "line": ln["line"]}, i + 1

    def _parse_return(self, lines, i, consumed):
        ln = lines[i]
        toks = ln["tokens"]
        rest = self._sub(toks, consumed, len(toks))
        stmt = {"k": "return", "value": [], "line": ln["line"]}
        if rest:
            parts = self._split_args(rest, ln["line"])
            if self.last_error:
                return {}, i
            if len(parts) > 1:
                self._set_error(ln["line"], "'retorne' aceita apenas um valor")
                return {}, i
            if len(parts) == 1:
                stmt["value"] = parts[0]
        return stmt, i + 1

    def _parse_command(self, lines, i, name, consumed):
        ln = lines[i]
        toks = ln["tokens"]
        rest = self._sub(toks, consumed, len(toks))
        args = self._split_args(self._strip_outer_call(rest), ln["line"])
        if self.last_error:
            return {}, i
        return {"k": "call", "name": name, "args": args, "line": ln["line"]}, i + 1

    @staticmethod
    def _strip_outer_call(tokens):
        if len(tokens) < 2:
            return tokens
        if not (tokens[0]["t"] == "sym" and tokens[0]["v"] == "("):
            return tokens
        if not (tokens[-1]["t"] == "sym" and tokens[-1]["v"] == ")"):
            return tokens
        depth = 0
        for i, tk in enumerate(tokens):
            if tk["t"] != "sym":
                continue
            if tk["v"] == "(":
                depth += 1
            elif tk["v"] == ")":
                depth -= 1
                if depth == 0 and i < len(tokens) - 1:
                    return tokens
        return tokens[1:-1]

    @staticmethod
    def _filter_separators(tokens):
        out = []
        depth = 0
        for tk in tokens:
            if tk["t"] == "sym":
                if tk["v"] in ("(", "["):
                    depth += 1
                elif tk["v"] in (")", "]"):
                    depth -= 1
                elif tk["v"] == "," and depth == 0:
                    continue
            if depth == 0 and tk["t"] == "word" and tk["v"].lower() in ("em", "at", "in"):
                continue
            out.append(tk)
        return out

    def _split_args(self, tokens, line_no):
        filtered = self._filter_separators(tokens)
        out = []
        if not filtered:
            return out
        p = ExprParser(filtered, {}, self, False)
        while p.has_more():
            start = p.pos
            p.parse()
            if self.last_error:
                return []
            if p.pos == start:
                self._set_error(line_no, "Nao entendi a expressao: " + self._tokens_to_string(filtered))
                return []
            out.append(filtered[start:p.pos])
        return out

    # -------------------------------------------------------------- VM
    def tick(self, delta):
        if self.last_error:
            return

        # Initializadores do topo precisam terminar antes de on_start. Eles
        # formam uma tarefa comum e podem conter esperas sem travar o motor.
        if self._start_pending:
            if not self._tasks:
                self._start_pending = False
                self._start_event("on_start", [], False, "on_start")
                return
            initial_task = self._tasks[0]
            if float(initial_task["wait"]) > 0.0:
                initial_task["wait"] = max(0.0, float(initial_task["wait"]) - delta)
                if float(initial_task["wait"]) > 0.0:
                    return
            self._run_task(initial_task)
            if self.last_error:
                return
            if initial_task["stack"]:
                return
            self._tasks.remove(initial_task)
            self._start_pending = False
            self._start_event("on_start", [], False, "on_start")

        if not self._tasks:
            return
        finished = []
        for task in list(self._tasks):
            if float(task["wait"]) > 0.0:
                task["wait"] = max(0.0, float(task["wait"]) - delta)
                if float(task["wait"]) > 0.0:
                    continue
            self._run_task(task)
            if self.last_error:
                return
            if not task["stack"]:
                finished.append(task)
        for t in finished:
            self._tasks.remove(t)

    def is_busy(self):
        return bool(self._tasks)

    def has_task(self, key):
        return any(str(t.get("key", "")) == key for t in self._tasks)

    def clear_tasks(self):
        self._tasks.clear()
        self._start_pending = False

    def start(self):
        if self._start_pending:
            return
        if not self.ast:
            self._start_event("on_start", [], False, "on_start")
            return
        self._start_pending = True
        initial_task = {
            "name": "__top_level__",
            "key": "__top_level__",
            "line": 1,
            "scope": self.variables,
            "wait": 0.0,
            "did_wait": False,
            "stack": [{"body": self.ast, "ip": 0, "scope": self.variables,
                       "kind": "block"}],
            "return_value": None,
        }
        self._tasks.insert(0, initial_task)

    def run_event(self, ename, args, key=""):
        self._start_event(ename, args, False, key)

    def run_event_matching(self, ename, args, key=""):
        self._start_event(ename, args, True, key)

    def run_event_at(self, ename, index, args, key=""):
        """Dispara somente o evento de indice index (usado pelos temporizadores)."""
        self._start_event(ename, args, False, key, index)

    def _start_event(self, ename, args, matching, key, event_index=-1):
        if ename not in self.events:
            return
        if key and self.has_task(key):
            return
        for i, e in enumerate(self.events[ename]):
            if event_index >= 0 and i != event_index:
                continue
            if matching and not self._event_matches(e, args):
                continue
            self._bind_event_args(e, args)
            self._tasks.append({
                "name": ename,
                "key": key if key else ename,
                "line": e["line"],
                "scope": self.variables,
                "wait": 0.0,
                "did_wait": False,
                "stack": [{"body": e["body"], "ip": 0, "scope": self.variables, "kind": "block"}],
                "return_value": None,
            })

    def _event_matches(self, e, args):
        for j in range(len(e["args"])):
            if j >= len(args):
                return False
            if str(self._eval(e["args"][j], self.variables)) != str(args[j]):
                return False
        return True

    def _bind_event_args(self, e, args):
        self.variables["__args__"] = list(args)
        for j in range(len(e["args"])):
            self.variables["__arg%d__" % j] = self._eval(e["args"][j], self.variables)

    def _run_task(self, task):
        guard = 0
        while task["stack"]:
            guard += 1
            if guard > self.max_steps:
                self._set_error(0, "Loop excedeu o limite de iteracoes (use 'esperar' dentro do loop)")
                return
            if float(task["wait"]) > 0.0:
                return
            frame = task["stack"][-1]
            body = frame["body"]
            if int(frame["ip"]) >= len(body):
                self._finish_frame(frame, task)
                continue
            stmt = body[int(frame["ip"])]
            frame["ip"] = int(frame["ip"]) + 1
            st = self._exec_stmt(stmt, frame, task)
            if self.last_error:
                return
            if float(task["wait"]) > 0.0:
                return
            status = st["status"]
            if status in ("break", "continue"):
                self._handle_break_continue(status, task)
                continue
            if status == "return":
                self._handle_return(task)
                continue

    def _finish_frame(self, frame, task):
        if frame["kind"] == "loop":
            self._restart_loop(frame, task)
        else:
            task["stack"].pop()

    def _restart_loop(self, frame, task):
        lt = frame["loop_type"]
        if lt == "while":
            if self._truthy(self._eval(frame["cond"], frame["scope"])):
                frame["ip"] = 0
            else:
                task["stack"].pop()
        elif lt == "repeat":
            frame["count"] = int(frame["count"]) - 1
            if int(frame["count"]) > 0:
                frame["ip"] = 0
            else:
                task["stack"].pop()
        elif lt == "for":
            frame["index"] = int(frame["index"]) + 1
            lst = frame["list"]
            if int(frame["index"]) < len(lst):
                self._assign_var(frame["var"], lst[int(frame["index"])], frame["scope"], True)
                frame["ip"] = 0
            else:
                task["stack"].pop()

    def _handle_break_continue(self, status, task):
        while task["stack"]:
            f = task["stack"][-1]
            if f["kind"] == "loop":
                if status == "break":
                    task["stack"].pop()
                else:
                    self._restart_loop(f, task)
                return
            if f["kind"] == "function":
                self._set_error(0, "'pare'/'continue' fora de um loop")
                return
            task["stack"].pop()
        self._set_error(0, "'pare'/'continue' fora de um loop")

    def _handle_return(self, task):
        while task["stack"]:
            f = task["stack"].pop()
            if f["kind"] == "function":
                f["return_value"] = task["return_value"]
                return
        task["stack"].clear()

    def _exec_stmt(self, stmt, frame, task):
        if self.last_error:
            return self._normal()
        line = stmt.get("line", 0)
        scope = frame["scope"]
        k = stmt["k"]
        if k == "function_call":
            direct_args = [self._eval(a, scope) for a in stmt["args"]]
            if self.last_error:
                return self._normal()
            direct_name = stmt["name"]
            if direct_name in self.functions:
                self.call_function(direct_name, direct_args)
            elif self.host is None:
                self._set_error(line, "Nenhum host para executar a acao: " + direct_name)
            else:
                self.host.do_action(direct_name, direct_args, line)
            return self._normal()
        if k == "call":
            args = [self._eval(a, scope) for a in stmt["args"]]
            name = stmt["name"]
            if name == "wait":
                task["wait"] = max(0.0, float(args[0]) if args else 0.0)
                task["did_wait"] = True
            else:
                if self.host is None:
                    self._set_error(line, "Nenhum host para executar a acao: " + name)
                    return self._normal()
                self.host.do_action(name, args, line)
            return self._normal()
        if k == "assign":
            self._assign_var(stmt["name"], self._eval(stmt["value"], scope), scope, False)
            return self._normal()
        if k == "define":
            self._assign_var(stmt["name"], self._eval(stmt["value"], scope), scope, True)
            return self._normal()
        if k == "return":
            task["return_value"] = self._eval(stmt["value"], scope) if stmt["value"] else None
            return {"status": "return", "value": None}
        if k == "break":
            return {"status": "break", "value": None}
        if k == "continue":
            return {"status": "continue", "value": None}
        if k == "if":
            return self._exec_if(stmt, frame, task)
        if k == "while":
            return self._exec_while(stmt, frame, task)
        if k == "repeat":
            return self._exec_repeat(stmt, frame, task)
        if k == "for":
            return self._exec_for(stmt, frame, task)
        return self._normal()

    def _push_block(self, task, body, scope):
        if not body:
            return
        task["stack"].append({"body": body, "ip": 0, "scope": scope, "kind": "block"})

    def _exec_if(self, stmt, frame, task):
        scope = frame["scope"]
        if self._truthy(self._eval(stmt["cond"], scope)):
            self._push_block(task, stmt["body"], scope)
            return self._normal()
        for e in stmt["elifs"]:
            if self._truthy(self._eval(e["cond"], scope)):
                self._push_block(task, e["body"], scope)
                return self._normal()
        if stmt["else_body"]:
            self._push_block(task, stmt["else_body"], scope)
        return self._normal()

    def _exec_while(self, stmt, frame, task):
        if not self._truthy(self._eval(stmt["cond"], frame["scope"])):
            return self._normal()
        task["stack"].append({"body": stmt["body"], "ip": 0, "scope": frame["scope"],
                              "kind": "loop", "loop_type": "while", "cond": stmt["cond"],
                              "line": stmt["line"]})
        return self._normal()

    def _exec_repeat(self, stmt, frame, task):
        n = int(self._eval(stmt["count"], frame["scope"]))
        if n <= 0:
            return self._normal()
        task["stack"].append({"body": stmt["body"], "ip": 0, "scope": frame["scope"],
                              "kind": "loop", "loop_type": "repeat", "count": n,
                              "line": stmt["line"]})
        return self._normal()

    def _exec_for(self, stmt, frame, task):
        lst = self._eval(stmt["list"], frame["scope"])
        if isinstance(lst, str):
            lst = list(lst)
        if not isinstance(lst, list):
            return self._normal()
        if not lst:
            return self._normal()
        self._assign_var(stmt["var"], lst[0], frame["scope"], True)
        task["stack"].append({"body": stmt["body"], "ip": 0, "scope": frame["scope"],
                              "kind": "loop", "loop_type": "for", "list": lst,
                              "index": 0, "var": stmt["var"], "line": stmt["line"]})
        return self._normal()

    def call_function(self, fname, args=None):
        args = args or []
        function_key = fname.lower()
        if function_key not in self.functions:
            self._set_error(0, "Funcao nao encontrada: " + fname)
            return None
        f = self.functions[function_key]
        scope = {"__parent__": self.variables}
        for j, pname in enumerate(f["params"]):
            scope[pname] = args[j] if j < len(args) else None
        task = {"name": "", "key": "", "line": f["line"], "scope": scope, "wait": 0.0,
                "did_wait": False,
                "stack": [{"body": f["body"], "ip": 0, "scope": scope, "kind": "function",
                           "return_value": None}],
                "return_value": None}
        self._run_task(task)
        if self.last_error:
            return None
        if float(task["wait"]) > 0.0:
            self._set_error(f["line"], "'esperar' nao pode ser usado dentro de uma funcao")
            return None
        return task["return_value"]

    # -------------------------------------------------------------- variaveis
    def _scope_has(self, name, scope):
        s = scope
        while s is not None:
            if name in s:
                return True
            s = s.get("__parent__")
        return False

    def _lookup(self, name, scope):
        s = scope
        while s is not None:
            if name in s:
                return s[name]
            s = s.get("__parent__")
        return None

    def _assign_var(self, name, value, scope, define):
        if define:
            scope[name] = value
            return
        s = scope
        while s is not None:
            if name in s:
                s[name] = value
                return
            s = s.get("__parent__")
        scope[name] = value

    def _truthy(self, v):
        if isinstance(v, bool):
            return v
        if v is None:
            return False
        if isinstance(v, (int, float)):
            return v != 0
        if isinstance(v, str):
            return len(v) > 0
        if isinstance(v, list):
            return len(v) > 0
        return bool(v)

    def eval_tokens(self, tokens, scope=None):
        if not tokens:
            return None
        return self._eval(tokens, scope if scope is not None else {})

    def _eval(self, tokens, scope):
        if not tokens:
            return None
        parser = ExprParser(tokens, scope, self, True)
        value = parser.parse()
        if self.last_error:
            return None
        if parser.has_more():
            self._set_error(0, "Expressao invalida: " + self._tokens_to_string(tokens))
            return None
        return value


class ExprParser:
    def __init__(self, toks, scope, core, strict=True):
        self.toks = toks
        self.pos = 0
        self.scope = scope
        self.core = core
        self.strict = strict

    def has_more(self):
        return self.pos < len(self.toks)

    def parse(self):
        if not self.toks:
            return None
        return self._or()

    def _cur(self):
        if self.pos < len(self.toks):
            return self.toks[self.pos]
        return {"t": "eof", "v": ""}

    def _is_sym(self, v):
        t = self._cur()
        return t["t"] == "sym" and t["v"] == v

    def _is_word(self, w):
        t = self._cur()
        return t["t"] == "word" and t["v"].lower() == w

    def _advance(self):
        t = self._cur()
        self.pos += 1
        return t

    def _err(self, msg):
        if self.strict:
            self.core._set_error(0, msg)

    def _truthy(self, v):
        return self.core._truthy(v)

    def _or(self):
        v = self._and()
        while self._is_word("or") or self._is_word("ou") or self._is_sym("||"):
            self._advance()
            r = self._and()
            v = self._truthy(v) or self._truthy(r)
        return v

    def _and(self):
        v = self._not()
        while self._is_word("and") or self._is_word("e") or self._is_sym("&&"):
            self._advance()
            r = self._not()
            v = self._truthy(v) and self._truthy(r)
        return v

    def _not(self):
        if self._is_word("not") or self._is_word("nao") or self._is_word("não") or self._is_sym("!"):
            self._advance()
            return not self._truthy(self._not())
        return self._compare()

    def _compare(self):
        v = self._add()
        while True:
            op = ""
            for cand in ("==", "!=", "<", ">", "<=", ">="):
                if self._is_sym(cand):
                    op = cand
                    break
            if not op:
                break
            self._advance()
            r = self._add()
            if op == "==":
                v = v == r
            elif op == "!=":
                v = v != r
            elif op == "<":
                v = self._cmp(v, r) < 0
            elif op == ">":
                v = self._cmp(v, r) > 0
            elif op == "<=":
                v = self._cmp(v, r) <= 0
            elif op == ">=":
                v = self._cmp(v, r) >= 0
        return v

    @staticmethod
    def _cmp(a, b):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return float(a) - float(b)
        sa, sb = str(a), str(b)
        return -1.0 if sa < sb else (1.0 if sa > sb else 0.0)

    def _add(self):
        v = self._mul()
        while self._is_sym("+") or self._is_sym("-"):
            op = self._advance()["v"]
            r = self._mul()
            if op == "+":
                if isinstance(v, str) or isinstance(r, str):
                    v = str(v) + str(r)
                elif v is None or r is None:
                    self._err("Operacao com valor nulo")
                    return None
                else:
                    v = v + r
            else:
                if v is None or r is None:
                    self._err("Operacao com valor nulo")
                    return None
                v = v - r
        return v

    def _mul(self):
        v = self._unary()
        while self._is_sym("*") or self._is_sym("/") or self._is_sym("%"):
            op = self._advance()["v"]
            r = self._unary()
            if v is None or r is None:
                self._err("Operacao com valor nulo")
                return None
            if op == "*":
                v = v * r
            elif op == "/":
                if float(r) == 0.0:
                    self._err("Divisao por zero")
                    return 0.0
                v = float(v) / float(r)
            else:
                if int(r) == 0:
                    self._err("Resto de divisao por zero")
                    return 0
                v = int(v) % int(r)
        return v

    def _unary(self):
        if self._is_sym("-"):
            self._advance()
            return -self._unary()
        if self._is_sym("+"):
            self._advance()
            return self._unary()
        return self._primary()

    def _primary(self):
        if self.pos >= len(self.toks):
            self._err("Expressao incompleta")
            return None
        t = self._cur()
        if t["t"] == "num":
            self._advance()
            number = str(t["v"])
            return float(number) if "." in number else int(number)
        if t["t"] == "str":
            self._advance()
            return t["v"]
        if t["t"] == "sym" and t["v"] == "(":
            self._advance()
            v = self._or()
            if not self._is_sym(")"):
                self._err("Faltou ')'")
                return None
            self._advance()
            return v
        if t["t"] == "sym" and t["v"] == "[":
            self._advance()
            arr = []
            while not self._is_sym("]"):
                arr.append(self._or())
                if self._is_sym(","):
                    self._advance()
                elif not self._is_sym("]"):
                    self._err("Faltou ',' ou ']'")
                    return None
            self._advance()
            return arr
        if t["t"] == "word":
            w = t["v"]
            lw = w.lower()
            if (self.pos + 1 < len(self.toks) and self.toks[self.pos + 1]["t"] == "sym"
                    and self.toks[self.pos + 1]["v"] == "("):
                self._advance()
                self._advance()
                args = []
                if not self._is_sym(")"):
                    while True:
                        args.append(self._or())
                        if self._is_sym(","):
                            self._advance()
                            continue
                        break
                if not self._is_sym(")"):
                    self._err("Faltou ')' na funcao '%s'" % w)
                    return None
                self._advance()
                return self._call_func(lw, args)
            if lw in ("verdadeiro", "true"):
                self._advance()
                return True
            if lw in ("falso", "false"):
                self._advance()
                return False
            if lw in ("nulo", "null", "none"):
                self._advance()
                return None
            self._advance()
            if not self.strict:
                return 0
            if not self.core._scope_has(w, self.scope):
                self._err("Variavel nao definida: " + w)
                return None
            return self.core._lookup(w, self.scope)
        self._err("Token inesperado: " + str(t["v"]))
        return None

    def _make_range(self, args):
        if len(args) == 1:
            start, stop, step = 0, int(args[0]), 1
        elif len(args) == 2:
            start, stop, step = int(args[0]), int(args[1]), 1
        elif len(args) == 3:
            start, stop, step = int(args[0]), int(args[1]), int(args[2])
        else:
            self._err("range espera 1, 2 ou 3 argumentos")
            return []
        if step == 0:
            self._err("range nao pode ter passo zero")
            return []
        values = []
        n = start
        guard = 0
        while (step > 0 and n < stop) or (step < 0 and n > stop):
            values.append(n)
            n += step
            guard += 1
            if guard > 100000:
                self._err("range gerou mais de 100000 valores")
                break
        return values

    def _call_func(self, fname, args):
        if not self.strict:
            return 0
        if fname in self.core.functions:
            return self.core.call_function(fname, args)
        host = self.core.host
        if fname in ("key", "tecla"):
            return host.is_key_pressed(str(args[0])) if args and host else False
        if fname == "mouse_x":
            return host.get_mouse_x() if host else 0.0
        if fname == "mouse_y":
            return host.get_mouse_y() if host else 0.0
        if fname in ("time", "tempo"):
            return host.get_time() if host else 0.0
        if fname == "abs":
            return abs(float(args[0])) if args else 0.0
        if fname == "min":
            return min(args[0], args[1]) if len(args) >= 2 else 0
        if fname == "max":
            return max(args[0], args[1]) if len(args) >= 2 else 0
        if fname in ("round", "arredonda"):
            return int(round(float(args[0]))) if args else 0
        if fname in ("random", "aleatorio", "aleatório"):
            import random
            if len(args) >= 2:
                return random.randint(int(args[0]), int(args[1]))
            return random.randint(0, 100)
        if fname == "range":
            return self._make_range(args)
        if fname in ("length", "comprimento", "len"):
            if args and isinstance(args[0], (list, str)):
                return len(args[0])
            return 0
        if fname == "int":
            return int(args[0]) if args else 0
        if fname == "float":
            return float(args[0]) if args else 0.0
        if fname in ("num", "numero", "número", "number"):
            return float(args[0]) if args else 0.0
        if fname in ("str", "texto", "string"):
            return str(args[0]) if args else ""
        self._err("Funcao desconhecida: " + fname)
        return None


class MockHost:
    """Host ficticio para testes: registra as acoes e simula teclas/tempo."""

    def __init__(self):
        self.actions = []
        self.keys = {}
        self.mouse = (0.0, 0.0)
        self.time_sec = 0.0
        self.errors = []

    def do_action(self, name, args, line):
        self.actions.append((name, list(args), line))

    def is_key_pressed(self, key_name):
        return bool(self.keys.get(key_name, False))

    def get_mouse_x(self):
        return self.mouse[0]

    def get_mouse_y(self):
        return self.mouse[1]

    def get_time(self):
        return self.time_sec

    def on_core_error(self, line, message):
        self.errors.append((line, message))
