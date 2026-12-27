# SimpleLangs - módulo nativo opcional

Este módulo registra a classe nativa `SimpleLang` no Godot compilado a partir
deste clone. Ela expõe o catálogo das quatro linguagens didáticas:

- **Portugol Game** (`.pgf`), id `pt`.
- **EasyScript** (`.es`), id `en`.
- **MiniPython** (`.mip`), id `py`.
- **MiniJavaScript** (`.mjs`), id `js`.

A API inclui nomes, extensões, eventos, palavras-chave, comandos, funções e
detecção da linguagem pelo caminho do arquivo. MiniPython e MiniJavaScript são
subconjuntos didáticos, não implementações completas do Python ou JavaScript.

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
