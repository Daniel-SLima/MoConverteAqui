# MoConverteAqui

Aplicativo gratuito para Windows que organiza, converte e reduz o tamanho de imagens e PDFs diretamente no computador. Não exige conta, não envia arquivos à internet e preserva os originais.

## Baixar e instalar

[**⬇ Baixar e instalar o MoConverteAqui para Windows**](https://github.com/Daniel-SLima/MoConverteAqui/releases/download/v1.0.0/Instalar-MoConverteAqui.exe)

Depois do download, execute `Instalar-MoConverteAqui.exe` e abra o programa pelo Menu Iniciar ou pelo atalho da área de trabalho.

> O Windows pode exibir um aviso porque o programa ainda não possui assinatura digital. Se o arquivo foi baixado deste repositório oficial, escolha **Mais informações → Executar assim mesmo**.

## O que o programa faz

- Comprime imagens JPG, PNG e WebP, com perfil recomendado ou ajuste manual de qualidade e tamanho.
- Corrige automaticamente a orientação de fotos.
- Transforma uma ou várias imagens em PDF, permitindo organizar a ordem.
- Comprime PDFs e avisa quando a redução transforma texto selecionável em imagem.
- Junta PDFs, divide por intervalos, extrai páginas e gira páginas selecionadas.
- Converte páginas de PDF em imagens.
- Processa arquivos em lote sem interromper os demais quando um arquivo apresenta erro.
- Mantém histórico local e mostra a economia de espaço obtida.

## Privacidade e compatibilidade

- Funciona offline no Windows 64 bits.
- Não precisa de Python instalado.
- Não possui login, conta ou armazenamento em nuvem.
- Os arquivos originais nunca são substituídos; os resultados são salvos separadamente.

## Para desenvolvimento

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test,build]"
python -m pytest -v
python -m moconverte
```

## Gerar os arquivos do Windows

```powershell
.\build_windows.ps1       # pasta com o executável
.\build_installer.ps1     # instalador único para distribuição
```

O instalador é criado em `installer-output\Instalar-MoConverteAqui.exe`.

## Licença

Uso não comercial. Consulte os termos das bibliotecas incluídas antes de redistribuir comercialmente.
