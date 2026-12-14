"""Diagramas da rede antes e depois de uma falta no estudo de continuidade."""

# Imports
from dataclasses import dataclass

# Imports internos
from grafico_rede import calcular_fluxos
from app_interativo.subestacoes import eh_subestacao, numero_subestacao


# Dados e constantes
CORES_SUBESTACOES = (("#256384", "Azul"), ("#6d4c9f", "Roxo"), ("#a65f1c", "Laranja"), ("#a23b72", "Vinho"))
COR_ALTERNATIVA = "#147868"
COR_SEM_ATENDIMENTO = "#788693"


# Definições
@dataclass(frozen=True)
class EstadoRede:
    ligacoes_fechadas: tuple
    fontes_ativas: tuple
    titulo: str


# Recebe a fonte que alimenta um nó, ou None. Retorna a cor da SE, a cor do ponto externo ou o cinza
# sem atendimento.
def cor_fonte(fonte):
    if fonte is None:
        return COR_SEM_ATENDIMENTO
    if eh_subestacao(fonte):
        return CORES_SUBESTACOES[(numero_subestacao(fonte) - 1) % len(CORES_SUBESTACOES)][0]
    return COR_ALTERNATIVA


# Recebe a rede. Retorna a legenda das cores das fontes para a aba de operação.
def legenda_fontes(rede):
    if len(rede.subestacoes) <= 1:
        partes = ["Azul  SE", "Verde  Fonte alternativa"]
    else:
        partes = [f"{CORES_SUBESTACOES[(numero_subestacao(se) - 1) % len(CORES_SUBESTACOES)][1]}  "
                  f"{rede.rotulo(se)}" for se in rede.subestacoes]
        partes.append("Verde  Ponto externo")
    return "     ".join((*partes, "Cinza  Sem atendimento"))


# Recebe a rede, os resultados de continuidade e o evento de falha. Retorna os estados normal e após a
# falha, com as ligações fechadas e fontes ativas.
def estados_da_falta(rede, resultados, falha):
    normal = tuple(trecho for trecho in rede.trechos
                   if trecho in rede.ligacoes or (
                       trecho[1] in rede.externos and rede.tipos.get(trecho) != "NA"
                   ))
    todas = rede.subestacoes
    estado_normal = EstadoRede(normal, todas, "Operação normal")

    subestacao = rede.subestacao_do_evento(falha)
    sem_subestacao = tuple(se for se in todas if se != subestacao)
    disponiveis = tuple(trecho for trecho in normal if trecho != falha)
    fusivel = rede.fusiveis_isolantes.get(falha)
    if fusivel is not None:
        fechadas = tuple(trecho for trecho in disponiveis if trecho != fusivel)
        return estado_normal, EstadoRede(fechadas, todas, f"FU atuou em {rede.rotulo(fusivel)}")

    resultado = resultados.get("C")
    manobra = resultado.manobras.get(falha) if resultado else None
    if manobra:
        nf, na = manobra.nf, manobra.na
        fechadas = tuple(trecho for trecho in disponiveis if trecho != nf)
        if manobra.fechar_na:
            externo = tuple(no for no in na if no in rede.externos)
            if externo:
                titulo = f"NF aberta em {rede.rotulo(nf)} e transferência pelo nó {rede.nomes[na[0]]}"
            else:
                titulo = f"NF aberta em {rede.rotulo(nf)} e transferência pela NA {rede.rotulo(na)}"
            return estado_normal, EstadoRede((*fechadas, na), (*sem_subestacao, *externo), titulo)
        return estado_normal, EstadoRede(
            fechadas, todas,
            f"NF aberta em {rede.rotulo(nf)} e retorno do setor da {rede.rotulo(subestacao)}"
        )

    return estado_normal, EstadoRede(
        disponiveis, sem_subestacao, f"Saída da {rede.rotulo(subestacao)} aberta durante o reparo"
    )


# Saídas

# Recebe o eixo, a rede, o estado operacional e a falha opcional. Desenha os dispositivos, os nós, os
# fluxos e a falha no eixo e retorna None.
def desenhar_estado(ax, rede, estado, falha=None):
    alimentacao, fluxos = calcular_fluxos(
        tuple(rede.nomes), estado.ligacoes_fechadas, estado.fontes_ativas
    )
    for trecho in rede.trechos:
        origem, destino = trecho
        inicio, fim = rede.posicoes[origem], rede.posicoes[destino]
        if inicio == fim:
            continue
        inverso = (destino, origem) in fluxos
        energizado = inverso or trecho in fluxos
        cor = cor_fonte(alimentacao[origem]) if energizado else COR_SEM_ATENDIMENTO
        ax.annotate("", xy=inicio if inverso else fim, xytext=fim if inverso else inicio,
                    arrowprops=dict(arrowstyle="-|>" if energizado else "-", color=cor,
                                    linestyle="-" if energizado else "--", linewidth=1.4,
                                    shrinkA=10, shrinkB=10, mutation_scale=11))
        meio = ((inicio[0] + fim[0]) / 2, (inicio[1] + fim[1]) / 2)
        tipo = rede.tipos.get(trecho)
        if tipo:
            fechado = trecho in estado.ligacoes_fechadas
            ax.annotate(tipo, meio, ha="center", va="center", fontsize=7, color=cor,
                        bbox=dict(boxstyle="round,pad=0.20", fc="white", ec=cor,
                                  linestyle="-" if fechado else "--"), zorder=4)
        km = rede.comprimentos.get(trecho)
        if km is not None:
            dx, dy = fim[0] - inicio[0], fim[1] - inicio[1]
            if abs(dy) > abs(dx) * 1.3:
                deslocamento, alinhamento, vertical = (12, 0), "left", "center"
            else:
                deslocamento = (0, -9 if dy < 0 else 9)
                alinhamento, vertical = "center", "top" if dy < 0 else "bottom"
            ax.annotate(f"{km:g} km".replace(".", ","), meio, xytext=deslocamento,
                        textcoords="offset points", ha=alinhamento, va=vertical,
                        fontsize=7.5, color="#526576")
        if trecho == falha:
            x = inicio[0] + 0.30 * (fim[0] - inicio[0])
            y = inicio[1] + 0.30 * (fim[1] - inicio[1])
            ax.scatter(x, y, marker="X", s=56, color="#bb2934", edgecolors="white", zorder=6)

    for no, (x, y) in rede.posicoes.items():
        externo = no in rede.externos
        subestacao = eh_subestacao(no)
        cor = cor_fonte(alimentacao[no])
        ax.scatter(x, y, s=160 if externo else 320, marker="D" if externo else "o",
                   edgecolors=cor, color=cor if subestacao or externo else "white", zorder=5)
        nome = rede.nomes[no]
        central = nome if subestacao else str(no)
        if not externo:
            ax.text(x, y, central, ha="center", va="center", fontsize=8, weight="bold",
                    color="white" if subestacao else cor, zorder=6)
        potencia = rede.potencias.get(no)
        detalhe = nome if externo or central != nome else ""
        if potencia is not None:
            kva = f"{potencia:g} kVA".replace(".", ",")
            detalhe = f"{detalhe}  {kva}".strip()
        if detalhe:
            vizinhos = [
                rede.posicoes[b if a == no else a] for a, b in rede.trechos if no in (a, b)
            ]
            trecho_abaixo = any(vy < y and abs(vx - x) < (y - vy) * .35 for vx, vy in vizinhos)
            ax.annotate(detalhe, (x, y), xytext=(0, 11 if trecho_abaixo else -12),
                        textcoords="offset points", ha="center",
                        va="bottom" if trecho_abaixo else "top", fontsize=7.5, color="#526576")
        if no == falha:
            ax.annotate("×", (x, y), xytext=(0, 10), textcoords="offset points",
                        ha="center", color="#bb2934", weight="bold", fontsize=14)

    ax.set_title(estado.titulo, loc="left", fontsize=10, weight="bold", color="#193147", pad=7)
    ax.margins(x=0.12, y=0.30)
    ax.set_axis_off()

