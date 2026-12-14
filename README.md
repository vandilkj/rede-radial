# Rede Radial

Editor de redes radiais de distribuição de energia elétrica com análise de continuidade e simulação de *self-healing*. O diagrama unifilar é desenhado na tela e o programa monta as matrizes de adjacência (A) e de alcance (R), a matriz lógico-estrutural (MLE) e os indicadores DIC e FIC de cada transformador.

Desenvolvido como trabalho da disciplina de Smart Grids (tema: Self Healing na Distribuição de Energia Elétrica).

## Funcionalidades

- Editor de diagramas unifilares com subestação, transformadores, pontos externos de transferência, chaves NA/NF e fusíveis.
- Zoom de 25 % a 400 % e deslocamento da vista, para diagramas maiores que a área de desenho.
- Matrizes de adjacência, de alcance e MLE geradas a partir do desenho.
- Cálculo de DIC e FIC por transformador, com comparação entre configurações. Interrupções de até 3 minutos não entram nos indicadores.
- Simulação de falhas com manobras manuais ou escolha automática do par de chaves para restabelecimento.
- Diagramas salvos em JSON, templates prontos e aviso de alterações não salvas.

## Download

O executável para Windows está na página de [Releases](https://github.com/vandilkj/rede-radial/releases/latest). Basta baixar `Rede_Radial_v1.0.0.exe` e abrir com dois cliques; não é preciso instalar Python. Os quatro exemplos já vêm no executável, e diagramas salvos na pasta `templates` ao lado do `.exe` também aparecem no menu.

## Execução a partir do código

Requer Python 3.10 ou posterior com Tkinter.

```bash
python -m pip install -r requirements.txt
python -m app_interativo.editor_rede
```

No editor, **Menu → Templates** abre um exemplo da pasta `templates`, **Importar diagrama** (Ctrl+O) abre um JSON de outra pasta e **Novo diagrama** (Ctrl+N) começa do zero. **Ajuda** (F1) mostra os primeiros passos. A roda do mouse, os botões − e + ou Ctrl + e Ctrl − aproximam e afastam o desenho; arrastar a área vazia (ou usar o botão do meio do mouse) move a vista, e **Ajustar** (Ctrl+0) mostra o diagrama inteiro. A janela **Análise de continuidade** apresenta a MLE, o DIC e o FIC, e a aba **Operação da rede** mostra no desenho a falha selecionada e as manobras realizadas.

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

1.1.0. O histórico está em [HISTORICO.md](HISTORICO.md).

## Autor

Vanderson Xavier
