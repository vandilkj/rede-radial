"""Matriz de alcance e caso A do exercício de self-healing."""

# Imports
import numpy as np


# Dados e constantes
TRAFOS_KVA = {1: 500, 2: 112.5, 3: 300, 4: 150, 5: 225, 6: 75}
TAXA_FALHA_SE = 2.0           # falhas/ano
TAXA_FALHA_TRECHO_KM = 0.6    # falhas/(km·ano)
LIMIAR_INDICADORES_H = 3 / 60  # h, interrupções de até 3 min ficam fora do DIC e do FIC.

# A verificar: tempos de reparo provisórios, em horas.
TEMPO_REPARO_SE_H = 4.0

# Origem, destino, comprimento (km), tempo de reparo (h).
TRECHOS = (
    ("SE", 1, 5.0, 2.0),
    (1, 2, 0.9, 2.0),
    (2, 3, 2.0, 2.0),
    (3, 4, 3.0, 2.0),
    (1, 5, 2.0, 2.0),
    (2, 6, 2.5, 2.0),
)


# Definições

# Recebe os nós e os trechos orientados. Retorna A, com A[i, j] igual a 1 quando há um trecho direto de
# i para j.
def montar_adjacencia(nos, trechos):
    indice = {no: i for i, no in enumerate(nos)}
    adjacencia = np.zeros((len(nos), len(nos)), dtype=int)
    for origem, destino, _, _ in trechos:
        adjacencia[indice[origem], indice[destino]] = 1
    return adjacencia


# Recebe a matriz A. Retorna R, com R[i, j] igual a 1 se j for alcançável a partir de i. A diagonal
# inclui o próprio nó.
def calcular_alcance(adjacencia):
    identidade = np.eye(len(adjacencia), dtype=int)
    alcance = identidade.astype(bool)
    caminhos = identidade
    for _ in range(1, len(adjacencia)):
        caminhos = caminhos @ adjacencia
        alcance |= caminhos > 0
    return alcance.astype(int)


# Recebe o número de trafos e os tempos de reparo em horas, um por evento. Retorna a MLE de tempos, com
# trafos nas linhas e eventos nas colunas.
def montar_mle_caso_a(quantidade_trafos, tempos_reparo_h):
    tempos = np.asarray(tempos_reparo_h, dtype=float)
    if tempos.ndim != 1 or not np.all(np.isfinite(tempos) & (tempos > 0)):
        raise ValueError("Informe um tempo de reparo positivo e finito por evento.")
    # No caso A, toda falha interrompe todos os trafos até o reparo.
    return np.tile(tempos, (quantidade_trafos, 1))


# Recebe a MLE de tempos físicos e as taxas anuais de falha por coluna. Retorna as contribuições
# de duração e frequência para interrupções acima de três minutos.
def ponderar_mle(mle_tempos, taxas_falha):
    contabilizada = mle_tempos > LIMIAR_INDICADORES_H
    mle_duracao = np.where(contabilizada, mle_tempos, 0) * taxas_falha
    mle_frequencia = contabilizada * taxas_falha
    return mle_duracao, mle_frequencia


# Saídas

# Recebe o título, a matriz e os rótulos das linhas e colunas. Imprime a matriz no terminal e retorna
# None.
def mostrar_matriz(titulo, matriz, linhas, colunas):
    print(f"\n{titulo}")
    print(" " * 8 + "".join(f"{coluna:>8}" for coluna in colunas))
    for linha, valores in zip(linhas, matriz):
        valores_formatados = "".join(f"{valor:>8g}" for valor in valores)
        print(f"{linha:>8}{valores_formatados}")


# Execução

# Usa os dados do caso A para calcular as matrizes, o DIC e o FIC por trafo. Apresenta os resultados no
# terminal e retorna None.
def main():
    trafos = tuple(TRAFOS_KVA)
    nos = ("SE", *trafos)
    eventos = ("SE", *(f"{origem}-{destino}" for origem, destino, _, _ in TRECHOS))
    taxas_falha = np.array([
        TAXA_FALHA_SE,
        *(comprimento * TAXA_FALHA_TRECHO_KM for _, _, comprimento, _ in TRECHOS),
    ])
    tempos_reparo_h = (TEMPO_REPARO_SE_H, *(tempo for _, _, _, tempo in TRECHOS))

    adjacencia = montar_adjacencia(nos, TRECHOS)
    alcance = calcular_alcance(adjacencia)
    mle_tempos = montar_mle_caso_a(len(trafos), tempos_reparo_h)
    mle_duracao, mle_frequencia = ponderar_mle(mle_tempos, taxas_falha)
    dic = mle_duracao.sum(axis=1)
    fic = mle_frequencia.sum(axis=1)

    print("Caso A · Alimentador sem proteção ao longo da rede")
    print("Tempos de reparo provisórios (A verificar).")
    mostrar_matriz("Matriz de adjacência A", adjacencia, nos, nos)
    mostrar_matriz("Matriz de alcance R", alcance, nos, nos)
    mostrar_matriz("MLE de tempos de interrupção (h)", mle_tempos, trafos, eventos)
    mostrar_matriz("MLE ponderada para DIC (h/ano)", mle_duracao, trafos, eventos)
    mostrar_matriz("MLE ponderada para FIC (interrupções/ano)", mle_frequencia, trafos, eventos)

    print(f"\n{'Trafo':>5} {'Potência (kVA)':>15} {'DIC (h/ano)':>14} {'FIC (int./ano)':>15}")
    for trafo, horas, frequencia in zip(trafos, dic, fic):
        print(f"{trafo:>5} {TRAFOS_KVA[trafo]:>15g} {horas:>14.2f} {frequencia:>15.2f}")


if __name__ == "__main__":
    main()

