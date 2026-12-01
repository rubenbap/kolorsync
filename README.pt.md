<p align="center">
  <img src="assets/kolorsync_256.png" width="128" alt="Kolorsync">
</p>

<h1 align="center">Kolorsync</h1>

<p align="center"><a href="README.md">English</a> · <b>Português</b></p>

<p align="center">
  Perfis de cor por jogo para Windows e macOS.<br>
  Afina a gama, o brilho, o contraste, as cores e a saturação <b>só dentro de cada jogo</b>.<br>
  Quando sais do jogo, o ecrã volta ao normal.
</p>

<p align="center">
  <img src="assets/demo.gif" width="820" alt="Demonstração do Kolorsync">
</p>

<p align="center">
  <img src="assets/screenshot.png" width="820" alt="Painel do Kolorsync">
</p>

> As imagens são uma pré-visualização do design; os jogos e os ícones são genéricos.
> Na app aparecem os ícones verdadeiros, lidos do executável de cada jogo.

## Funcionalidades

- **Perfis por jogo**: gama, brilho, contraste, vermelho, verde, azul e saturação.
- **Automático**: o perfil é aplicado quando o jogo fica em primeiro plano e removido quando sais (Alt+Tab incluído).
- **Ambiente de trabalho**: um perfil próprio para quando não estás a jogar.
- **Deteção de jogos instalados**: Steam, Epic, GOG e Riot (no macOS: Steam e pasta Aplicações).
- **Ícones dos jogos**, lidos do próprio executável, sem internet.
- **Saturação** em placas NVIDIA (vibração digital) e AMD.
- **Predefinições**: Vívido, Visibilidade, Cinema, Noite e Competitivo.
- **Notificação discreta** quando um perfil é ativado.
- **Hz do monitor**: vê e muda a taxa de atualização sem ir às definições do sistema, com confirmação automática (se o ecrã falhar, volta sozinho aos Hz anteriores em 15 s).
- **Português e inglês**: segue automaticamente a língua do sistema.
- **Atualizações na app**: avisa quando há versão nova e instala-a com um clique (na versão da Store, as atualizações chegam pela Store).
- **Arranque com o sistema**, pausa rápida e instância única.

## Transferir

Vai a **[Releases](../../releases)** e transfere:

| Sistema | Ficheiro | Como abrir |
|---|---|---|
| Windows 10/11 | `Kolorsync.exe` | Duplo clique. Se o SmartScreen avisar: *Mais informações → Executar mesmo assim*. |
| macOS 12+ | `Kolorsync-macOS.zip` | Descomprime, arrasta para Aplicações e, na primeira vez, *botão direito → Abrir*. |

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
Kolorsync.py          interface (CustomTkinter)
kolorsync_common.py   definições, perfis, validação e traduções
platform_win.py       Windows: gama (GDI), NVIDIA (NvAPI), AMD (ADL), deteção de jogos
platform_mac.py       macOS: gama (CoreGraphics), app ativa (NSWorkspace), deteção de jogos
assets/               ícone e imagens
scripts/              scripts de compilação
```

## Licença

[MIT](LICENSE)
