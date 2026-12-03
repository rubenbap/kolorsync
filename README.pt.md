<p align="center">
  <img src="assets/kolorsync_logo.png" width="112" alt="Kolorsync">
</p>

<h1 align="center">Kolorsync</h1>

<p align="center"><b>Cada jogo, as suas cores.</b></p>

<p align="center"><a href="README.md">English</a> · <b>Português</b></p>

<p align="center">
  Perfis de cor por jogo para Windows (o macOS fica na versão 1.4.2).<br>
  Afina a gama, o brilho, o contraste, as cores e a saturação <b>só dentro de cada jogo</b>.<br>
  Quando sais do jogo, o ecrã volta ao normal.
</p>

<p align="center">
  <img src="assets/screen_adjust.webp" width="820" alt="Kolorsync: ajustes de um jogo">
</p>

<p align="center">
  <img src="assets/screen_advanced.webp" width="820" alt="Kolorsync: separador Avançado">
</p>

> Pré-visualização do design da versão 2.0 (em inglês); o jogo e o ícone são genéricos.
> Na app aparecem os ícones verdadeiros, lidos do executável de cada jogo.

## Funcionalidades

- **Perfis por jogo**: gama, brilho, contraste, vermelho, verde, azul e saturação, com pré-visualização ao vivo.
- **Automático**: o perfil é aplicado quando o jogo fica em primeiro plano e removido quando sais (Alt+Tab incluído).
- **Favoritos na barra de topo**: os perfis que mais usas como separadores; «Mais» abre a lista completa com procura. O logótipo leva-te de volta ao Ambiente de trabalho.
- **Ambiente de trabalho**: um perfil próprio para quando não estás a jogar.
- **Estilos rápidos**: Padrão, Vívido, Visibilidade, Cinema, Noite e Competitivo.
- **Os meus presets**: até 20 presets teus, aplicados a qualquer perfil, com exportação e importação por código curto (`KS2-XXXX-XXXX-XXXX`).
- **Deteção de jogos instalados**: Steam, Epic, GOG e Riot (no macOS: Steam e pasta Aplicações), com os ícones lidos do executável, sem internet.
- **Saturação** em placas NVIDIA (vibração digital) e AMD.
- **Hz do monitor**: vê e muda a taxa de atualização na barra de topo, com confirmação automática (se o ecrã falhar, volta aos Hz anteriores em 15 s).
- **Português e inglês**, atualizações na app (na versão da Store chegam pela Store), arranque com o sistema, pausa rápida e instância única.

### Avançado

Tudo grátis, sem compras nem contas.

- **Curva de luminosidade**: levanta as sombras sem queimar as zonas claras, com formas prontas.
- **Antes e depois** com uma captura do teu jogo (tecla de captura, manual ou automática se ativares).
- **Ajuda para daltonismo**: três tipos (verde, vermelho ou azul fraco) e três graus. Realça as diferenças entre cores; não é uma correção médica.

## Transferir

Vai a **[Releases](../../releases)** e transfere:

| Sistema | Ficheiro | Como abrir |
|---|---|---|
| Windows 10/11 | `Kolorsync.exe` | Duplo clique. Se o SmartScreen avisar: *Mais informações → Executar mesmo assim*. |
| macOS 12+ | `Kolorsync-macOS.zip` da [v1.4.2](../../releases/tag/v1.4.2) (a 2.0 é só para Windows) | Descomprime, arrasta para Aplicações e, na primeira vez, *botão direito → Abrir*. |

O aviso aparece porque a app ainda não tem assinatura digital paga.

## Anti-cheat

O Kolorsync foi feito para não interferir com anti-cheats (VAC, Vanguard, EAC, BattlEye, FACEIT):

- **Não toca no jogo**: não abre o processo, não lê nem escreve memória, não injeta código, não desenha overlays e não instala drivers.
- Deteta o jogo ativo perguntando ao sistema qual é a janela em primeiro plano, como o Gestor de Tarefas.
- As cores usam as mesmas funções do sistema e do driver que o f.lux, a Luz noturna do Windows, o Painel de Controlo NVIDIA, o AMD Adrenalin e o VibranceGUI.

Nenhum anti-cheat publica uma lista completa do que permite, por isso não há garantias absolutas.
O FACEIT lista o VibranceGUI, que usa o mesmo método, como seguro.

## Privacidade

- Não recolhe dados ([política de privacidade](PRIVACY.md)). A única ligação à internet é a verificação de atualizações da versão do GitHub (pode ser desligada); a versão da Store não se liga à internet.
- Não pede permissões de administrador.
- Só escreve na pasta de definições
  (`%APPDATA%\Kolorsync` no Windows, `~/Library/Application Support/Kolorsync` no macOS)
  e, se ligares o arranque automático, numa entrada de arranque do teu utilizador.
- Ao fechar, repõe as cores originais do monitor, incluindo a calibração que já tinhas.

## Limitações

- **macOS**: a saturação não está disponível (a Apple não dá acesso à vibração da placa gráfica).
- **Windows**: o sistema limita valores muito extremos de gama. Para os permitir, cria o DWORD
  `GdiIcmGammaRange = 256` em `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ICM` e reinicia.
- Alguns jogos em ecrã inteiro exclusivo ignoram a gama; em modo *sem bordas* funciona sempre.
- Placas Intel: gama e cores funcionam; a saturação não.

## Compilar a partir do código

Precisas do Python 3.9+ ([python.org](https://www.python.org/downloads/); no Windows marca *Add Python to PATH*).

```bash
git clone https://github.com/rubenbap/kolorsync.git
cd kolorsync
pip install -r requirements.txt
python Kolorsync.py          # correr sem compilar
```

Para criar o executável:

- **Windows**: `scripts\build_windows.bat` → `dist\Kolorsync.exe`
- **macOS**: `./scripts/build_macos.sh` → `dist/Kolorsync.app`

### Publicar uma versão

O GitHub Actions compila as duas versões em cada push para `main` e publica-as num Release
com o número que está no ficheiro `VERSION`. Para lançar uma versão nova, muda esse número
(por exemplo para `1.3.0`) e faz push.

## Estrutura

```
Kolorsync.py          interface (PySide6 / Qt)
kolorsync_common.py   definições, perfis, validação e traduções
platform_win.py       Windows: gama (GDI), NVIDIA (NvAPI), AMD (ADL), deteção de jogos
platform_mac.py       macOS: gama (CoreGraphics), app ativa (NSWorkspace), deteção de jogos
assets/               ícone e imagens
scripts/              scripts de compilação
```

## Licença

[MIT](LICENSE)
