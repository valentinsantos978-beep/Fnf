"""
Testes dos dialetos originais do Simple Langs (pt, en, py e js).

Rode com:
    cd addons/simple_langs/tests
    python3 test_language.py

Estes testes usam a referencia em Python (reference/simple_lang_ref.py) e um
"driver" que simula o no SimpleScript (simple_script.gd), incluindo a
acumulação de temporizadores e a detecção de bordas de tecla.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "reference"))

from simple_lang_ref import SimpleLangRef, MockHost  # noqa: E402


FAILED = []
PASSED = 0


def check(cond, label):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(label)
        print("FALHOU:", label)


class NodeDriver:
    """Simula o no SimpleScript: tick() + timers + bordas de tecla."""

    def __init__(self, dialect="pt"):
        self.host = MockHost()
        self.core = SimpleLangRef(dialect, self.host)
        self.timers = []
        self.key_names = []
        self.key_prev = {}

    def load(self, src):
        ok = self.core.parse(src)
        self.timers = []
        for ename in ("on_timer", "every"):
            for event_index, e in enumerate(self.core.events.get(ename, [])):
                interval = 1.0
                if e["args"]:
                    interval = float(self.core.eval_tokens(e["args"][0], self.core.variables))
                self.timers.append({"name": ename, "event_index": event_index,
                                    "interval": interval, "elapsed": 0.0,
                                    "repeating": ename == "every"})
        self.key_names = []
        for ename in ("on_key", "on_key_up"):
            for e in self.core.events.get(ename, []):
                if e["args"]:
                    k = str(self.core.eval_tokens(e["args"][0], self.core.variables))
                    if k not in self.key_names:
                        self.key_names.append(k)
        return ok

    def tick(self, dt):
        self.core.tick(dt)
        if self.core.events.get("on_frame"):
            self.core.run_event("on_frame", [], "on_frame")
            self.core.tick(0.0)
        for st in list(self.timers):
            st["elapsed"] += dt
            if st["elapsed"] >= st["interval"]:
                if st["repeating"]:
                    st["elapsed"] = 0.0
                else:
                    self.timers.remove(st)
                event_key = st["name"] + "|" + str(st["event_index"])
                self.core.run_event_at(st["name"], st["event_index"], [], event_key)
                self.core.tick(0.0)
        for key_name in self.key_names:
            pressed = self.host.is_key_pressed(key_name)
            was = self.key_prev.get(key_name, False)
            if pressed and not was:
                self.core.run_event_matching("on_key", [key_name], "on_key|" + key_name)
                self.core.tick(0.0)
            elif not pressed and was:
                self.core.run_event_matching("on_key_up", [key_name], "on_key_up|" + key_name)
                self.core.tick(0.0)
            self.key_prev[key_name] = pressed

    def says(self):
        return [a[1][0] for a in self.host.actions if a[0] == "say"]

    def run(self, seconds, dt=0.05):
        t = 0.0
        while t < seconds:
            self.tick(dt)
            t += dt


def run_script(src, dialect="pt", ticks=1, dt=0.016, host=None):
    host = host or MockHost()
    core = SimpleLangRef(dialect, host)
    ok = core.parse(src)
    if not ok:
        return core, host
    core.start()
    for _ in range(ticks):
        core.tick(dt)
    return core, host


# ------------------------------------------------------------------ testes

def test_pt_basic():
    core, host = run_script('ao iniciar:\n    dizer "Ola mundo"\n')
    check(core.last_error == "", "pt: parse basico sem erro")
    check(("say", ["Ola mundo"], 2) in host.actions, "pt: dizer executou")


def test_en_basic():
    core, host = run_script('on start:\n    say "Hello"\n', "en")
    check(core.last_error == "", "en: parse basico sem erro")
    check(("say", ["Hello"], 2) in host.actions, "en: say executou")


def test_variables_and_math():
    core, host = run_script(
        'ao iniciar:\n'
        '    definir x = 10\n'
        '    definir y = 20\n'
        '    dizer x + y\n'
        '    dizer x * 2\n'
        '    dizer "a" + "b"\n'
    )
    says = [str(a[1][0]) for a in host.actions if a[0] == "say"]
    check("30" in says, "pt: soma")
    check("20" in says, "pt: multiplicacao")
    check("ab" in says, "pt: concatenacao de texto")


def test_if_elif_else():
    core, host = run_script(
        'ao iniciar:\n'
        '    definir vida = 5\n'
        '    se vida > 10:\n'
        '        dizer "muita vida"\n'
        '    senao se vida > 3:\n'
        '        dizer "vida media"\n'
        '    senao:\n'
        '        dizer "pouca vida"\n'
    )
    check("vida media" in [str(a[1][0]) for a in host.actions if a[0] == "say"], "pt: senao se")


def test_en_if_else():
    core, host = run_script(
        'on start:\n'
        '    set score = 100\n'
        '    if score >= 100 and score < 200:\n'
        '        say "ok"\n'
        '    else:\n'
        '        say "no"\n',
        "en",
    )
    check("ok" in [str(s[1][0]) for s in host.actions if s[0] == "say"], "en: if com and")


def test_repeat_and_while():
    core, host = run_script(
        'ao iniciar:\n'
        '    definir total = 0\n'
        '    repita 3:\n'
        '        total = total + 1\n'
        '    dizer total\n'
        '    definir i = 0\n'
        '    enquanto i < 3:\n'
        '        i = i + 1\n'
        '    dizer i\n'
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("3" in says, "pt: repita 3")


def test_for_loop():
    core, host = run_script(
        'ao iniciar:\n'
        '    definir soma = 0\n'
        '    para cada n em [1, 2, 3]:\n'
        '        soma = soma + n\n'
        '    dizer soma\n'
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("6" in says, "pt: para cada com lista")


def test_function():
    core, host = run_script(
        'funcao dobro(a):\n'
        '    retorne a * 2\n'
        '\n'
        'ao iniciar:\n'
        '    dizer dobro(21)\n'
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("42" in says, "pt: funcao com retorno")


def test_en_function():
    core, host = run_script(
        'function add(a, b):\n'
        '    return a + b\n'
        '\n'
        'on start:\n'
        '    say add(2, 3)\n',
        "en",
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("5" in says, "en: function com parametros")


def test_break_continue():
    core, host = run_script(
        'ao iniciar:\n'
        '    definir conta = 0\n'
        '    para cada n em [1, 2, 3, 4, 5]:\n'
        '        se n == 2:\n'
        '            continue\n'
        '        se n == 4:\n'
        '            pare\n'
        '        conta = conta + 1\n'
        '    dizer conta\n'
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("2" in says, "pt: continue e pare")


def test_wait():
    host = MockHost()
    core = SimpleLangRef("pt", host)
    core.parse('ao iniciar:\n    dizer "inicio"\n    esperar 1.0\n    dizer "fim"\n')
    core.start()
    core.tick(0.5)
    says = [a[1][0] for a in host.actions if a[0] == "say"]
    check(says == ["inicio"], "pt: esperar congela antes do tempo")
    core.tick(0.6)
    says = [a[1][0] for a in host.actions if a[0] == "say"]
    check(says == ["inicio"], "pt: esperar ainda congelado com 0.6s")
    core.tick(0.5)
    says = [a[1][0] for a in host.actions if a[0] == "say"]
    check(says == ["inicio", "fim"], "pt: esperar libera depois do tempo")


def test_wait_inside_loop():
    host = MockHost()
    core = SimpleLangRef("pt", host)
    core.parse(
        'ao iniciar:\n'
        '    definir i = 0\n'
        '    enquanto i < 3:\n'
        '        dizer i\n'
        '        esperar 0.1\n'
        '        i = i + 1\n'
    )
    core.start()
    for _ in range(50):
        core.tick(0.05)
    says = [a[1][0] for a in host.actions if a[0] == "say"]
    check(says == [0, 1, 2], "pt: esperar dentro de loop")


def test_frame_event():
    drv = NodeDriver("pt")
    drv.load('a cada frame:\n    dizer "frame"\n')
    drv.run(0.12, dt=0.03)
    check(len(drv.says()) >= 2, "pt: evento a cada frame repete")


def test_key_event():
    drv = NodeDriver("pt")
    drv.load(
        'ao apertar "espaco":\n'
        '    dizer "pulou"\n'
        'ao apertar "direita":\n'
        '    dizer "direita"\n'
    )
    drv.host.keys["espaco"] = True
    drv.tick(0.016)
    check(drv.says() == ["pulou"], "pt: tecla espaco dispara so o bloco dela")
    drv.host.keys["espaco"] = False
    drv.host.keys["direita"] = True
    drv.tick(0.016)
    check(drv.says() == ["pulou", "direita"], "pt: tecla direita dispara o dela")
    check(not drv.core.has_task("on_key|espaco"), "pt: tarefa da tecla encerrada")


def test_key_up_event():
    drv = NodeDriver("pt")
    drv.load('ao soltar "espaco":\n    dizer "soltou"\n')
    drv.host.keys["espaco"] = True
    drv.tick(0.016)
    check(drv.says() == [], "pt: soltar nao dispara enquanto pressionada")
    drv.host.keys["espaco"] = False
    drv.tick(0.016)
    check(drv.says() == ["soltou"], "pt: ao soltar dispara")


def test_timer_event():
    drv = NodeDriver("pt")
    drv.load('ao tempo 1.0:\n    dizer "passou"\n')
    drv.run(0.8)
    check(drv.says() == [], "pt: timer nao dispara antes da hora")
    drv.run(0.4)
    check(drv.says() == ["passou"], "pt: timer dispara uma vez")


def test_multiple_timer_intervals_are_independent():
    drv = NodeDriver("pt")
    drv.load(
        'ao tempo 1.0:\n'
        '    dizer "um"\n'
        'ao tempo 2.0:\n'
        '    dizer "dois"\n'
    )
    drv.run(1.1, dt=0.05)
    check(drv.says() == ["um"], "pt: timer de 1s executa somente seu evento")
    drv.run(1.0, dt=0.05)
    check(drv.says() == ["um", "dois"], "pt: timer de 2s nao repete o evento de 1s")
    check(len(drv.timers) == 0, "pt: timers one-shot sao removidos")


def test_every_event():
    drv = NodeDriver("en")
    drv.load('every 0.5:\n    say "tick"\n')
    drv.run(1.6)
    check(len(drv.says()) >= 2, "en: evento every repete")


def test_expressions():
    host = MockHost()
    core = SimpleLangRef("pt", host)
    core.parse(
        'ao iniciar:\n'
        '    dizer 1 + 2 * 3\n'
        '    dizer (1 + 2) * 3\n'
        '    dizer 10 / 4\n'
        '    dizer 10 % 3\n'
        '    dizer 3 > 2 e 2 > 1\n'
        '    dizer nao falso\n'
    )
    core.start()
    core.tick(0.016)
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("7" in says, "pt: precedencia")
    check("9" in says, "pt: parenteses")
    check("2.5" in says, "pt: divisao")
    check("1" in says, "pt: resto")
    check("True" in says, "pt: comparacao com e")
    check("True" in says, "pt: nao falso")


def test_list_and_length():
    core, host = run_script(
        'ao iniciar:\n'
        '    definir lista = [10, 20, 30]\n'
        '    dizer comprimento(lista)\n'
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("3" in says, "pt: comprimento de lista")


def test_unknown_command_does_not_break_parse():
    core, host = run_script('ao iniciar:\n    pular 3\n')
    check(core.last_error == "", "pt: comando desconhecido nao quebra o parse")


def test_undefined_variable_error():
    core, host = run_script('ao iniciar:\n    dizer inexistente\n')
    check("Variavel nao definida" in core.last_error, "pt: variavel inexistente da erro")


def test_unknown_function_error():
    core, host = run_script('ao iniciar:\n    dizer nada(1)\n')
    check("Funcao desconhecida" in core.last_error, "pt: funcao desconhecida da erro")


def test_parse_error_returns_false():
    core = SimpleLangRef("pt", MockHost())
    ok = core.parse('ao iniciar:\n    dizer "ok"\n    se\n')
    check(not ok, "pt: parse com erro retorna False")


def test_pt_en_parity():
    pt, h1 = run_script('ao iniciar:\n    definir x = 2\n    dizer x + 1\n', "pt")
    en, h2 = run_script('on start:\n    set x = 2\n    say x + 1\n', "en")
    check(pt.last_error == "" and en.last_error == "", "pt/en: equivalencia de parse")
    check(h1.actions == h2.actions, "pt/en: equivalencia de acoes")


def test_multiline_string_and_comments():
    core, host = run_script(
        '# comentario\n'
        'ao iniciar:\n'
        '    dizer "linha 1"  # outro comentario\n'
    )
    check(core.last_error == "", "pt: comentarios nao atrapalham")


def test_nested_blocks():
    core, host = run_script(
        'ao iniciar:\n'
        '    definir n = 0\n'
        '    para cada i em [1, 2]:\n'
        '        se i > 1:\n'
        '            n = n + 10\n'
        '        senao:\n'
        '            n = n + 1\n'
        '    dizer n\n'
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("11" in says, "pt: blocos aninhados")


def test_function_names_are_case_insensitive():
    core, host = run_script(
        'funcao Dobro(a):\n'
        '    retorne a * 2\n'
        '\n'
        'ao iniciar:\n'
        '    dizer dobro(21)\n'
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("42" in says, "pt: nome da funcao ignora maiusculas")


def test_portuguese_key_function():
    host = MockHost()
    host.keys["espaco"] = True
    core = SimpleLangRef("pt", host)
    core.parse(
        'ao iniciar:\n'
        '    definir pressionada = tecla("espaco")\n'
        '    dizer pressionada\n'
    )
    core.start()
    core.tick(0.016)
    says = [s[1][0] for s in host.actions if s[0] == "say"]
    check(says == [True], "pt: funcao tecla")


def test_parse_clears_running_tasks():
    host = MockHost()
    core = SimpleLangRef("pt", host)
    core.parse('ao iniciar:\n    esperar 5.0\n')
    core.start()
    core.tick(0.1)
    check(core.is_busy(), "pt: tarea em espera antes do novo parse")
    check(core.parse('ao iniciar:\n    dizer "novo"\n'), "pt: novo parse valido")
    check(not core.is_busy(), "pt: novo parse remove tarefas antigas")


def test_empty_repeat_finishes():
    core, host = run_script('ao iniciar:\n    repita 3:\n    dizer "ok"\n')
    says = [s[1][0] for s in host.actions if s[0] == "say"]
    check(core.last_error == "" and says == ["ok"], "pt: repeat vazio termina")


def test_loop_guard():
    core = SimpleLangRef("pt", MockHost())
    core.max_steps = 100
    core.parse('ao iniciar:\n    enquanto verdadeiro:\n')
    core.start()
    core.tick(0.016)
    check("limite de iteracoes" in core.last_error, "pt: loop vazio e interrompido")


def test_invalid_number_is_rejected():
    core = SimpleLangRef("pt", MockHost())
    ok = core.parse('ao iniciar:\n    dizer 1.2.3\n')
    check(not ok and "Numero invalido" in core.last_error, "pt: numero invalido e rejeitado")


def test_trailing_expression_tokens_are_rejected():
    core, _host = run_script('ao iniciar:\n    definir x = 1 2\n')
    check("Expressao invalida" in core.last_error, "pt: tokens excedentes da expressao da erro")


def test_standalone_function_call_with_multiple_args():
    core, host = run_script(
        'funcao registrar(a, b):\n'
        '    dizer a + b\n'
        '\n'
        'ao iniciar:\n'
        '    registrar(40, 2)\n'
    )
    says = [str(s[1][0]) for s in host.actions if s[0] == "say"]
    check("42" in says, "pt: chamada direta de funcao com multiplos argumentos")


def test_parenthesized_custom_action_still_uses_host():
    core, host = run_script('ao iniciar:\n    pular(500)\n')
    check(("pular", [500], 2) in host.actions, "pt: acao personalizada com parenteses")


def test_minipython_basic_and_functions():
    core, host = run_script(
        'def dobro(valor):\n'
        '    return valor * 2\n'
        '\n'
        'on_start:\n'
        '    nome = "Ada"\n'
        '    print("Ola " + nome)\n'
        '    print(dobro(21))\n'
        '    for i in range(3):\n'
        '        print(i)\n'
        '    if len([1, 2]) == 2:\n'
        '        print("ok")\n'
        '    else:\n'
        '        print("no")\n',
        "py",
    )
    says = [s[1][0] for s in host.actions if s[0] == "say"]
    check(core.last_error == "", "MiniPython: parse sem erro")
    check(says == ["Ola Ada", 42, 0, 1, 2, "ok"], "MiniPython: funcao, range e len")


def test_minipython_python_literals_and_sleep():
    core, host = run_script(
        'on_start:\n'
        '    ativo = True\n'
        '    vazia = None\n'
        '    if ativo and not vazia:\n'
        '        print("ok")\n'
        '    sleep(0)\n'
        '    print("depois")\n',
        "py",
    )
    says = [s[1][0] for s in host.actions if s[0] == "say"]
    check(core.last_error == "" and says == ["ok", "depois"],
          "MiniPython: True, None, not e sleep")


def test_minijavascript_basic_and_functions():
    core, host = run_script(
        'function dobro(valor) {\n'
        '    return valor * 2;\n'
        '}\n'
        '\n'
        'on_start() {\n'
        '    let nome = "Ada";\n'
        '    console.log("Ola " + nome);\n'
        '    console.log(dobro(21));\n'
        '    for (let i of [1, 2, 3]) {\n'
        '        console.log(i);\n'
        '    }\n'
        '}\n',
        "js",
    )
    says = [s[1][0] for s in host.actions if s[0] == "say"]
    check(core.last_error == "", "MiniJavaScript: parse sem erro")
    check(says == ["Ola Ada", 42, 1, 2, 3], "MiniJavaScript: function, console.log e for of")


def test_minijavascript_if_else_and_while():
    core, host = run_script(
        'on_start() {\n'
        '    let x = 5;\n'
        '    if (x > 10) {\n'
        '        console.log("high");\n'
        '    } else if (x > 3) {\n'
        '        console.log("medium");\n'
        '    } else {\n'
        '        console.log("low");\n'
        '    }\n'
        '    let i = 0;\n'
        '    while (i < 3) {\n'
        '        console.log(i);\n'
        '        i++;\n'
        '    }\n'
        '}\n',
        "js",
    )
    says = [s[1][0] for s in host.actions if s[0] == "say"]
    check(core.last_error == "", "MiniJavaScript: controle sem erro")
    check(says == ["medium", 0, 1, 2], "MiniJavaScript: else if, while e i++")


def test_minijavascript_events_comments_and_semicolonless_lines():
    host = MockHost()
    core = SimpleLangRef("js", host)
    source = (
        '// comentario\n'
        'on_key("space") {\n'
        '    const texto = \'pulou\'\n'
        '    console.log(texto) // comentario final\n'
        '}\n'
    )
    check(core.parse(source), "MiniJavaScript: evento e aspas simples")
    core.run_event_matching("on_key", ["space"], "on_key|space")
    core.tick(0.016)
    says = [s[1][0] for s in host.actions if s[0] == "say"]
    check(says == ["pulou"], "MiniJavaScript: evento on_key e linhas sem ponto e virgula")


def test_minijavascript_range_and_multiple_arguments():
    core, host = run_script(
        'on_start() {\n'
        '    for (const n of range(1, 4)) {\n'
        '        print(n);\n'
        '    }\n'
        '    console.log("total", 2 + 3);\n'
        '}\n',
        "js",
    )
    says = [s[1] for s in host.actions if s[0] == "say"]
    check(core.last_error == "", "MiniJavaScript: range sem erro")
    check(says == [[1], [2], [3], ["total", 5]], "MiniJavaScript: range e argumentos multiples")


def test_minijavascript_brace_on_next_line_and_empty_block():
    core, host = run_script(
        'on_start()\n'
        '{\n'
        '    if (true)\n'
        '    {\n'
        '        console.log("ok");\n'
        '    }\n'
        '    if (false) {\n'
        '    }\n'
        '}\n',
        "js",
    )
    says = [s[1][0] for s in host.actions if s[0] == "say"]
    check(core.last_error == "" and says == ["ok"],
          "MiniJavaScript: chaves em linhas diferentes e bloco vazio")


def test_minijavascript_unclosed_block_is_an_error():
    core = SimpleLangRef("js", MockHost())
    ok = core.parse('on_start() {\n    console.log("x");\n')
    check(not ok and "nao foi fechada" in core.last_error,
          "MiniJavaScript: chave nao fechada da erro")


def test_minijavascript_classic_for_is_explicitly_rejected():
    core = SimpleLangRef("js", MockHost())
    ok = core.parse('on_start() {\n    for (let i = 0; i < 3; i++) {\n        console.log(i);\n    }\n}\n')
    check(not ok and "for classico" in core.last_error,
          "MiniJavaScript: for classico tem erro explicito")


def test_minipython_print_multiple_arguments_and_negative_range():
    core, host = run_script(
        'on_start:\n'
        '    print("valores", 1 + 2)\n'
        '    for i in range(3, 0, -1):\n'
        '        print(i)\n',
        "py",
    )
    says = [s[1] for s in host.actions if s[0] == "say"]
    check(core.last_error == "", "MiniPython: argumentos multiplos e range negativo")
    check(says == [["valores", 3], [3], [2], [1]],
          "MiniPython: print com multiplos argumentos e range decrescente")


def test_easyscript_set_text_command_and_variable_name():
    core, host = run_script(
        'on start:\n'
        '    set text "Hello"\n'
        '    set text = "variavel"\n'
        '    say text\n',
        "en",
    )
    check(core.last_error == "", "EasyScript: set text nao e confundido com define")
    check(("set_text", ["Hello"], 2) in host.actions, "EasyScript: comando set text")
    check(("say", ["variavel"], 4) in host.actions, "EasyScript: variavel chamada text")


def test_top_level_initializers_run_before_on_start():
    sources = {
        "pt": 'definir x = 2\nao iniciar:\n    dizer x\n',
        "en": 'set x = 2\non start:\n    say x\n',
        "py": 'x = 2\non_start:\n    print(x)\n',
        "js": 'let x = 2;\non_start() {\n    console.log(x);\n}\n',
    }
    for dialect, source in sources.items():
        core, host = run_script(source, dialect)
        says = [s[1][0] for s in host.actions if s[0] == "say"]
        check(core.last_error == "" and says == [2],
              dialect + ": inicializador do topo executa antes de on_start")


def test_top_level_wait_delays_on_start():
    core = SimpleLangRef("pt", MockHost())
    core.parse(
        'definir x = 1\n'
        'esperar 1.0\n'
        'definir x = 2\n'
        'ao iniciar:\n'
        '    dizer x\n'
    )
    core.start()
    core.tick(0.0)
    check(not [a for a in core.host.actions if a[0] == "say"],
          "topo: on_start espera o inicializador com wait")
    core.tick(0.5)
    check(not [a for a in core.host.actions if a[0] == "say"],
          "topo: wait continua pendente")
    core.tick(0.5)
    says = [a[1][0] for a in core.host.actions if a[0] == "say"]
    check(says == [2], "topo: on_start executa depois do wait")


def test_function_local_definition_preserves_global():
    core, host = run_script(
        'definir valor = 10\n'
        'funcao mostrar_local():\n'
        '    definir valor = 20\n'
        '    dizer valor\n'
        'ao iniciar:\n'
        '    mostrar_local()\n'
        '    dizer valor\n'
    )
    says = [a[1][0] for a in host.actions if a[0] == "say"]
    check(says == [20, 10], "escopo: definir local nao altera global")


def test_plain_assignment_in_function_updates_existing_global():
    core, host = run_script(
        'definir valor = 10\n'
        'funcao alterar():\n'
        '    valor = 20\n'
        'ao iniciar:\n'
        '    alterar()\n'
        '    dizer valor\n'
    )
    says = [a[1][0] for a in host.actions if a[0] == "say"]
    check(says == [20], "escopo: atribuicao procura a variavel global existente")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print()
    print("Passaram: %d | Falharam: %d" % (PASSED, len(FAILED)))
    if FAILED:
        for f in FAILED:
            print("  - " + f)
        sys.exit(1)
    print("TODOS OS TESTES PASSARAM")


if __name__ == "__main__":
    main()
