#import "@preview/touying:0.8.0": *

#let cores = (
  fundo: rgb("#FFFFFF"),
  texto: black,
  destaque: rgb("#007299"),
  alerta: rgb("#BF2172"),
  apagado: rgb("#757575"),
)

#show: touying-slides.with(config-page(paper: "presentation-16-9", margin: 0pt, fill: cores.fundo))
#set document(title: "Teste de usabilidade da guia do ITBI", author: ("Karoline Rodrigues Costa", "Leonardo Brito Gomes", "Luiz Gustavo Silva Carvalho"))
#set text(font: "Inter", lang: "pt", region: "BR", fill: cores.texto)
#set align(center + horizon)
#set table(stroke: none, align: left + horizon, inset: (x: 14pt, y: 8pt))

#let ideia(body, size: 44pt) = text(size: size, block(align(left, body)))
#let legenda(body) = place(bottom + center, box(height: 20%, align(horizon, text(size: 18pt, fill: cores.apagado, body))))
#let destaque(body) = text(fill: cores.destaque, weight: "bold", body)
#let alerta(body) = text(fill: cores.alerta, weight: "bold", body)
#let tela(nome, rotulo, altura: 370pt) = stack(
  spacing: 12pt,
  box(stroke: 0.5pt + cores.apagado, image("figuras/" + nome + ".png", height: altura)),
  text(size: 16pt, rotulo),
)
#let achado(nome, fala, fonte, titulo) = slide[
  #grid(
    columns: (auto, 480pt),
    column-gutter: 50pt,
    tela(nome, titulo),
    align(left)[
      #text(size: 30pt)["#fala"]
      #v(10pt)
      #text(size: 18pt, fill: cores.apagado, fonte)
    ],
  )
]

#slide[
  #ideia[Emitir a guia do ITBI: \ o que o teste mostrou]
  #legenda[Grupo B: Karoline Rodrigues Costa, Leonardo Brito Gomes, Luiz Gustavo Silva Carvalho]
]

// 1. Serviço e fluxo crítico
#slide[
  #ideia[Comprou um imóvel no DF? \ Precisa da #destaque[guia do ITBI].]
  #legenda[ITBI: imposto sobre a transmissão de bens imóveis]
]

#slide[
  #ideia[Página inicial #sym.arrow.r formulário \ #alerta[4 de 5] não chegaram]
  #legenda[Portal atual, sessões da Entrega 1]
]

// 2. Percurso da interface, na cópia usada nas sessões
#slide[
  #grid(
    columns: 5,
    column-gutter: 14pt,
    tela("tela_01", "01 Início", altura: 315pt),
    tela("tela_04", "04 Acesso", altura: 315pt),
    tela("tela_05", "05 Orientações", altura: 315pt),
    tela("tela_06", "06 Formulário", altura: 315pt),
    tela("tela_06c", "06c Protocolo", altura: 315pt),
  )
  #place(bottom + center, dy: -14pt, text(size: 16pt)[
    #link("https://www.figma.com/proto/ObXREG7SsNPGVHg9CIqmD4/UCEngUs-E2-GrupoB---ITBI--DSGov-?node-id=9-52&p=f&scaling=min-zoom&content-scaling=fixed&page-id=3%3A8&starting-point-node-id=9%3A52")[#destaque[Abrir o protótipo]]
  ])
]

// 3. Como o teste foi feito
#slide[
  #ideia[
    #destaque[7] sessões presenciais \
    6 familiarizados com a web (C1) \
    1 com baixo letramento digital (C2) \
    #alerta[0] com acesso ou percepção restrita (C3)
  ]
  #legenda[Notebook, pensamento em voz alta, SUS ao final]
]

#slide[
  #ideia[
    T1. Encontrar o serviço \
    T2. Entrar e chegar ao formulário \
    T3. Registrar o pedido
  ]
  #legenda["Você acabou de comprar um imóvel no DF e precisa emitir a guia do ITBI"]
]

// 4. Vereditos
#slide[
  #text(size: 16pt, table(
    columns: 6,
    table.header[*Requisito*][*Classe*][*Alvo*][*Observado*][*Limites (95%)*][*Veredito*],
    table.hline(),
    [RU01 Chega ao form.], [C1], [≥ 80%], [6 de 6], [60,7% a 100%], [Inconclusivo],
    [RU02 Chega ao form.], [C2], [≥ 80%], [1 de 1], [5,0% a 100%], [Inconclusivo],
    [RU03 Chega, em celular], [C3], [≥ 80%], [sem dados], [sem dados], alerta[Não verificado],
    [RU04 Em até 5 min], [C1], [≥ 80%], [6 de 6], [60,7% a 100%], [Inconclusivo],
    [RU05 Em até 5 min], [C2], [≥ 80%], [1 de 1], [5,0% a 100%], [Inconclusivo],
    [RU06 Até 1 erro de rota], [C2], [≥ 80%], [1 de 1], [5,0% a 100%], [Inconclusivo],
    [RU07 SUS médio], [C1], [≥ 87,5], [92,08], [86,50 a 97,67], [Inconclusivo],
    [RU08 SUS médio], [C2], [≥ 87,5], [20,00], [sem intervalo], [Inconclusivo],
  ))
]

#slide[
  #ideia[6 de 6 ainda é #alerta[inconclusivo]]
  #legenda[Para comprovar 80% com 95% de confiança: 14 de 14]
]

#slide[
  #grid(
    columns: 2,
    column-gutter: 120pt,
    stack(spacing: 24pt, text(size: 96pt, destaque[92]), text(size: 24pt)[C1, 6 pessoas]),
    stack(spacing: 24pt, text(size: 96pt, alerta[20]), text(size: 24pt)[C2, 1 pessoa]),
  )
  #legenda[SUS de 0 a 100. Média geral: 81,79, limites de 61,26 a 100, nota A]
]

#slide[
  #ideia[
    #destaque[5] conformes \
    0 não conformes \
    #alerta[7] não verificáveis no protótipo
  ]
  #legenda[WCAG 2.2. Conformes: 1.4.3, 1.4.11, 2.5.8, 3.2.4 e 3.3.2. As demais dependem de código HTML.]
]

// 5. Achados, com o trecho de gravação
#achado("tela_04", [eu não tenho como criar senha do gov.br que eu não quero criar], [P7, 00:51. 1 de 7 interrompeu o fluxo.], [AT01])
#achado("tela_06_rodape", [É chegar aqui e colocar imprimir?], [P7, 04:06. 2 de 7 hesitaram entre "Imprimir" e "Registrar solicitação".], [AT02])
#achado("tela_nao_encontrado", [Eu não consigo consultar o meu pedido.], [P1, 02:55. 3 de 7 quiseram consultar o pedido ou baixar a guia.], [AT04])

// 6. Backlog de severidade 3 (nenhum item teve severidade 4)
#slide[
  #text(size: 22pt, table(
    columns: (auto, 330pt, 370pt),
    inset: (x: 14pt, y: 14pt),
    table.header[*Item*][*Antes*][*Próxima versão*],
    table.hline(),
    [AT01], [Login antes de explicar o serviço], [Orientações antes do login e opção de atendimento assistido],
    [AT02 \ AI04], [Sete ações no fim do formulário], [Só "Registrar solicitação" em destaque],
    [AT04 \ AI01], ["Serviço não encontrado" ao consultar], [Consulta do protocolo e etapas do pedido visíveis],
  ))
  #legenda[Severidade 3: corrigir os três. Nenhum item teve severidade 4.]
]
