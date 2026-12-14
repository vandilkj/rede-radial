# Histórico do Rede Radial

## 1.2.0

- Redes com mais de uma subestação (SE1, SE2, ...). Cada SE alimenta os próprios trafos e tem taxa de falha e tempo de reparo próprios.
- Rede base e proteção com fusíveis: a falha numa SE ou num trecho só interrompe os trafos dessa SE.
- Restabelecimento automático: a NA pode ligar o setor isolado a um ponto externo, a outro alimentador ou diretamente a outra SE.
- Na aba Operação da rede, cada SE tem uma cor e a transferência mostra qual fonte assumiu cada setor.
- Novos templates com várias SEs: Duas subestações interligadas, Três subestações em anel aberto (uma SE socorrida por duas vizinhas), Socorro pela barra de outra SE (NA ligada à barra e setor isolado ramificado) e Subestação sem chave de manobra (SE só com fusíveis, sem restabelecimento).
- Diagramas com uma SE dão os mesmos resultados da versão 1.1.0.

## 1.1.0

- Zoom na área do diagrama unifilar, de 25 % a 400 %, pela roda do mouse, pelos botões − e + ou por Ctrl + e Ctrl −.
- Deslocamento da vista arrastando a área vazia ou com o botão do meio do mouse.
- Botão Ajustar (Ctrl+0), que mostra o diagrama inteiro. Diagramas maiores que a área abrem já ajustados.
- Os diagramas podem ocupar espaço além da área visível, e o JSON aceita essas posições.

## 1.0.0

- Editor de diagramas unifilares com subestação, transformadores, pontos externos, chaves e fusíveis.
- Matrizes de adjacência, alcance e MLE, com comparação de DIC e FIC.
- Simulação de falhas com manobras manuais ou escolha automática do par de chaves.
- Templates, gravação de diagramas em JSON e aviso de alterações pendentes.
- Executável para Windows com ícone próprio e quatro templates incluídos.

A numeração segue o formato `MAIOR.MENOR.CORREÇÃO`. A versão do aplicativo fica em `app_interativo/__init__.py`.
