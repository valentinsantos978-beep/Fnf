# Fnf / Simple Langs para Godot 4

Este repositório contém um addon GDScript com **sete dialetos didáticos** e um
editor Android personalizado baseado em **Godot 4.7.2**. O GDScript oficial já
vem com o Godot; os dialetos compartilham o mesmo parser, a mesma VM, variáveis,
funções, eventos e ações do Godot.

## Catálogo real

| Nome | Arquivo | ID | Como executa |
|---|---|---|---|
| GDScript | `.gd` | — | Linguagem oficial incluída no Godot |
| Portugol Game | `.pgf` | `pt` | Dialeto didático em português |
| EasyScript | `.es` | `en` | Dialeto didático em inglês |
| MiniPython | `.mip` | `py` | Subconjunto didático inspirado em Python |
| MiniJavaScript | `.mjs` | `js` | Subconjunto didático inspirado em JavaScript |
| C didático | `.c` | `c` | Subconjunto traduzido para a VM |
| C++ didático | `.cpp`, `.cc`, `.cxx` | `cpp` | Subconjunto traduzido para a VM |
| Lua didático | `.lua` | `lua` | Subconjunto traduzido para a VM |

MiniPython, MiniJavaScript, C, C++ e o Lua didático **não** são implementações
completas dessas linguagens. C/C++ não são compilados nativamente e o Lua
didático não traz um runtime Lua completo. O tradutor reporta erro com linha
para construções fora do subconjunto documentado.

O editor personalizado está configurado para empacotar **Lua nativo**
(lua-gdextension 0.8.2) e **Python nativo** (godot-pocketpy) para Android arm64.
Eles usam formatos diferentes dos dialetos `.lua` e `.mip`; consulte o guia antes
de misturar os dois usos. JavaScript/TypeScript nativo, C# e compilação nativa de
C/C++ não estão incluídos nesta versão. O Libram disponível exige Godot 4.8+,
portanto não foi empacotado no editor 4.7.2. Os runtimes nativos não são incluídos
automaticamente no APK de debug da demonstração.

## Início rápido

1. Abra a raiz deste repositório no Godot 4.7 ou posterior compatível. O
   projeto de demonstração usa `project.godot` e `main.tscn`.
2. Execute `main.tscn`. A galeria apresenta exemplos 2D/3D dos sete dialetos.
3. Para outro projeto, copie `addons/simple_langs/` para `addons/` do projeto,
   crie um filho `Node` no objeto controlado e anexe
   `res://addons/simple_langs/simple_script.gd` a esse filho.
4. Defina `Source File` (`.pgf`, `.es`, `.mip`, `.mjs`, `.c`, `.cpp`, `.cc`,
   `.cxx` ou `.lua`) ou preencha `Script Text`, escolha o dialeto e configure
   `Target Path`.

Exemplos completos estão em `addons/simple_langs/examples/`; cenas e exemplos
de movimento estão em `examples/`.

## Documentação

- **[GUIA_LINGUAGENS.txt](GUIA_LINGUAGENS.txt)**: guia pronto criado em
  projetos novos pelo editor Android, com GDScript, todos os dialetos,
  customizações, exemplos de Lua/Python nativos e limitações.
- [TUTORIAL_LINGUAGENS.txt](TUTORIAL_LINGUAGENS.txt): referência de instalação,
  sintaxe, comandos, funções e limites dos dialetos.
- [TUTORIAL_PROGRAMACAO.txt](TUTORIAL_PROGRAMACAO.txt): fundamentos de
  programação, tipos, operadores, escopo, loops, funções, eventos e depuração.
- [TUTORIAL_PROJETOS.txt](TUTORIAL_PROJETOS.txt): contador, colisão, pontuação
  com timer e ação personalizada de pulo.
- [GUIA_COMPILAR_APK.txt](GUIA_COMPILAR_APK.txt): requisitos e comandos para
  exportar projetos para Android.

## Editor Android 4.7.2

O workflow
[`.github/workflows/godot-android-custom-editor.yml`](.github/workflows/godot-android-custom-editor.yml)
está configurado para compilar a tag `4.7.2-stable` e publicar o APK
`Godot-core-six-android-editor-v3.apk` na release
`core-six-android-editor-v3`. O APK v3 inclui:

- layout touch em paisagem, com escala automática limitada e painel adicional
  de modificadores desligado por padrão;
- criação rápida de projetos com Compatibility, `main.gd`, `main.tscn` e o guia
  TXT, sem sobrescrever esses três arquivos se já existirem;
- runtimes Lua/Python nativos para arm64, com verificação estática de
  arquitetura e símbolos no build.

O APK v3 está publicado na release `core-six-android-editor-v3`. O build no
GitHub Actions verifica compilação, assinatura, arquitetura e símbolos; isso não
é prova de execução interativa. [Baixe o APK v3](https://github.com/valentinsantos978-beep/Fnf/releases/download/core-six-android-editor-v3/Godot-core-six-android-editor-v3.apk)
e teste-o em um dispositivo Android arm64, informando qualquer erro com o logcat.

O workflow [`.github/workflows/android-apk.yml`](.github/workflows/android-apk.yml)
gera também o APK de debug da demonstração com Godot 4.7.2, JDK 17 e Android
SDK no GitHub Actions. Baixe o artefato `simple-langs-android-debug` na página
**Actions > Android APK**.

## Testes

A referência Python testa parser e VM sem exigir o executável do Godot:

```sh
python3 addons/simple_langs/tests/test_language.py
python3 addons/simple_langs/tests/test_additional_dialects.py
```

O workflow Android executa `tests/godot_smoke.gd` com o Godot headless, carrega
os exemplos, executa a VM e abre as cenas antes de exportar. A referência Python
e o lint não substituem esse teste de integração.

## Módulo nativo opcional

`native/simple_langs/` contém um módulo C++ opcional que registra a classe
`SimpleLang` e expõe o catálogo dos sete dialetos. Para usá-lo em um build,
copie essa pasta para `Godot/modules/simple_langs/` em um clone local. O
interpretador usado pelo nó continua sendo o addon GDScript; para um projeto
comum, copiar o addon é suficiente e não é necessário recompilar o motor.
