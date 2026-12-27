# Simple Langs para Godot 4

Quatro linguagens simples além do GDScript:

- **Portugol Game** (`.pgf`), id `pt`: `definir`, `se`, `enquanto`, `dizer` etc.
- **EasyScript** (`.es`), id `en`: `set`, `if`, `while`, `say` etc.
- **MiniPython** (`.mip`), id `py`: subconjunto didático com sintaxe inspirada
  em Python, usando `def`, `print` e indentação.
- **MiniJavaScript** (`.mjs`), id `js`: subconjunto didático com sintaxe
  inspirada em JavaScript, usando chaves, `function` e `console.log`.

MiniPython e MiniJavaScript não são implementações completas do Python ou do
JavaScript. As quatro linguagens usam o mesmo núcleo de interpretador.

## Uso rápido

1. Copie esta pasta para `addons/simple_langs` no seu projeto Godot 4.
2. Crie um nó filho do objeto que será controlado e anexe
   `res://addons/simple_langs/simple_script.gd` a esse nó.
3. Defina `Source File` para um `.pgf`, `.es`, `.mip` ou `.mjs`. Se estiver usando
   `Script Text`, escolha `Dialect Id` = `pt`, `en`, `py` ou `js`.
4. Mantenha `Target Path` como `..` quando o SimpleScript for filho do alvo.
5. Deixe `Auto Start` ligado.

A extensão de `Source File` tem precedência sobre `Dialect Id` quando reconhecível.
Variáveis podem ser inicializadas no topo do arquivo; esses inicializadores
executam antes de `on_start`.

Exemplos prontos:

- `examples/exemplo.pgf`
- `examples/exemplo.es`
- `examples/exemplo.mip`
- `examples/exemplo.mjs`

O tutorial completo está em `TUTORIAL_LINGUAGENS.txt` na raiz do repositório.
Fundamentos de programação estão em `TUTORIAL_PROGRAMACAO.txt` e projetos
práticos estão em `TUTORIAL_PROJETOS.txt`.

## Funções personalizadas

```text
funcao dobro(valor):
    retorne valor * 2

ao iniciar:
    dizer dobro(21)
```

```text
function add(a, b):
    return a + b

on start:
    say add(2, 3)
```

```text
def dobro(valor):
    return valor * 2

on_start:
    print(dobro(21))
```

```text
function dobro(valor) {
    return valor * 2;
}

on_start() {
    console.log(dobro(21));
}
```

Comandos desconhecidos podem chamar métodos `sl_nome` no nó alvo, ou ser
registrados em `custom_actions` como `Callable`. Para registrar uma `Callable`
antes de `on_start`, desative `Auto Start` no Inspector e chame `run()` depois do
registro.

## Testes

Na raiz do repositório:

```sh
python3 addons/simple_langs/tests/test_language.py
```

A referência em Python permite testar o parser e a VM sem o executável do Godot.
A sintaxe dos scripts GDScript pode ser verificada com `gdtoolkit`. Não há teste
de integração no runtime Godot neste workspace.

## Módulo nativo opcional

O módulo em `native/simple_langs/` registra a classe `SimpleLang` com o catálogo
e a detecção das extensões quando copiado para `Godot/modules/simple_langs/` em
um clone do Godot. O interpretador usado pelo nó continua sendo este addon;
recompilar o motor não é necessário para usar as linguagens em um projeto comum.

Para exportar o projeto para Android, leia `GUIA_COMPILAR_APK.txt` na raiz.
