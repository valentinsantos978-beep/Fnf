# CoreSix no editor Android

Este diretório contém a tentativa de empacotar runtimes de linguagem no editor
Android próprio do Godot 4.8. O workflow
`.github/workflows/godot-android-custom-editor.yml` compila o editor, baixa os
binários Android arm64 e gera `godot-core-six-android-editor.apk`.

## Estado atual

- **GDScript:** já é uma linguagem nativa do Godot; não requer runtime externo.
- **Lua, Python e JavaScript/TypeScript:** os descritores e as bibliotecas
  correspondientes são empacotados como assets e extraídos para o armazenamento
  interno pelo plugin Android. A compilação e a verificação estática do APK não
  equivalem a um teste de execução.
- **C e C++:** ainda não há um `ScriptLanguageExtension` anexável e validado para
  `.c`/`.cpp` neste editor. O addon `simple_langs` executa subconjuntos traduzidos
  para uma VM; isso não é compilação nativa nem attachment direto desses
  arquivos. GDExtension nativa também não deve ser apresentada como script C/C++.
- **C#:** fora do escopo.

A run `52160822883` (commit `a61f3ff`) compilou o editor e passou nas verificações
de assinatura e presença dos arquivos. O artefato foi
`godot-core-six-android-editor` (`17996853670`). O download local desse artefato
falhou por restrição de rede do host de storage; portanto, o APK ainda precisa
ser inspecionado/executado em um ambiente Android.

## Validação obrigatória antes de declarar funcionamento

1. Baixe o artefato pela página da run no GitHub e confira `apksigner`.
2. Instale o APK em um dispositivo Android arm64 ou emulador compatível e observe
   `adb logcat` durante a inicialização.
3. Abra um projeto com scripts `.gd`, `.lua`, `.py`, `.js` e `.ts`; verifique se
   as linguagens aparecem em **Attach Script** e se cada script executa um
   programa mínimo.
4. Conferir os logs por `dlopen`, entry point, dependências compartilhadas e
   recursos `res://addons/...` dos plugins de editor.
5. Só depois disso registrar Lua/Python/JS-TS como funcionando. C/C++ continuam
   pendentes de uma implementação própria de script anexável.

Os fontes e scripts de download ficam em `core-six/`; não recriar esses arquivos
em `android/`, que é ignorado pelo Git.
