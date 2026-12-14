"""Caso B do exercício de self-healing, com fusíveis nos ramais."""

# Imports
import numpy as np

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
    mostrar_matriz,
    ponderar_mle,
)


# Dados e constantes
# Tronco adotado: SE -> 1 -> 2 -> 6.
# As chaves fusíveis ficam na entrada dos ramais, na orientação origem -> destino.
FUSIVEIS = ((1, 5), (2, 3))


# Definições

# Recebe R, os nós, os trafos, os trechos, os tempos de reparo da SE e dos trechos e as ligações com
# fusível. Retorna a MLE de tempos do caso B.
def montar_mle_caso_b(alcance, nos, trafos, ligacoes, tempos_reparo_h, fusiveis):
    if not set(fusiveis).issubset(ligacoes):
        raise ValueError("Cada fusível deve estar em um trecho orientado da rede.")

    indice = {no: i for i, no in enumerate(nos)}
    indices_trafos = [indice[trafo] for trafo in trafos]
    destinos_fusiveis = [indice[destino] for _, destino in fusiveis]
    # A coluna de cada nó em R indica os nós a montante, incluindo ele próprio.
    # O fusível mais próximo da falha é o de maior profundidade no caminho da SE.
    profundidades = alcance.sum(axis=0)
    mle_tempos = montar_mle_caso_a(len(trafos), tempos_reparo_h)

    for coluna, (_, destino) in enumerate(ligacoes, start=1):
        indice_falha = indice[destino]
        candidatos = [fusivel for fusivel in destinos_fusiveis if alcance[fusivel, indice_falha]]
        fusivel = max(candidatos, key=profundidades.__getitem__, default=None)
        if fusivel is not None:
            # Se o fusível atua, só os trafos a jusante aguardam o reparo.
            mle_tempos[:, coluna] *= alcance[fusivel, indices_trafos]

    return mle_tempos


# Execução

# Usa os dados do exercício e a posição dos fusíveis para calcular as matrizes, o DIC e o FIC por trafo.
# Imprime os resultados e retorna None.
def main():
    trafos = tuple(TRAFOS_KVA)
    nos = ("SE", *trafos)
    ligacoes = tuple((origem, destino) for origem, destino, _, _ in TRECHOS)
    eventos = ("SE", *(f"{origem}-{destino}" for origem, destino in ligacoes))
    tempos_reparo_h = (TEMPO_REPARO_SE_H, *(tempo for _, _, _, tempo in TRECHOS))
    taxas_falha = np.array([
        TAXA_FALHA_SE,
        *(comprimento * TAXA_FALHA_TRECHO_KM for _, _, comprimento, _ in TRECHOS),
    ])

    alcance = calcular_alcance(montar_adjacencia(nos, TRECHOS))
    mle_tempos = montar_mle_caso_b(alcance, nos, trafos, ligacoes, tempos_reparo_h, FUSIVEIS)
    mle_duracao, mle_frequencia = ponderar_mle(mle_tempos, taxas_falha)

    print("Caso B · Fusíveis nas entradas dos ramais")
    print("Trechos com fusível:", ", ".join(f"{origem}-{destino}" for origem, destino in FUSIVEIS))
    print("Tempos de reparo provisórios (A verificar).")
    mostrar_matriz("MLE de tempos de interrupção (h)", mle_tempos, trafos, eventos)
    mostrar_matriz("MLE ponderada para DIC (h/ano)", mle_duracao, trafos, eventos)
    mostrar_matriz("MLE ponderada para FIC (interrupções/ano)", mle_frequencia, trafos, eventos)

    print(f"\n{'Trafo':>5} {'DIC (h/ano)':>14} {'FIC (int./ano)':>15}")
    for trafo, dic, fic in zip(trafos, mle_duracao.sum(axis=1), mle_frequencia.sum(axis=1)):
        print(f"{trafo:>5} {dic:>14.2f} {fic:>15.2f}")


if __name__ == "__main__":
    main()

