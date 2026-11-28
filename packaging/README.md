# Empacotamento e distribuição

A primeira versão pública de Luck Assistant é a `1.0.0`. O Windows instala a janela com WebView2, os atalhos e o registro de desinstalação. Linux e macOS abrem a interface no navegador do sistema. Os três pacotes incluem o servidor loopback e seus recursos web.

## Gerar localmente

Crie um ambiente com a versão de manutenção mais recente do Python 3.13 e execute a partir da raiz do projeto. A resolução das dependências desktop está em `build-constraints.txt`.

```console
python -m pip install -r packaging/build-requirements.txt -r requirements.txt
python -m build
python -m PyInstaller --noconfirm packaging/luck.spec
```

| Sistema do build | Etapa depois do PyInstaller | Pacote |
|---|---|---|
| Windows x64 | `ISCC.exe packaging/windows.iss` | `dist/Luck-Setup-<versão>-windows-x64.exe` |
| Ubuntu 22.04 x64 | `bash packaging/linux-deb.sh 1.2.0` | `dist/Luck-1.2.0-linux-amd64.deb` |
| macOS Intel ou Apple Silicon | A receita do workflow copia `Luck.app` e cria o DMG com `hdiutil`. | `dist/Luck-<versão>-macos-<arquitetura>.dmg` |

No Windows, indique o caminho completo do compilador Inno Setup 6 se ele estiver fora do PATH. Execute `dist/Luck/LuckDesktop.exe` para testar a janela e use `Luck.exe` para os comandos de terminal. Para fixar a janela, use a ação **Fixar na barra de tarefas** do Windows. Confira os termos da edição do Inno Setup usada no build antes de uso comercial. [Histórico oficial do Inno Setup 6](https://jrsoftware.org/files/is6-whatsnew.htm) · [Fixação na barra de tarefas do Windows](https://learn.microsoft.com/en-us/windows/apps/develop/windows-integration/pin-to-taskbar).

## Verificar

- **Windows.** Em uma conta de teste, instale o pacote e verifique a lista de aplicativos, os atalhos e os controles da janela. Confira a versão com `Luck.exe --version` na pasta instalada. Ao desinstalar, confira que as preferências do perfil foram preservadas.
- **Linux.** Instale o `.deb` gerado com `sudo apt install ./Luck-1.2.0-linux-amd64.deb` em uma máquina compatível e valide a abertura pelo menu. Encerre o aplicativo antes de atualizar ou remover o pacote.
- **macOS.** Monte o DMG, arraste o app para Aplicativos e valide a abertura pelo Finder. Para distribuição fora da App Store, siga o fluxo de Developer ID e notarização. [Documentação da Apple](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).
- **Python.** Instale a wheel em um ambiente virtual e execute `luck --version`.

## Publicar pelo GitHub

1. Revise os termos de redistribuição dos componentes empacotados. Os diretórios de dados, ambientes virtuais, logs locais e pacotes gerados são excluídos pelo `.gitignore`.
2. Envie o código para o repositório destinado ao Luck. Confirme que a matriz **Validar Luck** passou. Execute **Gerar pacotes de distribuição** na referência da versão candidata.
3. Teste instalação e atualização em máquinas limpas. Assine os artefatos Windows, assine e notarize o app macOS e gere SHA-256 após a assinatura. Anexe os arquivos e checksums a uma GitHub Release com tag correspondente à versão. Inclua nas notas os requisitos por plataforma e as dependências opcionais.

## Ativar o canal de atualização do Windows

O workflow usa o próprio repositório para preencher o canal. Em um build local, passe `/DRepository=OWNER/REPO` ao ISCC para configurar o repositório público escolhido. O instalador gerado sem esse parâmetro pode ser testado antes de criar o repositório.

Para validar a atualização completa, instale primeiro um pacote com canal configurado. Publique uma release estável posterior, com tag no formato `vMAJOR.MINOR.PATCH`, e anexe `Luck-Setup-MAJOR.MINOR.PATCH-windows-x64.exe` como asset. O verificador espera o campo SHA-256 retornado pelo GitHub. Confirme que **Sobre → Atualizações do sistema** oferece a versão, que instala pelo assistente do Windows e que os dados anteriores continuam presentes. [API GitHub Releases](https://docs.github.com/en/rest/releases/releases#get-the-latest-release).

## Edição Windows com voz offline

A edição com voz inclui o motor Whisper, sem salvar os modelos no instalador. Gere o pacote em um diretório separado. No PowerShell, use o mesmo ambiente que gera o pacote padrão.

```powershell
python -m pip install -r requirements-voice.txt
$env:LUCK_BUNDLE_WHISPER = '1'
python -m PyInstaller --noconfirm --workpath build/voice-work --distpath build/voice-bundle packaging/luck.spec
$voiceBundle = (Resolve-Path build/voice-bundle/Luck).Path
ISCC.exe /DVoiceBuild=1 "/DBundleDir=$voiceBundle" packaging/windows.iss
Remove-Item Env:LUCK_BUNDLE_WHISPER
```

O resultado é `dist/Luck-Setup-<versão>-windows-x64-voice.exe`. O instalador padrão e o de voz usam o mesmo perfil e a mesma instalação no Windows. Para manter o runtime de voz ao atualizar, instale a edição correspondente. A edição com voz é construída com o canal automático desativado quando `/DRepository` não é passado.

Em **Preferences → Voice**, escolha Whisper e um modelo. **Download model** mostra o tamanho estimado e pede confirmação. O Luck usa uma revisão fixa da Systran e confere o SHA-256 do arquivo do modelo antes de disponibilizá-lo. A transcrição usa o modelo já preparado ou existente no cache local. Os modelos preparados no perfil podem ser removidos pelo painel.

## Manifesto WinGet

Gere o manifesto a partir do instalador padrão definitivo. O gerador usa o hash real, a URL da release e a identidade de desinstalação do Inno Setup.

```powershell
$version = python -c 'from luck import __version__; print(__version__)'
python packaging/winget_manifest.py "dist/Luck-Setup-$version-windows-x64.exe" build/winget
winget validate --manifest "build/winget/manifests/i/INformigados/LuckAssistant/$version"
```

Para disponibilizar o pacote no catálogo, publique primeiro o executável com o nome usado no manifesto. Valide a URL e o hash e envie os manifestos à comunidade do WinGet. [Criação do manifesto](https://learn.microsoft.com/en-us/windows/package-manager/package/manifest) · [Envio e validação](https://learn.microsoft.com/en-us/windows/package-manager/package/winget-validation).

## Auditoria das dependências do Windows

O workflow **Auditar dependências do Windows** pode ser executado manualmente e também roda toda semana. Cada edição gera metadados das dependências Python e um SBOM CycloneDX com avisos conhecidos. Revise os relatórios ao preparar uma distribuição.

[PyInstaller e execução empacotada](https://pyinstaller.org/en/stable/runtime-information.html) · [Inno Setup e instalação por usuário](https://jrsoftware.org/inno-setup/documentation/topic_setup_privilegesrequired.htm) · [Artefatos do GitHub Actions](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts)
