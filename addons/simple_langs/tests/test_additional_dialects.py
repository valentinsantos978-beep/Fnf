"""Testes dos dialetos didacticos C, C++ e Lua."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "reference"))

from simple_lang_ref import SimpleLangRef, MockHost  # noqa: E402


FAILED = []
PASSED = 0


def check(condition, label):
    global PASSED
    if condition:
        PASSED += 1
    else:
        FAILED.append(label)
        print("FALHOU:", label)


def run(source, dialect):
    host = MockHost()
    core = SimpleLangRef(dialect, host)
    ok = core.parse(source)
    if ok:
        core.start()
        for _ in range(30):
            core.tick(0.01)
    return core, host


def says(host):
    return [action[1] for action in host.actions if action[0] == "say"]


def test_c_basic_and_classic_for():
    core, host = run(
        'void on_start() {\n'
        '    int total = 0;\n'
        '    for (int i = 0; i < 4; i++) {\n'
        '        total += i;\n'
        '    }\n'
        '    puts("C ok");\n'
        '    printf("total", total);\n'
        '}\n',
        "c",
    )
    check(core.last_error == "", "C: parse e execucao sem erro: " + core.last_error)
    check(says(host) == [["C ok"], ["total", 6]], "C: for classica e atribuicao composta")


def test_cpp_function_and_range_for():
    core, host = run(
        'int add(int a, int b) {\n'
        '    return a + b;\n'
        '}\n'
        'void on_start() {\n'
        '    for (int n : {1, 2, 3}) {\n'
        '        printf("valor", add(n, 1));\n'
        '    }\n'
        '}\n',
        "cpp",
    )
    check(core.last_error == "", "C++: parse e execucao sem erro: " + core.last_error)
    check(says(host) == [["valor", 2], ["valor", 3], ["valor", 4]],
          "C++: funcao e for range-based")


def test_cpp_if_else_and_decrement():
    core, host = run(
        'void on_start() {\n'
        '    int i = 3;\n'
        '    while (i >= 0) {\n'
        '        if (i == 1) {\n'
        '            puts("um");\n'
        '        } else {\n'
        '            printf("valor", i);\n'
        '        }\n'
        '        i--;\n'
        '    }\n'
        '}\n',
        "cpp",
    )
    check(core.last_error == "", "C++: if/else e decremento sem erro: " + core.last_error)
    check(says(host) == [["valor", 3], ["valor", 2], ["um"], ["valor", 0]],
          "C++: ramificacoes e contador decrescente")


def test_lua_function_condition_and_loops():
    core, host = run(
        'function add(a, b)\n'
        '    return a + b\n'
        'end\n'
        'function on_start()\n'
        '    local total = 0\n'
        '    for i = 1, 3 do\n'
        '        total = total + i\n'
        '    end\n'
        '    if total == 6 then\n'
        '        print("Lua ok")\n'
        '    else\n'
        '        print("erro")\n'
        '    end\n'
        '    for n in ipairs({4, 5}) do\n'
        '        print(add(n, 1))\n'
        '    end\n'
        'end\n',
        "lua",
    )
    check(core.last_error == "", "Lua: parse e execucao sem erro: " + core.last_error)
    check(says(host) == [["Lua ok"], [5], [6]], "Lua: funcao, if, for numerico e ipairs")


def test_lua_while_and_local_without_value():
    core, host = run(
        'function on_start()\n'
        '    local i\n'
        '    i = 0\n'
        '    while i < 2 do\n'
        '        print(i)\n'
        '        i = i + 1\n'
        '    end\n'
        'end\n',
        "lua",
    )
    check(core.last_error == "", "Lua: while e local sem valor: " + core.last_error)
    check(says(host) == [[0], [1]], "Lua: while executa corretamente")


def test_c_void_event_parameter():
    core, host = run('void on_start(void) {\n    puts("ok");\n}\n', "c")
    check(core.last_error == "", "C: void no evento sem erro: " + core.last_error)
    check(says(host) == [["ok"]], "C: void no evento nao vira argumento")


def test_unsupported_syntax_has_explicit_error():
    core = SimpleLangRef("lua", MockHost())
    ok = core.parse('function on_start()\n    repeat\n        print("x")\n    until true\nend\n')
    check(not ok and "nao e suportada" in core.last_error, "Lua: repeat recebe erro explicito")
    core = SimpleLangRef("c", MockHost())
    ok = core.parse('void on_start() {\n    for (int i = 0; i < 3; i += 2) {\n    }\n}\n')
    check(not ok and "i++" in core.last_error, "C: incremento unsupported recebe erro explicito")


def main():
    tests = [value for name, value in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
    print("Passaram: %d | Falharam: %d" % (PASSED, len(FAILED)))
    if FAILED:
        for failure in FAILED:
            print("  -", failure)
        sys.exit(1)
    print("TODOS OS NOVOS DIALETOS PASSARAM")


if __name__ == "__main__":
    main()
