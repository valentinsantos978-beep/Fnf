# Fnf

## Linguagens simples para Godot 4

Este projeto contém um addon GDScript com quatro linguagens de script além do
GDScript:

- **Portugol Game** (`.pgf`), id `pt`, com palavras em português.
- **EasyScript** (`.es`), id `en`, com palavras curtas em inglês.
- **MiniPython** (`.mip`), id `py`: subconjunto didático com sintaxe inspirada
  em Python.
- **MiniJavaScript** (`.mjs`), id `js`: subconjunto didático com sintaxe inspirada
  em JavaScript.

MiniPython e MiniJavaScript não implementam Python ou JavaScript completos. As
quatro linguagens compartilham o mesmo parser, a mesma máquina virtual, variáveis,
funções, eventos e ações do Godot.

O addon está em `addons/simple_langs/` e não precisa ser recompilado para ser usado
em um projeto Godot 4.

## Início rápido

1. Abra a raiz deste repositório no Godot 4. O projeto de demonstração usa
   `project.godot` e `main.tscn`.
2. Execute `main.tscn`. A cena contém quatro Labels e um SimpleScript para cada
   linguagem.
3. Para outro projeto, copie `addons/simple_langs/` para a pasta `addons/` do
   projeto, crie um filho `Node` no objeto controlado e anexe
   `res://addons/simple_langs/simple_script.gd` a esse filho.
4. Defina `Source File` ou preencha `Script Text`, escolha o dialeto e configure
   `Target Path`.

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

## Documentação

- [TUTORIAL_PROGRAMACAO.txt](TUTORIAL_PROGRAMACAO.txt): fundamentos de
  programação, tipos, operadores, escopo, loops, funções, eventos e depuração.
- [TUTORIAL_LINGUAGENS.txt](TUTORIAL_LINGUAGENS.txt): referência de instalação,
  sintaxe, comandos, funções e limites dos quatro dialetos.
- [TUTORIAL_PROJETOS.txt](TUTORIAL_PROJETOS.txt): contador, colisão, pontuação com
  timer e ação personalizada de pulo.
- [GUIA_COMPILAR_APK.txt](GUIA_COMPILAR_APK.txt): requisitos e comandos para
  exportar o projeto Godot para Android.

## Testes

A referência Python testa o parser e a VM sem exigir o executável do Godot:

```sh
python3 addons/simple_langs/tests/test_language.py
```

Os três scripts GDScript podem ser verificados com o parser do gdtoolkit. A
referência e os testes não substituem um teste de integração no tempo de
execução do Godot.

## Android

O workflow [`.github/workflows/android-apk.yml`](.github/workflows/android-apk.yml)
gera um APK de debug com Godot 4.8, JDK 17 e Android SDK no GitHub Actions. O
artefato se chama `simple-langs-android-debug` e contém
`SimpleLangsDemo-debug.apk`, com assinatura verificada pelo `apksigner`. Na página
**Actions > Android APK**, baixe o artefato `simple-langs-android-debug`.

A exportação pelo Actions foi concluída com sucesso. O APK ainda não foi instalado
ou testado em um dispositivo Android; consulte o guia completo para compilar
localmente, configurar SDK/NDK e usar `adb`.

## Módulo nativo opcional

`native/simple_langs/` contém um módulo C++ opcional que registra a classe
`SimpleLang` e expõe os catálogos das quatro linguagens. Para usá-lo em um build,
copie essa pasta para `Godot/modules/simple_langs/` no clone local. O interpretador
usado pelo nó continua sendo o addon GDScript. Para um projeto comum, copiar o
addon é suficiente; recompilar o motor não é necessário.
