# Rede Radial

Editor de redes radiais de distribuição de energia elétrica com análise de continuidade e simulação de *self-healing*. O diagrama unifilar é desenhado na tela e o programa monta as matrizes de adjacência (A) e de alcance (R), a matriz lógico-estrutural (MLE) e os indicadores DIC e FIC de cada transformador.

Desenvolvido como trabalho da disciplina de Smart Grids (tema: Self Healing na Distribuição de Energia Elétrica).

## Funcionalidades

- Editor de diagramas unifilares com uma ou mais subestações, transformadores, pontos externos de transferência, chaves NA/NF e fusíveis.
- Zoom de 25 % a 400 % e deslocamento da vista, para diagramas maiores que a área de desenho.
- Matrizes de adjacência, de alcance e MLE geradas a partir do desenho.
- Cálculo de DIC e FIC por transformador, com comparação entre configurações. Interrupções de até 3 minutos não entram nos indicadores.
- Simulação de falhas com manobras manuais ou escolha automática do par de chaves para restabelecimento.
- Diagramas salvos em JSON, templates prontos e aviso de alterações não salvas.

## Download

O executável para Windows está na página de [Releases](https://github.com/vandilkj/rede-radial/releases/latest). Basta baixar `Rede_Radial_v1.2.0.exe` e abrir com dois cliques; não é preciso instalar Python. Os oito exemplos já vêm no executável, e diagramas salvos na pasta `templates` ao lado do `.exe` também aparecem no menu.

## Execução a partir do código

Requer Python 3.10 ou posterior com Tkinter.

```bash
python -m pip install -r requirements.txt
python -m app_interativo.editor_rede
```

No editor, **Menu → Templates** abre um exemplo da pasta `templates`, **Importar diagrama** (Ctrl+O) abre um JSON de outra pasta e **Novo diagrama** (Ctrl+N) começa do zero. **Ajuda** (F1) mostra os primeiros passos. A roda do mouse, os botões − e + ou Ctrl + e Ctrl − aproximam e afastam o desenho; arrastar a área vazia (ou usar o botão do meio do mouse) move a vista, e **Ajustar** (Ctrl+0) mostra o diagrama inteiro. A janela **Análise de continuidade** apresenta a MLE, o DIC e o FIC, e a aba **Operação da rede** mostra no desenho a falha selecionada e as manobras realizadas.

**Salvar diagrama** (Ctrl+S) atualiza o arquivo de trabalho; na primeira gravação de um diagrama aberto a partir de um template, o programa pede o nome do arquivo. **Exportar diagrama** grava uma cópia em outro caminho. Ao trocar de diagrama ou fechar a janela com alterações pendentes, o programa pergunta se deseja salvá-las.

## Cálculos com várias subestações

Cada SE é a raiz de uma rede radial própria. Na configuração normal, todo trafo tem um único trecho de entrada fechado e é alcançado, pela matriz R, por exatamente uma SE. A linha de cada SE em R indica os trafos que ela alimenta, e as matrizes A e R do editor listam primeiro as SEs (SE1, SE2, ...) e depois os trafos.

Os eventos de falha são cada SE e cada trecho fechado, e a MLE tem uma coluna por evento:

- **Rede base (A):** cada SE tem o próprio disjuntor. Uma falha na SE *k* ou num trecho alimentado por ela interrompe, até o reparo, os trafos da linha de *k* em R. Os trafos das outras SEs ficam com 0 nessa coluna.
- **Proteção com fusíveis (B):** igual à anterior, mas o fusível mais próximo a montante da falha deixa fora só os trafos a jusante dele. Como o fusível está no alimentador da própria SE, as demais SEs não são afetadas.
- **Restabelecimento automático (C):** para um par NF e NA, a NF pertence ao alimentador de uma SE *k* e só manobra falhas dessa SE. Com a NF aberta, o lado ligado a *k* volta em TS quando a falha está no setor isolado. Quando a falha está do lado de *k*, o setor isolado é transferido em TT pela NA, que pode levar a um ponto externo, a um trafo de outro alimentador ou diretamente à barra de outra SE. Ao fechar a NA, ficam ativas só as outras SEs e os pontos externos. O par só vale se o setor isolado inteiro passar a ser atendido sem fechar ciclo nem colocar fontes em paralelo, e sem energizar o lado com falha. No modo automático, cada falha usa o par que restabelece mais trafos e, no empate, a menor soma de tempos.

Os templates mostram os casos particulares:

| Template | O que mostra |
| --- | --- |
| Duas subestações interligadas | Uma NA para ponto externo e outra entre as SEs; a SE2 é socorrida pela SE1 pela interligação. |
| Três subestações em anel aberto | O Posto liga duas NAs, e a SE2 pode ser socorrida pela SE1 ou pela SE3. |
| Socorro pela barra de outra SE | A NA vai direto à barra da SE2, que realimenta um setor isolado com ramificação. |
| Subestação sem chave de manobra | A SE2 só tem fusível; a NA socorre a SE1, mas não há como isolar e transferir a SE2. |

DIC e FIC são as somas das linhas da MLE ponderada pelas taxas, contando só interrupções acima de 3 minutos, como no caso de uma SE. Com uma única SE, os resultados são os mesmos da versão 1.1.0.

## Scripts do exercício

Os scripts da raiz resolvem o exercício de referência (alimentador com seis transformadores) e imprimem as matrizes e os indicadores no terminal.

| Script | Conteúdo |
| --- | --- |
| `mle_caso_a.py` | Caso A: alimentador sem proteção ao longo da rede |
| `mle_caso_b.py` | Caso B: fusíveis nas entradas dos ramais |
| `mle_caso_c.py` | Caso C: restabelecimento automático por transferência pelo nó 6 |
| `grafico_rede.py` | Reconstrói e desenha o alimentador a partir da matriz de alcance (salva em `output_rede/`) |
| `grafico_indices.py` | Compara DIC e FIC dos casos A, B e C por transformador (salva em `output_indices/`) |

```bash
python mle_caso_a.py
python grafico_indices.py
```

Os tempos de reparo, seccionamento e transferência usados nos scripts são valores provisórios e estão indicados no início de cada arquivo.

## Estrutura

```
app_interativo/     editor, análise de continuidade, operação da rede e tema da interface
templates/          diagramas de exemplo em JSON
mle_caso_*.py       casos A, B e C do exercício
grafico_*.py        figuras da rede e dos indicadores
HISTORICO.md        histórico de versões
```

## Versão

1.2.0. A versão instalada aparece na barra de título e em **Menu → Sobre o Rede Radial**, e o histórico está em [HISTORICO.md](HISTORICO.md).

## Autor

Vanderson Xavier
