# CoreSix no editor Android

Este diretório contém a implementação do editor Android personalizado baseado na
tag oficial **Godot 4.7.2-stable**. O workflow
`.github/workflows/godot-android-custom-editor.yml` está configurado para compilar
o editor e publicar `Godot-core-six-android-editor-v6.apk`.

## Escopo das linguagens

- **GDScript:** linguagem oficial incluída no Godot; não requer runtime externo.
- **Simple Langs:** Portugol Game, EasyScript, MiniPython, MiniJavaScript, C
  didático, C++ didático e Lua didático. São subconjuntos traduzidos para
  a VM do addon, não compiladores nem runtimes completos.
- **Lua nativo:** lua-gdextension 0.8.2 para Android arm64, com compatibilidade
  mínima declarada Godot 4.5.
- **Python nativo:** godot-pocketpy para Android arm64, com compatibilidade mínima
  declarada Godot 4.4. Não é CPython completo nem oferece suporte a pacotes PyPI.

JavaScript/TypeScript nativo **não** está incluído: o Libram disponível declara
Godot 4.8+ e não deve ser rotulado como compatível com 4.7.2 apenas mudando o
descritor. C#, compilação nativa de C/C++ e um runtime Lua completo para o
dialeto didático também não estão incluídos.

Os runtimes nativos pertencem ao editor personalizado. O APK de debug da
demonstração, gerado pelo workflow `android-apk.yml`, não os inclui automaticamente.

## Interface e criação de projetos

O patch aplicado ao clone oficial 4.7.2 limita a escala do editor Android a 100%
ou menos (incluindo valores salvos), mantém o editor em paisagem e usa Compatibility
apenas para a interface do editor. Novos projetos recebem `main.gd`, `main.tscn` e
`GUIA_LINGUAGENS.txt` sem substituir arquivos já existentes. O renderer dos projetos
exportados continua seguindo as configurações deles. O painel adicional de ações
touch começa desligado e pode ser reativado nas configurações do editor.

## Console de diagnóstico no editor

As versões v5 e v6 incluem um terminal dentro do editor Android e do Project Manager.
Ele grava continuamente as mensagens acessíveis do `logcat` do **UID do próprio
aplicativo**, incluindo os processos do editor e as mensagens nativas do Godot,
sem pedir `READ_LOGS`. O painel permite minimizar
para uma bolinha arrastável sem pausar a gravação, copiar o console completo e
compartilhar o arquivo pelo Android. O arquivo fica em
`filesDir/diagnostics/editor-console.log` e é acrescentado entre aberturas do editor.

O escopo é importante: em um APK comum, o Android limita essa leitura ao UID do
próprio aplicativo. Logs de outros aplicativos ou o logcat geral do aparelho ainda
exigem ADB, root ou Shizuku. O console não solicita esses
privilégios e não usa overlay de sistema. Para diagnóstico do esticamento da Cena
e do Editor de script, reproduza o problema com o console aberto ou minimizado e
envie o arquivo completo pelo botão **Enviar arquivo**.

## Carregamento das extensões

O plugin extrai as bibliotecas para o armazenamento interno do aplicativo e gera
descritores acessiveis por `user://core_six`. As entradas de biblioteca do
descritor usam caminhos absolutos para `dlopen`; a extração evita depender de
streams de `assets`. O retorno `user://` é proposital: esses descritores foram
extraídos para `filesDir`, não permanecem como assets do APK. O workflow confere
arquitetura AArch64, presença dos assets e símbolos de entrada. Essas verificações
estáticas não substituem um teste interativo no aparelho.

## Entrega e teste no aparelho

### Candidato v6

Baixe o APK em:
`https://github.com/valentinsantos978-beep/Fnf/releases/download/core-six-android-editor-v6/Godot-core-six-android-editor-v6.apk`.
A release `core-six-android-editor-v6` foi publicada pela run `52361440545`, concluída
com sucesso em 38m24s. O workflow verificiu assinatura, arquitetura arm64, símbolos,
presença dos runtimes e `versionCode` `40702506`. O arquivo tem `180268201` bytes e
SHA-256 `806371ee5cb647f5cce27dad15918cc2380700d470f9603d8cbf04bfbbfd0add`.

O workaround de superfície vale somente para o editor e o Project Manager: ao mudar
de orientação, força uma nova superfície e restaura o tamanho pelo layout, registrando
as dimensões recebidas pelo renderer. O comportamento original de edge-to-edge/insets
não foi alterado. O renderer e os jogos exportados não são modificados.

O plugin CoreSix também tenta criar recursivamente
`addons/godot-pocketpy/typings/godot` no diretório do projeto, somente no editor
principal, sem substituir o addon existente. Isso é um candidato ao erro
`Failed to open index file for writing: res://addons/godot-pocketpy/typings/godot/scripts.pyi`.
A ordem exata entre esse hook e o rebuild différé do PocketPy, e a correção do erro,
ainda precisam ser confirmadas no aparelho; a compilação não prova essa correção.

Para validar o APK v6 em um dispositivo Android arm64, instale-o e verifique:

1. abertura de um projeto existente com o celular deitado de lado, conferindo se a
   interface não está mais esticada verticalmente e se os paineis cabem;
2. abertura do Project Manager sem elementos cortados e alternância entre os paineis
   touch;
3. criação de um projeto novo e execução da cena GDScript criada;
4. inicialização do editor sem erros de GDExtension no `logcat`;
5. attach e execução de programas mínimos em Lua nativo e Python nativo;
6. distinção entre os arquivos `.lua` didáticos do SimpleScript e os scripts nativos
   do lua-gdextension;
7. conferência de que `rendering/renderer/rendering_method` do projeto existente e o
   renderer do jogo exportado não foram sobrescritos;
8. abertura do console, minimização para a bolinha e retorno ao painel, conferindo se
   linhas novas continuaram chegando enquanto o painel estava minimizado;
9. cópia integral do console e compartilhamento do arquivo completo, sem ADB;
10. abertura de um projeto com scripts Python e observação do console: procure pela
    mensagem `Ready for PocketPy index` e pela ausência do erro `Failed to open index
    file for writing` ao reconstruir o índice. Se o erro persistir, envie o arquivo
    completo para investigar caminho, permissões e ordem de inicialização.

A instalação, o console, o esticamento visual e o erro do PocketPy continuam pendentes
de validação no Moto g 34.

### Histórico

O v4 (`core-six-android-editor-v4`, `versionCode` `40702504`) e o v5
(`core-six-android-editor-v5`, `versionCode` `40702505`) permanecem disponíveis como
histórico. A run v2 `52173980735` é histórico do editor Godot 4.8; nenhum desses
resultados valida o comportamento do v6 no aparelho.

Em caso de problema, envie o modelo do aparelho e o arquivo gerado pelo console.
