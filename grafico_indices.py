"""Compara os índices de continuidade dos casos A, B e C por transformador."""

# Imports
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator

# Imports internos
from mle_caso_a import (
    TAXA_FALHA_SE,
    TAXA_FALHA_TRECHO_KM,
    TEMPO_REPARO_SE_H,
    TRAFOS_KVA,
    TRECHOS,
    calcular_alcance,
    montar_adjacencia,
    montar_mle_caso_a,
    ponderar_mle,
)
from mle_caso_b import FUSIVEIS, montar_mle_caso_b
from mle_caso_c import (
    FONTE_ORIGINAL,
    NO_TRANSFERENCIA,
    SECCIONADORA_NF,
    TS_H,
    TT_H,
    montar_mle_caso_c,
    verificar_transferencia,
)


# Dados e constantes
ARQUIVO_INDICES = (
    Path(__file__).resolve().parent / "output_indices" / "comparacao_dic_fic_abc.png"
)
CASOS_GRAFICO = (
    ("A", "A  Sem proteção no alimentador", "#677A91"),
    ("B", "B  Fusíveis nos ramais", "#2869AB"),
    ("C", "C  Fusíveis e self-healing", "#137965"),
)


# Definições

# Usa os dados do exercício. Retorna a ordem dos trafos e um dicionário com os vetores de DIC e FIC de
# cada caso.
def calcular_indices_comparativos():
    trafos = tuple(TRAFOS_KVA)
    nos = (FONTE_ORIGINAL, *trafos)
    ligacoes = tuple((origem, destino) for origem, destino, _, _ in TRECHOS)
    tempos_reparo_h = (TEMPO_REPARO_SE_H, *(tempo for _, _, _, tempo in TRECHOS))
    taxas_falha = np.array([
        TAXA_FALHA_SE,
        *(km * TAXA_FALHA_TRECHO_KM for _, _, km, _ in TRECHOS),
    ])

    alcance = calcular_alcance(montar_adjacencia(nos, TRECHOS))
    setor_original, _ = verificar_transferencia(
        nos, ligacoes, SECCIONADORA_NF, NO_TRANSFERENCIA
    )
    mle_a = montar_mle_caso_a(len(trafos), tempos_reparo_h)
    mle_b = montar_mle_caso_b(alcance, nos, trafos, ligacoes, tempos_reparo_h, FUSIVEIS)
    mle_c = montar_mle_caso_c(mle_b, trafos, ligacoes, setor_original, TS_H, TT_H)

    indices = {}
    for caso, mle in (("A", mle_a), ("B", mle_b), ("C", mle_c)):
        mle_dic, mle_fic = ponderar_mle(mle, taxas_falha)
        indices[caso] = (mle_dic.sum(axis=1), mle_fic.sum(axis=1))

    return trafos, indices


# Recebe a figura, os rótulos dos trafos e os índices por caso. Preenche a figura com os dois painéis. A
# opção compacto ajusta o layout para o app. Retorna None.
def desenhar_grafico_indices(fig, rotulos_trafos, indices, compacto=False):
    fig.clear()
    if not indices:
        fig.text(0.5, 0.5, "Clique em Calcular para gerar o comparativo.",
                 ha="center", va="center", color="#526576", fontsize=10)
        return

    series = [serie for serie in CASOS_GRAFICO if serie[0] in indices]
    eixos = fig.subplots(2, 1, sharex=True)
    if compacto:
        rotacao = 28 if max(map(len, rotulos_trafos)) > 10 else 0
        fig.subplots_adjust(left=0.10, right=0.985, bottom=0.22 if rotacao else 0.12,
                            top=0.88, hspace=0.40)
    else:
        rotacao = 0
        fig.subplots_adjust(left=0.075, right=0.97, bottom=0.12, top=0.79, hspace=0.48)
        fig.text(0.075, 0.945, "Efeito dos fusíveis e do self-healing",
                 fontsize=23, weight="bold", color="#152D42")

    posicoes = np.arange(len(rotulos_trafos))
    largura = 0.30 if compacto else 0.245
    rotulos_compactos = {"A": "Rede base", "B": "Proteção com fusíveis", "C": "Restabelecimento"}
    for indicador, (ax, titulo) in enumerate(zip(
        eixos, ("DIC (h/ano)", "FIC (interrupções/ano)")
    )):
        ax.set_title(titulo, loc="left", fontsize=10 if compacto else 13,
                     weight="bold", color="#152D42", pad=6 if compacto else 10)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#E1E8EF", linewidth=0.8)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#B9C6D2")
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4 if compacto else 5, integer=True))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda valor, _: f"{valor:g}".replace(".", ",")))
        ax.tick_params(axis="both", length=0, pad=4 if compacto else 7,
                       labelsize=8 if compacto else 10, colors="#43596F")

        for serie, (caso, rotulo, cor) in enumerate(series):
            valores = indices[caso][indicador]
            deslocamento = (serie - (len(series) - 1) / 2) * largura
            barras = ax.bar(posicoes + deslocamento, valores, largura * 0.90,
                            color=cor, label=rotulos_compactos[caso] if compacto else rotulo)
            rotulos = [f"{valor:.2f}".replace(".", ",") for valor in valores]
            ax.bar_label(barras, labels=rotulos, padding=2 if compacto else 3,
                         fontsize=7 if compacto else 8, color="#30455B")

        maior_valor = max(max(indices[caso][indicador]) for caso, _, _ in series)
        ax.set_ylim(0, maior_valor * 1.21 if maior_valor else 1)
        ax.set_xticks(posicoes, rotulos_trafos, rotation=rotacao,
                      ha="right" if rotacao else "center")
        ax.tick_params(axis="x", labelbottom=not compacto or indicador == 1)
        ax.set_xlim(-0.52, len(rotulos_trafos) - 0.48)

    alcas, rotulos = eixos[0].get_legend_handles_labels()
    fig.legend(alcas, rotulos, loc="upper left",
               bbox_to_anchor=(0.10, 0.99) if compacto else (0.075, 0.903),
               ncols=3, frameon=False, labelcolor="#324A5F", fontsize=9 if compacto else 10,
               borderaxespad=0)
    if not compacto:
        fig.text(0.075, 0.035,
                 "DIC e FIC contabilizam interrupções acima de 3 minutos.",
                 fontsize=9.5, color="#526576")


# Saídas

# Recebe a ordem dos trafos, os índices por caso e o caminho de saída. Gera e grava o gráfico
# comparativo em PNG e retorna None.
def salvar_grafico_indices(trafos, indices, arquivo):
    fig = Figure(figsize=(12.1, 7.0), facecolor="white")
    desenhar_grafico_indices(fig, [f"Trafo {trafo}" for trafo in trafos], indices)
    arquivo.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(arquivo, dpi=160)


# Execução

# Calcula os índices dos três casos, salva o PNG no caminho de saída e imprime o caminho no terminal.
# Retorna None.
def main():
    trafos, indices = calcular_indices_comparativos()
    salvar_grafico_indices(trafos, indices, ARQUIVO_INDICES)
    print(f"Figura salva em: {ARQUIVO_INDICES}")


if __name__ == "__main__":
    main()

