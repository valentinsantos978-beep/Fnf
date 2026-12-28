# CoreSix no editor Android

Este diretório contém a implementação do editor Android personalizado baseado na
tag oficial **Godot 4.7.2-stable**. O workflow
`.github/workflows/godot-android-custom-editor.yml` está configurado para compilar
o editor e publicar `Godot-core-six-android-editor-v4.apk`.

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

## Carregamento das extensões

O plugin extrai as bibliotecas para o armazenamento interno do aplicativo e gera
descritores acessiveis por `user://core_six`. As entradas de biblioteca do
descritor usam caminhos absolutos para `dlopen`; a extração evita depender de
streams de `assets`. O retorno `user://` é proposital: esses descritores foram
extraídos para `filesDir`, não permanecem como assets do APK. O workflow confere
arquitetura AArch64, presença dos assets e símbolos de entrada. Essas verificações
estáticas não substituem um teste interativo no aparelho.

## Entrega e teste no aparelho

O workflow está configurado para publicar o APK v4 na release
`core-six-android-editor-v4` depois de verificar assinatura, arquitetura e
símbolos. O v4 usa `versionCode` `40702504`, maior que o valor padrão do v3,
para permitir atualização pelo Android. O APK v3 permanece como histórico; a run
v2 `52173980735` é histórico do editor Godot 4.8. A instalação e o teste
interativo no dispositivo continuam pendentes até que o novo APK seja gerado e
instalado.

Para testar o v4, instale-o em um dispositivo Android arm64 e verifique:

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
   existente e o renderer do jogo exportado não foram sobrescritos.

Em caso de problema, envie o modelo do aparelho e a mensagem relevante do logcat.
