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
| Windows x64 | `ISCC.exe /DVersion=1.0.0 packaging/windows.iss` | `dist/Luck-Setup-1.0.0-windows-x64.exe` |
| Ubuntu 22.04 x64 | `bash packaging/linux-deb.sh 1.0.0` | `dist/Luck-1.0.0-linux-amd64.deb` |
| macOS Intel ou Apple Silicon | A receita do workflow copia `Luck.app` e cria o DMG com `hdiutil`. | `dist/Luck-1.0.0-macos-<arquitetura>.dmg` |

No Windows, indique o caminho completo do compilador Inno Setup 6 se ele estiver fora do PATH. Execute `dist/Luck/LuckDesktop.exe` para testar a janela e use `Luck.exe` para os comandos de terminal. Para fixar a janela, use a ação **Fixar na barra de tarefas** do Windows. Confira os termos da edição do Inno Setup usada no build antes de uso comercial. [Histórico oficial do Inno Setup 6](https://jrsoftware.org/files/is6-whatsnew.htm) · [Fixação na barra de tarefas do Windows](https://learn.microsoft.com/en-us/windows/apps/develop/windows-integration/pin-to-taskbar).

## Verificar

- **Windows.** Em uma conta de teste, instale o pacote e verifique a lista de aplicativos, os atalhos e os controles da janela. Confira a versão com `Luck.exe --version` na pasta instalada. Ao desinstalar, confira que as preferências do perfil foram preservadas.
- **Linux.** Instale com `sudo apt install ./Luck-1.0.0-linux-amd64.deb` em uma máquina compatível e valide a abertura pelo menu. Encerre o aplicativo antes de atualizar ou remover o pacote.
- **macOS.** Monte o DMG, arraste o app para Aplicativos e valide a abertura pelo Finder. Para distribuição fora da App Store, siga o fluxo de Developer ID e notarização. [Documentação da Apple](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).
- **Python.** Instale a wheel em um ambiente virtual e execute `luck --version`.

## Publicar pelo GitHub

1. Revise os termos de redistribuição dos componentes empacotados. Os diretórios de dados, ambientes virtuais, logs locais e pacotes gerados são excluídos pelo `.gitignore`.
2. Envie o código para o repositório destinado ao Luck. Confirme que a matriz **Validar Luck** passou. Execute **Gerar pacotes de distribuição** na referência da versão candidata.
3. Teste instalação e atualização em máquinas limpas. Assine os artefatos Windows, assine e notarize o app macOS e gere SHA-256 após a assinatura. Anexe os arquivos e checksums a uma GitHub Release com tag correspondente à versão. Inclua nas notas os requisitos por plataforma e as dependências opcionais.

## Ativar o canal de atualização do Windows

O workflow usa o próprio repositório para preencher o canal. Em um build local, passe `/DRepository=OWNER/REPO` ao ISCC para configurar o repositório público escolhido. O instalador gerado sem esse parâmetro pode ser testado antes de criar o repositório.

Para validar a atualização completa, instale primeiro um pacote com canal configurado. Publique uma release estável posterior, com tag no formato `vMAJOR.MINOR.PATCH`, e anexe `Luck-Setup-MAJOR.MINOR.PATCH-windows-x64.exe` como asset. O verificador espera o campo SHA-256 retornado pelo GitHub. Confirme que **Preferences → Updates** oferece a versão, que instala pelo assistente do Windows e que os dados anteriores continuam presentes. [API GitHub Releases](https://docs.github.com/en/rest/releases/releases#get-the-latest-release).

[PyInstaller e execução empacotada](https://pyinstaller.org/en/stable/runtime-information.html) · [Inno Setup e instalação por usuário](https://jrsoftware.org/inno-setup/documentation/topic_setup_privilegesrequired.htm) · [Artefatos do GitHub Actions](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts)
