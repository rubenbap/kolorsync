# Alterações

## [1.4.2] — 2026-12-02
### Corrigido
- Mudar a altura da janela já não causa lag: a barra de deslocamento do painel deixou de aparecer e desaparecer (o que obrigava a reorganizar tudo).

## [1.4.1] — 2026-12-02
### Corrigido
- Redimensionar ou maximizar a janela está muito mais fluido: o painel só se reorganiza quando largas a janela, e as barras desenham-se mais depressa.

## [1.4.0] — 2026-12-01
### Adicionado
- Zona de atualizações: a app avisa quando há uma versão nova, mostra as novidades e instala-a com um clique (versão do GitHub).
- A verificação automática pode ser desligada em Atualizações.
- Na versão da Microsoft Store não há verificação própria: as atualizações chegam pela Store.

### Alterado
- O idioma segue sempre o do sistema; o seletor de idioma foi retirado.

## [1.3.1] — 2026-12-01
### Corrigido
- Ícone nítido na barra de tarefas e na janela: desenho próprio para tamanhos pequenos e tamanho certo para a escala do ecrã (100%–200%).
- Pacote da Store com ícones em todas as escalas, para não aparecer desfocado.

## [1.3.0] — 2026-11-30
### Adicionado
- A app está agora em inglês e português: segue a língua do sistema, e pode ser trocada no painel (Idioma → Auto / PT / EN).
- README em inglês (o português passa para README.pt.md).
- Pacote da Store em inglês e português.

## [1.2.0] — 2026-11-30
### Adicionado
- Pacote MSIX para a Microsoft Store, gerado automaticamente em cada versão.
- Na versão da Store, o arranque com o Windows é ligado nas Definições do Windows (Apps → Arranque).

## [1.1.3] — 2026-11-29
### Corrigido
- A roda do rato volta a deslizar o painel quando a barra de deslocamento está visível.

## [1.1.2] — 2026-11-28
### Corrigido
- Redimensionar a janela deixou de ser lento: as barras e a pré-visualização só se redesenham quando a largura muda.
- A barra de deslocamento só aparece quando o painel não cabe na janela, e a roda do rato desliza mais depressa.

## [1.1.1] — 2026-11-28
### Corrigido
- Em ecrãs mais baixos as barras Azul e Saturação ficavam escondidas: o painel passa a deslizar e está mais compacto.
- A roda do rato deixa de mudar os valores das barras sem querer.
- A dica sobre a gama já não sai da janela.

## [1.1.0] — 2026-11-28
### Adicionado
- Cartão Monitor: ver e alterar a taxa de atualização (Hz) de cada monitor, com confirmação e reversão automática.

## [1.0.0] — 2026-11-28
### Adicionado
- Perfis de cor por jogo: gama, brilho, contraste, vermelho/verde/azul e saturação.
- Aplicação automática quando o jogo está em primeiro plano; cores normais ao sair.
- Perfil para o ambiente de trabalho (fora dos jogos).
- Deteção automática de jogos instalados (Steam, Epic, GOG, Riot; no macOS Steam e Aplicações).
- Ícones dos jogos lidos do próprio executável.
- Saturação em placas NVIDIA (vibração digital) e AMD.
- Notificação discreta ao ativar um perfil.
- Predefinições: Vívido, Visibilidade, Cinema, Noite, Competitivo.
- Pré-visualização e teste no ecrã.
- Suporte para macOS (sem saturação).
