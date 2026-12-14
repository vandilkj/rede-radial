"""Reconstrói e desenha o alimentador radial a partir da matriz de alcance."""

# Imports
from itertools import count
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Polygon

# Imports internos
from mle_caso_a import TRAFOS_KVA, TRECHOS, calcular_alcance, montar_adjacencia
from mle_caso_b import FUSIVEIS
from mle_caso_c import (
    FONTE_ALTERNATIVA,
    FONTE_ORIGINAL,
    NO_TRANSFERENCIA,
    SECCIONADORA_NF,
    verificar_radialidade,
    verificar_transferencia,
)


# Dados e constantes
ARQUIVO_REDE = Path(__file__).resolve().parent / "output_rede" / "rede_reconstruida_matriz_R.png"


# Definições

# Recebe R de uma rede radial. Retorna a matriz A, mantendo a ligação de i a j quando não há um nó
# intermediário entre eles.
def recuperar_adjacencia(alcance):
    relacoes = np.array(alcance, dtype=bool, copy=True)
    np.fill_diagonal(relacoes, False)
    tem_intermediario = relacoes @ relacoes
    return relacoes & ~tem_intermediario


# Recebe a matriz A. Retorna um dicionário com o par (nível, altura) de cada nó. As folhas definem as
# alturas dos ramos.
def posicionar_nos(adjacencia):
    raiz, = np.flatnonzero(~adjacencia.any(axis=0))
    alturas_folhas = count()
    posicoes = {}

    # Recebe o índice do nó e seu nível. Preenche as posições da subárvore e retorna a altura da sua
    # raiz.
    def posicionar_ramo(no, nivel):
        filhos = np.flatnonzero(adjacencia[no])
        if filhos.size:
            alturas = [posicionar_ramo(filho, nivel + 1) for filho in filhos]
            altura = (alturas[0] + alturas[-1]) / 2
        else:
            altura = -next(alturas_folhas)
        posicoes[no] = nivel, altura
        return altura

    posicionar_ramo(raiz, 0)
    return posicoes


# Recebe os nós, as ligações fechadas e as fontes ativas. Retorna a fonte de cada nó e as ligações
# orientadas da fonte para a carga.
def calcular_fluxos(nos, ligacoes_fechadas, fontes_ativas):
    alimentacao = verificar_radialidade(nos, ligacoes_fechadas, fontes_ativas)
    vizinhos = {no: [] for no in nos}
    for origem, destino in ligacoes_fechadas:
        vizinhos[origem].append(destino)
        vizinhos[destino].append(origem)

    fluxos = set()
    visitados = set(fontes_ativas)
    for fonte in fontes_ativas:
        pendentes = [fonte]
        while pendentes:
            origem = pendentes.pop()
            for destino in vizinhos[origem]:
                if destino not in visitados:
                    visitados.add(destino)
                    fluxos.add((origem, destino))
                    pendentes.append(destino)
    return alimentacao, fluxos


# Recebe o eixo, as extremidades do trecho, a fração da posição, o tipo do dispositivo, o estado de
# abertura e a cor. Desenha o símbolo no eixo e retorna None.
def desenhar_dispositivo(ax, inicio, fim, fracao, simbolo, aberto, cor):
    centro = inicio + fracao * (fim - inicio)
    direcao = (fim - inicio) / np.linalg.norm(fim - inicio)
    normal = np.array([-direcao[1], direcao[0]])
    esquerda = centro - 0.080 * direcao
    direita = centro + 0.080 * direcao
    ax.plot(*zip(esquerda, direita), color="white", linewidth=7, zorder=3)

    if simbolo == "FU":
        vertices = [
            esquerda - 0.045 * normal, direita - 0.045 * normal,
            direita + 0.045 * normal, esquerda + 0.045 * normal,
        ]
        ax.add_patch(Polygon(vertices, facecolor="white", edgecolor=cor, linewidth=1.8, zorder=4))
    else:
        ponta = direita + 0.142 * normal if aberto else direita
        ax.plot(*zip(esquerda, ponta), color=cor, linewidth=1.9, zorder=4)
        ax.scatter(*zip(esquerda, direita), s=12, facecolors="white", edgecolors=cor, zorder=5)

    ax.annotate(simbolo, centro, xytext=(0, -9), textcoords="offset points",
                va="top", ha="center", fontsize=8.5, weight="bold", color=cor, zorder=6)


# Recebe o eixo, as posições, os comprimentos, as potências e os dados de alimentação e fluxo, com a
# falha opcional. Desenha o estado da rede e retorna None.
def desenhar_estado(ax, posicoes, comprimentos_km, trafos_kva, alimentacao, fluxos, falha=None):
    ligacao_na = (NO_TRANSFERENCIA, FONTE_ALTERNATIVA)
    cores_fontes = {FONTE_ORIGINAL: "#256384", FONTE_ALTERNATIVA: "#147868", None: "#83909e"}
    for trecho in (*comprimentos_km, ligacao_na):
        origem, destino = trecho
        inicio, fim = posicoes[origem], posicoes[destino]
        direto = trecho in fluxos
        reverso = (destino, origem) in fluxos
        energizado = direto or reverso
        cor = cores_fontes[alimentacao[origem] if energizado else None]
        x_inicio, x_fim = (fim, inicio) if reverso else (inicio, fim)
        ax.annotate("", xy=x_fim, xytext=x_inicio, arrowprops={
            "arrowstyle": "-|>" if energizado else "-",
            "shrinkA": 13, "shrinkB": 13, "mutation_scale": 14,
            "linewidth": 1.8, "color": cor, "linestyle": "-" if energizado else "--",
        }, zorder=1)

        if trecho == falha:
            meio = inicio + 0.43 * (fim - inicio)
            ax.scatter(*meio, marker="X", s=120, color="#c23842",
                       edgecolors="white", linewidths=0.8, zorder=4)
            ax.annotate(f"Falha em {origem}–{destino}", meio, xytext=(0, 10),
                        textcoords="offset points", ha="center", va="bottom",
                        fontsize=9, weight="bold", color="#a72834", zorder=5)
        elif trecho in comprimentos_km:
            km = f"{comprimentos_km[trecho]:g} km".replace(".", ",")
            ax.annotate(km, (inicio + fim) / 2, xytext=(0, 8), textcoords="offset points",
                        ha="center", va="bottom", fontsize=8, color="#526576", zorder=2)

        if trecho in FUSIVEIS:
            desenhar_dispositivo(ax, inicio, fim, 0.25, "FU", False, cor)
        elif trecho == SECCIONADORA_NF:
            desenhar_dispositivo(ax, inicio, fim, 0.77, "NF", falha is not None, cor)
        elif trecho == ligacao_na:
            desenhar_dispositivo(ax, inicio, fim, 0.50, "NA", not energizado, cor)

    for no, (x, y) in posicoes.items():
        fonte = alimentacao[no]
        eh_fonte = no not in trafos_kva
        cor = cores_fontes[fonte]
        fundos = {FONTE_ORIGINAL: "#e7f3fb", FONTE_ALTERNATIVA: "#def2eb", None: "#eef1f4"}
        ax.scatter(x, y, s=480, color=cor if eh_fonte else fundos[fonte],
                   edgecolors=cor, linewidths=1.3, zorder=7)
        ax.text(x, y, str(no), va="center", ha="center", fontsize=10, weight="bold",
                color="white" if eh_fonte else cor, zorder=8)
        if eh_fonte:
            rotulo = "Fonte alternativa" if no == FONTE_ALTERNATIVA else "Subestação"
            if no == FONTE_ORIGINAL and fonte is None:
                rotulo = "Saída da SE aberta"
        else:
            rotulo = f"{trafos_kva[no]:g} kVA".replace(".", ",")
        ax.annotate(rotulo, (x, y), xytext=(0, -15), textcoords="offset points",
                    ha="center", va="top", fontsize=8.5, color="#526576", zorder=8)

    ax.set_xlim(-0.38, max(x for x, _ in posicoes.values()) + 0.44)
    ax.set_ylim(min(y for _, y in posicoes.values()) - 0.36, 0.34)
    ax.set_axis_off()


# Saídas

# Recebe R, os nós, os comprimentos, as potências e o caminho do PNG. Salva a operação normal e o
# restabelecimento pelo nó 6. Retorna None.
def salvar_grafico(alcance, nos, comprimentos_km, trafos_kva, arquivo):
    adjacencia = recuperar_adjacencia(alcance)
    ligacoes = tuple((nos[i], nos[j]) for i, j in zip(*np.nonzero(adjacencia)))
    comprimentos_km = {trecho: comprimentos_km[trecho] for trecho in ligacoes}
    posicoes = {nos[i]: np.array(p, dtype=float) for i, p in posicionar_nos(adjacencia).items()}
    x_transferencia, y_transferencia = posicoes[NO_TRANSFERENCIA]
    posicoes[FONTE_ALTERNATIVA] = np.array([x_transferencia + 1.17, y_transferencia])
    nos_com_fontes = (*nos, FONTE_ALTERNATIVA)

    verificar_transferencia(nos, ligacoes, SECCIONADORA_NF, NO_TRANSFERENCIA)
    falha = SECCIONADORA_NF
    ligacoes_apos_isolamento = tuple(trecho for trecho in ligacoes if trecho != falha)
    ligacoes_transferidas = (*ligacoes_apos_isolamento, (NO_TRANSFERENCIA, FONTE_ALTERNATIVA))

    fig = Figure(figsize=(11, 8.4), facecolor="white")
    normal, transferido = fig.subplots(2, 1)
    fig.subplots_adjust(left=0.065, right=0.955, bottom=0.115, top=0.855, hspace=0.29)
    fig.text(0.065, 0.95, "Self-healing no alimentador radial",
             fontsize=23, weight="bold", color="#152d42")

    alimentacao, fluxos = calcular_fluxos(nos_com_fontes, ligacoes, (FONTE_ORIGINAL, FONTE_ALTERNATIVA))
    desenhar_estado(normal, posicoes, comprimentos_km, trafos_kva, alimentacao, fluxos)
    normal.set_title("Operação normal  |  NF fechada e NA aberta",
                     loc="left", fontsize=13, weight="bold", color="#152d42", pad=9)

    alimentacao, fluxos = calcular_fluxos(nos_com_fontes, ligacoes_transferidas, (FONTE_ALTERNATIVA,))
    desenhar_estado(transferido, posicoes, comprimentos_km, trafos_kva, alimentacao, fluxos, falha)
    origem, destino = falha
    transferido.set_title(f"Após a falha em {origem}–{destino}  |  NF aberta e NA fechada",
                          loc="left", fontsize=13, weight="bold", color="#152d42", pad=9)

    fig.text(0.065, 0.065,
             "FU  Fusível          NF  Seccionadora normalmente fechada"
             "          NA  Chave de ligação normalmente aberta",
             fontsize=9.2, color="#384e61")
    fig.text(0.065, 0.038,
             "As setas mostram o sentido da alimentação. Linhas cinza tracejadas indicam trechos desenergizados ou abertos.",
             fontsize=8.7, color="#526576")
    arquivo.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(arquivo, dpi=160)



# Execução

# Calcula R para a rede do exercício, gera o PNG e imprime seu caminho. Retorna None.
def main():
    nos = ("SE", *TRAFOS_KVA)
    alcance = calcular_alcance(montar_adjacencia(nos, TRECHOS))
    comprimentos_km = {(origem, destino): km for origem, destino, km, _ in TRECHOS}
    salvar_grafico(alcance, nos, comprimentos_km, TRAFOS_KVA, ARQUIVO_REDE)
    print(f"Figura salva em: {ARQUIVO_REDE}")


if __name__ == "__main__":
    main()
