"""Caso C do exercício de self-healing, com transferência pelo nó 6."""

# Imports
from math import isfinite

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
    mostrar_matriz,
    ponderar_mle,
)
from mle_caso_b import FUSIVEIS, montar_mle_caso_b


# Dados e constantes
# A verificar: tempos totais de interrupção, em horas, desde o desligamento.
TS_H = 0.01   # Restabelecimento pela fonte original após o seccionamento.
TT_H = 0.02   # Restabelecimento pela fonte alternativa.

# Hipótese do exercício: a seccionadora NF fica no fim de 1-2, junto ao nó 2.
# Uma falha no próprio trecho 1-2 fica do lado da SE após a abertura da NF.
SECCIONADORA_NF = (1, 2)
# Assume capacidade suficiente na fonte alternativa para atender o setor transferido.
NO_TRANSFERENCIA = 6
FONTE_ORIGINAL = "SE"
FONTE_ALTERNATIVA = "ALT"


# Definições

# Recebe os nós, as ligações fechadas e as fontes ativas. Retorna a fonte de cada nó, ou None em
# componentes sem fonte. Lança ValueError se houver ciclo ou fontes em paralelo.
def verificar_radialidade(nos, ligacoes_fechadas, fontes_ativas):
    vizinhos = {no: [] for no in nos}
    for origem, destino in ligacoes_fechadas:
        vizinhos[origem].append(destino)
        vizinhos[destino].append(origem)

    alimentacao = {}
    for no in nos:
        if no in alimentacao:
            continue

        componente = set()
        pendentes = [no]
        while pendentes:
            atual = pendentes.pop()
            if atual in componente:
                continue
            componente.add(atual)
            pendentes.extend(vizinhos[atual])

        quantidade_ligacoes = sum(len(vizinhos[membro]) for membro in componente) // 2
        if quantidade_ligacoes != len(componente) - 1:
            raise ValueError("A configuração tem um ciclo nas ligações fechadas.")

        fontes_do_componente = componente.intersection(fontes_ativas)
        if len(fontes_do_componente) > 1:
            raise ValueError("A configuração conecta as duas fontes em paralelo.")
        fonte = next(iter(fontes_do_componente), None)
        alimentacao.update(dict.fromkeys(componente, fonte))

    return alimentacao


# Recebe os nós, os trechos, a posição da NF e o nó de transferência. Valida a sequência de manobras e
# retorna os setores da SE e da fonte alternativa.
def verificar_transferencia(nos, ligacoes, seccionadora, no_transferencia):
    if seccionadora not in ligacoes or no_transferencia not in nos:
        raise ValueError("Informe o trecho orientado da NF e um nó de transferência da rede.")

    fontes = (FONTE_ORIGINAL, FONTE_ALTERNATIVA)
    nos_com_fontes = (*nos, FONTE_ALTERNATIVA)
    verificar_radialidade(nos_com_fontes, ligacoes, fontes)

    # Primeiro abre a NF. A NA junto ao nó de transferência continua aberta.
    ligacoes_seccionadas = tuple(ligacao for ligacao in ligacoes if ligacao != seccionadora)
    seccionado = verificar_radialidade(nos_com_fontes, ligacoes_seccionadas, fontes)

    # Após o isolamento, fecha a NA. A checagem admite as duas fontes ativas
    # para verificar que o fechamento mantém seus setores independentes.
    ligacao_na = (FONTE_ALTERNATIVA, no_transferencia)
    transferido = verificar_radialidade(
        nos_com_fontes, (*ligacoes_seccionadas, ligacao_na), fontes
    )
    setor_original = tuple(no for no in nos if seccionado[no] == FONTE_ORIGINAL)
    setor_alternativo = tuple(no for no in nos if transferido[no] == FONTE_ALTERNATIVA)
    if len(setor_original) + len(setor_alternativo) != len(nos):
        raise ValueError("A transferência não alcança todo o setor isolado pela NF.")
    return setor_original, setor_alternativo


# Recebe a MLE do caso B, os trafos, os trechos, o setor da SE e os tempos TS e TT em horas. Retorna a
# MLE de tempos do caso C.
def montar_mle_caso_c(mle_caso_b, trafos, ligacoes, setor_original, ts_h, tt_h):
    if not all(isfinite(tempo) and tempo >= 0 for tempo in (ts_h, tt_h)):
        raise ValueError("TS e TT devem ser tempos finitos e não negativos.")

    mle_caso_b = np.asarray(mle_caso_b, dtype=float)
    mle_tempos = mle_caso_b.copy()
    trafos_setor_original = np.array([trafo in setor_original for trafo in trafos])
    origens_falhas = (FONTE_ORIGINAL, *(origem for origem, _ in ligacoes))

    for coluna, origem in enumerate(origens_falhas):
        # Uma falha já isolada por fusível conserva a resposta do caso B.
        if np.any(mle_caso_b[:, coluna] == 0):
            continue

        # A falha em 1-2 fica a montante da NF, pois a chave foi colocada
        # junto ao nó 2. O setor que contém a falha fica em reparo.
        if origem in setor_original:
            mle_tempos[~trafos_setor_original, coluna] = tt_h
        else:
            # A falha está no setor do nó de transferência. A NA fica aberta.
            mle_tempos[trafos_setor_original, coluna] = ts_h

    return mle_tempos


# Execução

# Usa os dados do exercício para verificar a manobra e calcular as matrizes, o DIC e o FIC por trafo.
# Imprime os resultados e retorna None.
def main():
    trafos = tuple(TRAFOS_KVA)
    nos = (FONTE_ORIGINAL, *trafos)
    ligacoes = tuple((origem, destino) for origem, destino, _, _ in TRECHOS)
    eventos = (FONTE_ORIGINAL, *(f"{origem}-{destino}" for origem, destino in ligacoes))
    tempos_reparo_h = (TEMPO_REPARO_SE_H, *(tempo for _, _, _, tempo in TRECHOS))
    taxas_falha = np.array([
        TAXA_FALHA_SE,
        *(comprimento * TAXA_FALHA_TRECHO_KM for _, _, comprimento, _ in TRECHOS),
    ])

    alcance = calcular_alcance(montar_adjacencia(nos, TRECHOS))
    mle_b = montar_mle_caso_b(alcance, nos, trafos, ligacoes, tempos_reparo_h, FUSIVEIS)
    setor_original, setor_alternativo = verificar_transferencia(
        nos, ligacoes, SECCIONADORA_NF, NO_TRANSFERENCIA
    )
    mle_tempos = montar_mle_caso_c(mle_b, trafos, ligacoes, setor_original, TS_H, TT_H)
    mle_duracao, mle_frequencia = ponderar_mle(mle_tempos, taxas_falha)

    print(f"Caso C · Restabelecimento automático pelo nó {NO_TRANSFERENCIA}")
    print(f"Tempos provisórios (A verificar): TS = {TS_H:g} h e TT = {TT_H:g} h.")
    print("A MLE mantém os tempos físicos. DIC e FIC contabilizam interrupções acima de 3 min.")
    print(f"Radialidade verificada com a NF {SECCIONADORA_NF[0]}-{SECCIONADORA_NF[1]} "
          f"aberta antes de fechar a NA no nó {NO_TRANSFERENCIA}.")
    print("Setor da fonte original:", ", ".join(map(str, setor_original)))
    print("Setor transferível:", ", ".join(map(str, setor_alternativo)))
    mostrar_matriz("MLE de tempos de interrupção (h)", mle_tempos, trafos, eventos)
    mostrar_matriz("MLE ponderada para DIC (h/ano)", mle_duracao, trafos, eventos)
    mostrar_matriz("MLE ponderada para FIC (interrupções/ano)", mle_frequencia, trafos, eventos)

    print(f"\n{'Trafo':>5} {'DIC (h/ano)':>14} {'FIC (int./ano)':>15}")
    for trafo, dic, fic in zip(trafos, mle_duracao.sum(axis=1), mle_frequencia.sum(axis=1)):
        print(f"{trafo:>5} {dic:>14.4f} {fic:>15.2f}")


if __name__ == "__main__":
    main()

