# Fnf

## Linguagens simples para Godot 4

Este projeto contém um addon GDScript com sete dialetos de script além do
GDScript:

- **Portugol Game** (`.pgf`), id `pt`, com palavras em português.
- **EasyScript** (`.es`), id `en`, com palavras curtas em inglês.
- **MiniPython** (`.mip`), id `py`: subconjunto didático com sintaxe inspirada
  em Python.
- **MiniJavaScript** (`.mjs`), id `js`: subconjunto didático com sintaxe inspirada
  em JavaScript.
- **C** (`.c`), id `c`: subconjunto didático traduzido para a VM.
- **C++** (`.cpp`, `.cc`, `.cxx`), id `cpp`: subconjunto didático traduzido para a VM.
- **Lua** (`.lua`), id `lua`: subconjunto didático traduzido para a VM.

MiniPython, MiniJavaScript, C, C++ e Lua não são implementações completas desses
linguagens. C/C++ não são compilados nativamente e Lua não traz um runtime Lua
completo. O tradutor DidacticTranslator aceita o subconjunto documentado nos
exemplos e reporta erro com linha para construções não suportadas. Todos os
dialetos compartilham o mesmo parser, a mesma máquina virtual, variáveis,
funções, eventos e ações do Godot.

O addon está em `addons/simple_langs/` e não precisa ser recompilado para ser usado
em um projeto Godot 4. A execução de C/C++ como código nativo e de Lua como runtime
completo exige a etapa posterior de Godot personalizado/GDExtension; ela não está
incluída neste APK.

## Início rápido

1. Abra a raiz deste repositório no Godot 4. O projeto de demonstração usa
   `project.godot` e `main.tscn`.
2. Execute `main.tscn`. A galeria permite alternar entre demos 2D e 3D com os
   sete dialetos e um exemplo de criação de objetos (`spawn`).
3. Para outro projeto, copie `addons/simple_langs/` para a pasta `addons/` do
   projeto, crie um filho `Node` no objeto controlado e anexe
   `res://addons/simple_langs/simple_script.gd` a esse filho.
4. Defina `Source File` (`.pgf`, `.es`, `.mip`, `.mjs`, `.c`, `.cpp` ou `.lua`)
   ou preencha `Script Text`, escolha o dialeto e configure `Target Path`.

Exemplos da demonstração:

- `demo.pgf`
- `demo.es`
- `demo.mip`
- `demo.mjs`

Exemplos completos:

- `addons/simple_langs/examples/exemplo.pgf`
- `addons/simple_langs/examples/exemplo.es`
- `addons/simple_langs/examples/exemplo.mip`
- `addons/simple_langs/examples/exemplo.mjs`
- `addons/simple_langs/examples/exemplo.c`
- `addons/simple_langs/examples/exemplo.cpp`
- `addons/simple_langs/examples/exemplo.lua`

Os exemplos de movimento e as cenas estão em `examples/`; `examples/main.gd`
cria os objetos 2D/3D sem depender de imagens ou modelos externos.

## Documentação

- [TUTORIAL_PROGRAMACAO.txt](TUTORIAL_PROGRAMACAO.txt): fundamentos de
  programação, tipos, operadores, escopo, loops, funções, eventos e depuração.
- [TUTORIAL_LINGUAGENS.txt](TUTORIAL_LINGUAGENS.txt): referência de instalação,
  sintaxe, comandos, funções e limites dos dialetos originais.
- [TUTORIAL_PROJETOS.txt](TUTORIAL_PROJETOS.txt): contador, colisão, pontuação com
  timer e ação personalizada de pulo.
- [GUIA_COMPILAR_APK.txt](GUIA_COMPILAR_APK.txt): requisitos e comandos para
  exportar o projeto Godot para Android.

## Testes

A referência Python testa o parser e a VM sem exigir o executável do Godot:

```sh
python3 addons/simple_langs/tests/test_language.py
python3 addons/simple_langs/tests/test_additional_dialects.py
```

O workflow Android também executa `tests/godot_smoke.gd` com o Godot headless:
ele carrega os exemplos, executa a VM e abre as cenas 2D/3D antes de exportar.
A referência Python e o lint não substituem esse teste de integração.

## Android

O workflow [`.github/workflows/android-apk.yml`](.github/workflows/android-apk.yml)
gera um APK de debug com Godot 4.8, JDK 17 e Android SDK no GitHub Actions. O
artefato se chama `simple-langs-android-debug` e contém
`SimpleLangsDemo-debug.apk`, com assinatura verificada pelo `apksigner`. Na página
**Actions > Android APK**, baixe o artefato `simple-langs-android-debug`.

A run `52154238482` conclusionou com sucesso: o smoke test do Godot passou com
17 verificacoes, a exportacao foi concluida e o `apksigner` validou a assinatura.
O artefato remoto e `17993932430`; o APK interno tem 28.151.270 bytes e SHA-256
`865fa361ad7f5ba9c226149ad8c401880dc7c8afa3ecb78ba99add1aec5fca8c`.
O APK ainda nao foi baixado localmente nem instalado/testado em um dispositivo
Android; consulte o guia completo para compilar localmente, configurar SDK/NDK e
usar `adb`. O SHA-256 pode mudar a cada rebuild: consulte a anotacao `APK` da run
mais recente em Actions. Links: [demo Android](https://github.com/valentinsantos978-beep/Fnf/actions/runs/52154388220) e
[editor oficial Android](https://github.com/valentinsantos978-beep/Fnf/actions/runs/52152906720).

## Módulo nativo opcional

`native/simple_langs/` contém um módulo C++ opcional que registra a classe
`SimpleLang` e expõe os catálogos dos sete dialetos. Para usá-lo em um build,
copie essa pasta para `Godot/modules/simple_langs/` no clone local. O interpretador
usado pelo nó continua sendo o addon GDScript. Para um projeto comum, copiar o
addon é suficiente; recompilar o motor não é necessário.
