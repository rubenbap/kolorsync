# Alterações

## [2.0.0] — 2026-12-03
Grande atualização: a Kolorsync foi refeita de raiz e continua totalmente grátis.
### Novo
- Interface nova em PySide6 (Qt): redimensionar e maximizar sem lag, visual neutro com os perfis favoritos em separadores no topo e novo logótipo «Color iris».
- Curva de luminosidade com formas prontas, para levantar as sombras sem queimar o resto.
- Captura do jogo (tecla à escolha) para ver o antes e depois sobre o teu próprio jogo; captura automática opcional.
- Os meus presets: até 20, aplicados a qualquer perfil, com exportação e importação por código curto (KS2-XXXX-XXXX-XXXX).
- Ajuda para daltonismo: três tipos e três graus.
- Com vários monitores, o perfil do jogo muda só o monitor onde o jogo está.
- Fechar a janela deixa só o núcleo leve a correr junto ao relógio.
### Melhorado
- Compilada com Nuitka: .exe com metade do tamanho e arranque mais rápido; menos trabalho em segundo plano.
- Atualizações recusadas sem soma de verificação (SHA-256).
### Nota
- A 2.0 é só para Windows. No macOS, a última versão é a 1.4.2.

## [2.0.0-beta.20.8] — 2026-12-03
### Alterado
- A Kolorsync passa a ser totalmente grátis: deixa de haver Pro. A curva de luminosidade, a ajuda para daltonismo, os 20 presets e exportar/importar por código ficam disponíveis para todos.
- O separador «Pro» passa a chamar-se «Avançado» e saem os avisos dourados «PRO ◆».
### Removido
- O limite de 2 presets da versão grátis e o código de ativação do Pro para testes.
- Imports que não eram usados (a app arranca um pouco mais leve).

## [2.0.0-beta.20.7] — 2026-12-03
### Alterado
- Com vários monitores, o perfil de um jogo muda as cores só no monitor onde o jogo está; os outros ficam normais. Se o jogo passar para outro monitor, as cores vão com ele. Pode desligar-se nas Definições («Só no monitor do jogo»). O Ambiente de trabalho continua a aplicar-se a todos.

## [2.0.0-beta.20.6] — 2026-12-03
### Adicionado
- Os separadores dos perfis no topo têm um «×» para os fechar, como num navegador. O perfil continua guardado e aparece em «Mais»; se estava aberto, volta-se ao Ambiente de trabalho.

## [2.0.0-beta.20.5] — 2026-12-03
### Alterado
- A curva de luminosidade e a ajuda para daltonismo passam a ser só do Pro. Na versão grátis aparecem bloqueadas, com um aviso dourado «PRO ◆». Uma curva já guardada pode ser desligada.

## [2.0.0-beta.20.4] — 2026-12-03
### Alterado
- Exportar e importar presets por código passa a ser só do Pro. Na versão grátis, o painel mostra um aviso no lugar dos separadores; os 2 presets grátis ajustam-se à mão e aplicam-se a qualquer perfil.

## [2.0.0-beta.20.3] — 2026-12-03
### Alterado
- Os meus presets: a versão grátis guarda 2 presets; com o Pro guardam-se até 20 (guardados ou importados por código). Quem já tiver mais não perde nenhum, só não consegue juntar novos.
- A compra do Pro na Store ainda não está ligada: por agora o Pro só se ativa para testes.

## [2.0.0-beta.20.2] — 2026-12-03
### Alterado
- Carregar no logótipo «Kolorsync» no topo volta ao início: abre o Ambiente de trabalho no separador «Ajustes».

## [2.0.0-beta.20.1] — 2026-12-03
### Alterado
- Novo logótipo «Color iris»: roda de seis cores com a pupila quadrada, num quadrado escuro com os cantos cortados. Aparece no ícone da app, na bandeja, na barra de tarefas e na Store.
- O ícone é gerado por código em cada build, em todos os tamanhos (do 16 ao 1024 px).

## [2.0.0-beta.20] — 2026-12-03
### Alterado
- Novo visual de «Ajustes» e «Pro» (versão 3 neutra): pré-visualização grande à esquerda e painel de controlos à direita, com barras segmentadas e o valor ao lado; «Repor» e «Guardar» no fundo do painel; barra de estado fina no fundo da janela.
- Estilos rápidos em botões com a cor de cada um; aviso com a tecla de captura quando ainda não há captura.
- «Pro»: curva em grande com as formas prontas por baixo; antes e depois, tecla de captura e daltonismo no painel da direita.
- Daltonismo: botões com a cor de cada tipo e uma barra de arrastar para o grau (Ligeiro, Moderado, Forte); aplica logo ao escolher.
- Exportar e Importar num só painel com dois separadores.
- Janela estreita: o painel de controlos passa para baixo da pré-visualização.
### Corrigido
- As atualizações comparam bem as versões beta (antes, 2.0.0-beta.20 não era vista como mais nova do que a 2.0.0-beta.19).
### Segurança
- Uma atualização sem soma de verificação (SHA-256) é recusada; o script de atualização usa um nome único na pasta temporária.
- Códigos de partilha colados com tamanho limitado; versões das dependências com limites.

## [2.0.0-beta.19] — 2026-12-03
### Alterado
- Início do novo visual (versão 3 neutra): cores neutras em grafite e branco, com dourado só para o Pro; fontes Chakra Petch nos títulos e Inter no texto (licença OFL, vêm com a app).
- Sem barra lateral: os perfis favoritos ficam como separadores no topo; «Mais» abre a lista completa, com procura e a estrela para pôr ou tirar dos favoritos.
- No topo ficam também «Os meus presets», os Hz do monitor, «Pausar» e as Definições (monitor, notificações, arranque com o Windows e atualizações).
- Interruptores e botões com cantos retos.

## [2.0.0-beta.18] — 2026-12-02
### Alterado
- Cartão «Importar» com o conteúdo centrado quando fica mais alto (janela estreita, cartões lado a lado).
- O código em «Exportar» e a caixa de colar já não ficam cortados em cartões estreitos.
- Com a janela estreita, «+ Guardar o atual» fica com o tamanho normal em vez de ocupar a largura toda.

## [2.0.0-beta.17] — 2026-12-02
### Alterado
- «Os meus presets» mais simples: saiu o «Aplicar em» do topo. O «Aplicar ▾» de cada cartão abre a lista dos teus perfis e escolhes ali onde aplicar (o mesmo em «Experimentar»).
- Cada cartão mostra a captura do jogo onde o preset foi guardado.
- «Partilhar» passa a «Exportar».

## [2.0.0-beta.16] — 2026-12-02
### Alterado
- Novo visual de «Partilhar» e «Importar»: os dois cartões com o mesmo estilo e a mesma altura, o nome do preset em destaque, o código num bilhete maior, e os botões de importar só aparecem quando colas um código válido (com a pré-visualização).

## [2.0.0-beta.15] — 2026-12-02
### Alterado
- Na barra lateral, «Os teus jogos» passa a «Perfis», porque a lista inclui o Ambiente de trabalho, que não é um jogo.

## [2.0.0-beta.14] — 2026-12-02
### Alterado
- «Os meus presets» adapta-se melhor ao tamanho da janela: o topo passa para duas linhas quando é estreito, e os cartões «Partilhar» e «Importar» passam para baixo a toda a largura, lado a lado.
- Cartão «Importar» arrumado: o título já não se sobrepõe e «Guardar nos meus presets» já não fica cortado.
- Os botões de recuar e avançar do rato navegam entre os menus (presets, jogos e separadores).
- O aviso de que o Kolorsync continua junto ao relógio volta a aparecer sempre que fechas a janela (antes só aparecia da primeira vez).

## [2.0.0-beta.13] — 2026-12-02
### Alterado
- Novo separador «Pro» com todas as funções Pro: a curva de luminosidade, o antes e depois com a tua captura e o daltonismo (que passa a ser Pro e sai das predefinições).
- Códigos de partilha muito mais curtos: KS2-XXXX-XXXX-XXXX (com curva, cinco grupos). Já não levam o nome; quem importa escolhe um. Sem letras que se confundem (I/1, O/0). Os códigos KS1 antigos continuam a funcionar.
- «Receber» passa a «Importar», com um cartão novo: caixa grande para colar, verde quando o código é válido e vermelha quando não é, «Guardar nos meus presets» e «Experimentar».
- Cartões dos presets mais estreitos e com o ícone do jogo onde o preset foi guardado, como na barra lateral.
- O botão «Guardado» já não corta o texto e a versão aparece inteira na barra lateral.

## [2.0.0-beta.12] — 2026-12-02
### Alterado
- Novo visual de «Curva e captura»: gráfico com a zona preenchida, barra de tons e etiqueta de quanto clareia as sombras; formas prontas em botões com o desenho da curva; o nome da forma escolhida em destaque; a tecla de captura como uma tecla do teclado, com «Mudar».

## [2.0.0-beta.11] — 2026-12-02
### Corrigido
- Cartões dos presets sem captura: mostram só o gráfico, em grande, com as faixas de cor (antes aparecia duas vezes).

## [2.0.0-beta.10] — 2026-12-02
### Alterado
- Os meus presets passam a cartões: em cima, a captura do jogo escolhido com o preset aplicado (ou o gráfico em grande, sem captura); por baixo, um gráfico com a curva, os canais de cor e as cores antes/depois.
### Adicionado
- Captura automática opcional (desligada por defeito), em «Curva e captura»: tira uma captura na primeira vez que abres cada jogo.

## [2.0.0-beta.9] — 2026-12-02
### Adicionado
- Daltonismo nas Predefinições: verde fraco, vermelho fraco ou azul fraco, em grau ligeiro, moderado ou forte. Realça as diferenças entre cores.
### Alterado
- A curva e a captura passam para um separador próprio no jogo («Curva e captura»), ao lado de «Ajustes».
- A página Os meus presets adapta-se quando a janela fica estreita.

## [2.0.0-beta.8] — 2026-12-02
### Alterado
- Os meus presets passam a ter página própria no menu lateral, com a lista, a partilha por código e a escolha do jogo onde aplicar. No editor do jogo fica só o botão «Guardar o atual como preset», nas Predefinições.

## [2.0.0-beta.7] — 2026-12-02
### Alterado
- A app passa a ser compilada com o Nuitka: o .exe fica com metade do tamanho, arranca mais depressa e é mais difícil de alterar.

## [2.0.0-beta.6] — 2026-12-02
### Melhorado
- Mais leve em segundo plano: a tecla de captura só é vigiada com um jogo com perfil à frente, o programa em foco só é consultado quando muda, e a memória que deixou de ser usada é devolvida ao Windows ao fechar a janela.

## [2.0.0-beta.5] — 2026-12-02
### Alterado
- Os meus presets ficam limitados a 20; com a lista cheia, a app avisa para apagares um antes de guardar outro.

## [2.0.0-beta.4] — 2026-12-02
### Adicionado
- Os meus presets (Pro): guardas as definições atuais com o nome que quiseres (ex.: «donk cs2»), aplicas a qualquer jogo, mudas o nome ou apagas.
- Partilha por código: copias o código de um preset e quem o colar vê a pré-visualização antes de aplicar ou guardar. O código só leva os valores de cor e o nome.

## [2.0.0-beta.3] — 2026-12-02
### Alterado
- A tecla de captura passa a ser à tua escolha: clicas no botão e carregas na tecla, numa combinação (ex.: Ctrl+F10) ou num botão lateral do rato.

## [2.0.0-beta.2] — 2026-12-02
### Adicionado
- Curva de cor (Pro): arrastas cinco pontos para clarear só as sombras sem desbotar o resto, com pontos de partida prontos (Sombras visíveis, Contraste competitivo, Cinema).
- Captura do jogo para a pré-visualização: carrega na tecla de captura (F10 por defeito) dentro do jogo e afinas a curva sobre uma imagem dele, com comparação antes/depois. A captura fica só no teu PC.

## [2.0.0-beta.1] — 2026-12-02
### Alterado
- Interface refeita em PySide6 (Qt): redimensionar e maximizar a janela é fluido, sem lag.
- Ao fechar a janela, o Kolorsync continua a funcionar no ícone junto ao relógio, só com o núcleo leve a correr. Para sair, usa «Sair» no menu desse ícone.
- Abrir o Kolorsync quando já está a correr mostra a janela em vez de um aviso.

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
