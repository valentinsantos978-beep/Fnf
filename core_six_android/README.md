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

O candidato v6 adiciona um workaround somente para o editor e o Project Manager:
ele força uma nova superfície ao mudar de orientação, restaurando o tamanho pelo
layout em seguida, e registra as dimensões recebidas pelo renderer. O comportamento
de edge-to-edge/insets não foi alterado. O renderer e os jogos exportados não são
modificados. O plugin CoreSix também cria recursivamente o diretório do índice do
PocketPy no editor principal antes de o addon gravar `scripts.pyi`, sem substituir
o addon existente no projeto. O APK ainda precisa ser compilado e validado
visualmente no Moto g 34; não deve ser apresentado como correção confirmada antes
desse teste.

O APK v4 está publicado na release `core-six-android-editor-v4`, gerada pela run
`52198894770` (concluída com sucesso). O build verificou assinatura, arquitetura
arm64, símbolos e `versionCode` `40702504`, maior que o valor padrão do v3, para
permitir atualização pelo Android. O APK v3 permanece como histórico; a run v2
`52173980735` é histórico do editor Godot 4.8. A instalação e o teste visual no
dispositivo continuam pendentes.

O APK v5 foi compilado e publicado na release `core-six-android-editor-v5`, pela run
`52346899000` (concluída com sucesso). O build verificiu assinatura, arquitetura
arm64, símbolos e `versionCode` `40702505`; o arquivo tem `180268201` bytes.
Baixe em:
`https://github.com/valentinsantos978-beep/Fnf/releases/download/core-six-android-editor-v5/Godot-core-six-android-editor-v5.apk`.
A instalação, o console e o teste visual no Moto g 34 continuam pendentes de validação
no aparelho. Para testar o candidato v6, instale-o em um dispositivo Android arm64 e verifique:

1. abertura de um projeto existente com o celular deitado de lado, conferindo
   se a interface não está mais esticada verticalmente e se os paineis cabem;
2. abertura do Project Manager sem elementos cortados e alternância entre os
   paineis touch;
3. criação de um projeto novo e execução da cena GDScript criada;
4. inicialização do editor sem erros de GDExtension no `logcat`;
5. attach e execução de programas mínimos em Lua nativo e Python nativo;
6. distinção entre os arquivos `.lua` didáticos do SimpleScript e os scripts
   nativos do lua-gdextension;
7. conferência de que o `rendering/renderer/rendering_method` do projeto
   existente e o renderer do jogo exportado não foram sobrescritos;
8. abertura do console, minimização para a bolinha e retorno ao painel, conferindo
   se linhas novas continuaram chegando enquanto o painel estava minimizado;
9. cópia integral do console e compartilhamento do arquivo completo, sem ADB.

Em caso de problema, envie o modelo do aparelho e o arquivo gerado pelo console.
O v4 permanece disponível como histórico na release `core-six-android-editor-v4`.
