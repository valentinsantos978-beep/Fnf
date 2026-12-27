# SimpleLangs - módulo nativo opcional

Este módulo registra a classe nativa `SimpleLang` no Godot compilado a partir
deste clone. Ela expõe o catálogo dos sete dialetos didáticos:

- **Portugol Game** (`.pgf`), id `pt`.
- **EasyScript** (`.es`), id `en`.
- **MiniPython** (`.mip`), id `py`.
- **MiniJavaScript** (`.mjs`), id `js`.
- **C** (`.c`), id `c`.
- **C++** (`.cpp`, `.cc`, `.cxx`), id `cpp`.
- **Lua** (`.lua`), id `lua`.

A API inclui nomes, extensões, eventos, palavras-chave, comandos, funções e
detecção da linguagem pelo caminho do arquivo. Todos são subconjuntos didáticos;
C/C++ e Lua são traduzidos pelo addon para a VM, não compilados nativamente nem
executados por um runtime Lua completo.

O interpretador completo e o nó `SimpleScript` ficam em
`addons/simple_langs/`. Assim, um projeto comum não precisa recompilar o Godot:
basta copiar o addon. O módulo nativo é opcional e serve para ferramentas ou
builds que queiram consultar o catálogo diretamente pela API do motor.

Para compilar em uma máquina com as dependências do Godot, execute estes comandos
a partir da raiz do repositorio e copie o módulo para o clone local:

```sh
mkdir -p Godot/modules/simple_langs
cp -a native/simple_langs/. Godot/modules/simple_langs/
cd Godot
scons platform=linuxbsd target=editor
```

A detecção de módulos do Godot inclui automaticamente este diretório quando
`config.py`, `SCsub` e `register_types.*` estão presentes.

A verificação realizada neste workspace foi somente de sintaxe C++ com
`-fsyntax-only`; não houve build completo, link ou teste no motor. O addon GDScript
continua sendo a implementação usada pelo nó `SimpleScript`.
