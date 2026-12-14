"""Parâmetros e resultados de continuidade para a rede desenhada no editor."""

# Imports
from dataclasses import dataclass, field
from itertools import product
from math import fsum, isfinite
import tkinter as tk
from tkinter import ttk

import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# Imports internos
from grafico_indices import desenhar_grafico_indices
from app_interativo.operacao import desenhar_estado, estados_da_falta, legenda_fontes
from app_interativo.subestacoes import eh_subestacao
from app_interativo.tema import FUNDO, PAPEL

from mle_caso_a import calcular_alcance, montar_adjacencia, ponderar_mle
from mle_caso_c import verificar_radialidade


# Dados e constantes
CENARIOS = {
    "Rede base": "A",
    "Proteção com fusíveis": "B",
    "Restabelecimento automático": "C",
}


# Definições

# Recebe um valor numérico. Retorna sua representação textual com vírgula decimal para a interface.
def decimal(valor):
    return f"{valor:.10g}".replace(".", ",")


@dataclass
class ParametrosContinuidade:
    """Guarda as entradas da análise enquanto o editor está aberto."""

    eventos: dict = field(default_factory=dict)
    ts: str = ""
    tt: str = ""
    nf: tuple | None = None
    na: tuple | None = None
    nota_inicial: str = ""
    automatico: bool = False


@dataclass(frozen=True)
class ManobraRestabelecimento:
    """Registra o par, a ação da NA e o número de trafos que voltam antes do reparo."""

    nf: tuple
    na: tuple
    fechar_na: bool
    quantidade_trafos: int


@dataclass(frozen=True)
class ResultadoContinuidade:
    mle: np.ndarray
    dic: np.ndarray
    fic: np.ndarray
    manobras: dict = field(default_factory=dict)


# Recebe o texto do campo, seu rótulo e um indicador de valor estritamente positivo. Retorna o número
# validado, aceitando ponto ou vírgula decimal.
def ler_numero(texto, rotulo, positivo=False):
    try:
        valor = float(texto.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"Preencha {rotulo} com um número.") from None
    if not isfinite(valor) or valor < 0 or (positivo and valor == 0):
        faixa = "maior que zero" if positivo else "maior ou igual a zero"
        raise ValueError(f"{rotulo} deve ser um valor finito {faixa}.")
    return valor


class RedeContinuidade:
    """Usa a configuração normal do editor para montar as MLEs dos três casos.

    Cada SE alimenta o próprio conjunto de trafos e tem o próprio disjuntor. Uma falha numa SE ou num
    trecho só interrompe os trafos dessa SE. A NA de restabelecimento pode ligar o setor isolado a um
    ponto externo, a um trafo de outro alimentador ou diretamente a outra SE.
    """

    # Recebe a topologia e, opcionalmente, as posições, comprimentos e potências. Prepara os eventos e
    # as opções de proteção e manobra da rede.
    def __init__(self, nomes, externos, trechos, dispositivos, *,
                 posicoes=None, comprimentos=None, potencias=None):
        self.nomes = nomes
        self.externos = frozenset(externos)
        self.trechos = tuple(trechos)
        self.posicoes = posicoes or {}
        self.comprimentos = comprimentos or {}
        self.potencias = potencias or {}
        self.nos = tuple(no for no in nomes if no not in externos)
        self.subestacoes = tuple(no for no in self.nos if eh_subestacao(no))
        self.trafos = tuple(no for no in self.nos if not eh_subestacao(no))
        tipos = {trecho: dados[0] for trecho, dados in dispositivos.items()}
        self.tipos = tipos
        self.ligacoes = tuple(
            trecho for trecho in trechos
            if trecho[0] not in externos and trecho[1] not in externos and tipos.get(trecho) != "NA"
        )
        self.eventos = (*self.subestacoes, *self.ligacoes)
        self.fusiveis = tuple(trecho for trecho in self.ligacoes if tipos.get(trecho) == "FU")
        self.seccionadoras = tuple(trecho for trecho in self.ligacoes if tipos.get(trecho) == "NF")
        # A NA pode levar a um ponto externo, a outro alimentador da rede ou a outra SE.
        self.transferencias = tuple(trecho for trecho in trechos if tipos.get(trecho) == "NA")
        self.subestacao_de = {}
        self.fusiveis_isolantes = {}

    # Recebe um nó ou um trecho orientado. Retorna o nome exibido na tabela ou no seletor.
    def rotulo(self, evento):
        if isinstance(evento, tuple):
            return " → ".join(self.nomes[no] for no in evento)
        return self.nomes.get(evento, str(evento))

    # Recebe uma SE ou um trecho com falha. Retorna a SE cujo disjuntor atua para essa falha.
    def subestacao_do_evento(self, evento):
        return self.subestacao_de[evento[1] if isinstance(evento, tuple) else evento]

    # Recebe os parâmetros de falha e manobra. Retorna os resultados por caso e o motivo de
    # indisponibilidade de C, quando houver.
    def calcular(self, parametros):
        if not self.subestacoes or not self.trafos:
            raise ValueError("Adicione pelo menos uma SE e um transformador na área estudada.")
        trechos = [(origem, destino, None, None) for origem, destino in self.ligacoes]
        alcance = calcular_alcance(montar_adjacencia(self.nos, trechos))
        indice = {no: i for i, no in enumerate(self.nos)}
        entradas = [destino for _, destino in self.ligacoes]
        linhas_se = alcance[[indice[se] for se in self.subestacoes]]
        if (len(entradas) != len(self.trafos) or set(entradas) != set(self.trafos)
                or not (linhas_se.sum(axis=0) == 1).all()):
            raise ValueError("Conecte cada trafo a uma SE na configuração normal, com uma entrada por nó.")
        # Cada nó pertence à única SE que o alcança pela matriz R.
        self.subestacao_de = {no: self.subestacoes[int(np.argmax(linhas_se[:, i]))]
                              for i, no in enumerate(self.nos)}

        taxas, reparos = [], []
        for evento in self.eventos:
            taxa, reparo = parametros.eventos.get(evento, ("", ""))
            rotulo = self.rotulo(evento)
            taxas.append(ler_numero(taxa, f"a taxa de falha de {rotulo}"))
            reparos.append(ler_numero(reparo, f"o TR de {rotulo}", positivo=True))

        mle_a = self.montar_a(alcance, indice, reparos)
        mle_b = self.montar_b(alcance, indice, mle_a)
        mles = {"A": mle_a, "B": mle_b}
        motivo_c = ""
        manobras = {}
        try:
            mles["C"], manobras = self.montar_c(mle_b, parametros)
        except ValueError as erro:
            motivo_c = str(erro)

        resultados = {}
        for caso, mle in mles.items():
            duracao, frequencia = ponderar_mle(mle, np.asarray(taxas))
            resultados[caso] = ResultadoContinuidade(
                mle, duracao.sum(axis=1), frequencia.sum(axis=1), manobras if caso == "C" else {}
            )
        return resultados, motivo_c

    # Recebe R, o índice dos nós e os tempos de reparo por evento. Retorna a MLE do caso A: a falha
    # abre o disjuntor da SE correspondente e todos os trafos dela aguardam o reparo.
    def montar_a(self, alcance, indice, reparos):
        indices_trafos = [indice[trafo] for trafo in self.trafos]
        mle = np.zeros((len(self.trafos), len(self.eventos)))
        for coluna, (evento, reparo) in enumerate(zip(self.eventos, reparos)):
            mle[:, coluna] = alcance[indice[self.subestacao_do_evento(evento)], indices_trafos] * reparo
        return mle

    # Recebe R, o índice dos nós e a MLE do caso A. Retorna a MLE do caso B, em que o fusível mais
    # próximo a montante da falha deixa fora só os trafos a jusante dele. Registra os fusíveis que
    # isolam a falha do restante do alimentador.
    def montar_b(self, alcance, indice, mle_a):
        indices_trafos = [indice[trafo] for trafo in self.trafos]
        # A coluna de cada nó em R indica os nós a montante, incluindo ele próprio.
        profundidades = alcance.sum(axis=0)
        mle = mle_a.copy()
        self.fusiveis_isolantes = {}
        for coluna, evento in enumerate(self.eventos):
            if not isinstance(evento, tuple):
                continue
            falha = indice[evento[1]]
            candidatos = [fusivel for fusivel in self.fusiveis if alcance[indice[fusivel[1]], falha]]
            if not candidatos:
                continue
            fusivel = max(candidatos, key=lambda trecho: profundidades[indice[trecho[1]]])
            mle[:, coluna] *= alcance[indice[fusivel[1]], indices_trafos]
            if np.any(mle[self.trafos_da_subestacao(self.subestacao_do_evento(evento)), coluna] == 0):
                self.fusiveis_isolantes[evento] = fusivel
        return mle

    # Recebe uma SE. Retorna a máscara dos trafos que ela alimenta na configuração normal.
    def trafos_da_subestacao(self, subestacao):
        return np.array([self.subestacao_de[trafo] == subestacao for trafo in self.trafos])

    # Recebe a NF e a NA de um par. Retorna a SE da NF e o setor que continua ligado a ela após a
    # abertura da NF. Lança ValueError se a NA não atender o setor isolado sem paralelo nem ciclo.
    def verificar_par(self, nf, na):
        subestacao = self.subestacao_de[nf[1]]
        abertas = tuple(trecho for trecho in self.ligacoes if trecho != nf)
        fontes = (subestacao,)
        seccionado = verificar_radialidade(self.nos, abertas, fontes)
        setor_original = {no for no in self.nos if seccionado[no] == subestacao}
        setor_isolado = {no for no in self.nos
                         if self.subestacao_de[no] == subestacao and no not in setor_original}

        # Com o disjuntor da SE aberto pela falha, a NA fecha e só as demais fontes ficam ativas.
        outras_fontes = (*(se for se in self.subestacoes if se != subestacao), *self.externos)
        todos = (*self.nos, *self.externos)
        transferido = verificar_radialidade(todos, (*abertas, na), outras_fontes)
        if (any(transferido[no] is None for no in setor_isolado)
                or any(transferido[no] is not None for no in setor_original)):
            raise ValueError(f"A NA {self.rotulo(na)} não atende o setor isolado pela NF {self.rotulo(nf)}.")
        return subestacao, setor_original

    # Recebe a MLE do caso B e os parâmetros de manobra. Retorna a MLE de C e o par aplicado em cada
    # falha com restabelecimento. No automático, prioriza mais trafos e depois a menor soma de tempos.
    def montar_c(self, mle_b, parametros):
        if not self.seccionadoras or not self.transferencias:
            raise ValueError("Instale uma NF interna e uma NA ligada a um ponto externo, a outro alimentador "
                             "ou a outra SE para calcular o restabelecimento automático.")
        if parametros.automatico:
            pares = product(self.seccionadoras, self.transferencias)
        else:
            if parametros.nf not in self.seccionadoras or parametros.na not in self.transferencias:
                raise ValueError("Selecione a NF de seccionamento e a NA da fonte alternativa.")
            pares = ((parametros.nf, parametros.na),)
        ts = ler_numero(parametros.ts, "o tempo TS")
        tt = ler_numero(parametros.tt, "o tempo TT")
        mle_c = mle_b.copy()
        manobras = {}
        melhores = [(0, 0.0)] * len(self.eventos)
        par_valido = False
        for nf, na in pares:
            try:
                subestacao, setor_original = self.verificar_par(nf, na)
            except ValueError:
                if not parametros.automatico:
                    raise
                continue
            par_valido = True
            trafos_se = self.trafos_da_subestacao(subestacao)
            no_setor_original = np.array([trafo in setor_original for trafo in self.trafos])
            for coluna, falha in enumerate(self.eventos):
                # O par só manobra falhas da mesma SE. Falha isolada por fusível mantém o caso B.
                if self.subestacao_do_evento(falha) != subestacao or falha in self.fusiveis_isolantes:
                    continue
                tempos = mle_b[:, coluna].copy()
                origem = falha[0] if isinstance(falha, tuple) else falha
                if origem in setor_original:
                    # A falha fica do lado da SE: o setor isolado passa para a fonte alternativa.
                    tempos[trafos_se & ~no_setor_original] = tt
                else:
                    # A falha fica no setor isolado: a SE religa o próprio setor após o seccionamento.
                    tempos[trafos_se & no_setor_original] = ts
                # Se o reparo terminar primeiro, o trafo volta pelo trajeto normal.
                np.minimum(tempos, mle_b[:, coluna], out=tempos)
                quantidade = int(np.count_nonzero(tempos < mle_b[:, coluna]))
                if not quantidade:
                    continue
                criterio = (quantidade, -fsum(tempos))
                if criterio > melhores[coluna]:
                    melhores[coluna] = criterio
                    mle_c[:, coluna] = tempos
                    manobras[falha] = ManobraRestabelecimento(nf, na, origem in setor_original, quantidade)
        if not par_valido:
            raise ValueError("Nenhum par de NF e NA mantém a radialidade e atende o setor isolado.")
        return mle_c, manobras


class TelaContinuidade:
    """Mostra a configuração editável, as MLEs e os índices por transformador."""

    # Recebe a janela pai, a rede e os parâmetros da sessão. Monta a tela e calcula os resultados quando
    # os eventos já têm dados de entrada.
    def __init__(self, pai, rede, parametros):
        self.rede = rede
        self.parametros = parametros
        self.resultados = {}
        self.motivo_c = ""
        self.campos_eventos = {}

        self.janela = tk.Toplevel(pai)
        self.janela.title("Análise de continuidade")
        self.janela.geometry("1240x720")
        self.janela.minsize(1160, 680)
        self.janela.configure(background=FUNDO)
        self.janela.transient(pai)
        self.janela.protocol("WM_DELETE_WINDOW", self.fechar)
        self.janela.bind("<Escape>", lambda _: self.fechar())

        self.status = tk.StringVar(master=self.janela)
        self.descricao = tk.StringVar(master=self.janela)
        self.cenario = tk.StringVar(master=self.janela, value=next(iter(CENARIOS)))
        self.ts = tk.StringVar(master=self.janela, value=parametros.ts)
        self.tt = tk.StringVar(master=self.janela, value=parametros.tt)
        self.nf = tk.StringVar(master=self.janela)
        self.na = tk.StringVar(master=self.janela)
        self.automatico = tk.BooleanVar(master=self.janela, value=parametros.automatico)
        self.opcoes_nf = {rede.rotulo(trecho): trecho for trecho in rede.seccionadoras}
        self.opcoes_na = {rede.rotulo(trecho): trecho for trecho in rede.transferencias}
        if parametros.nf in rede.seccionadoras:
            self.nf.set(rede.rotulo(parametros.nf))
        elif len(self.opcoes_nf) == 1:
            self.nf.set(next(iter(self.opcoes_nf)))
        if parametros.na in rede.transferencias:
            self.na.set(rede.rotulo(parametros.na))

        layout = ttk.Frame(self.janela, padding=20)
        layout.pack(fill="both", expand=True)
        self.cabecalho = ttk.Frame(layout)
        self.cabecalho.pack(fill="x")
        ttk.Label(self.cabecalho, text="Análise de continuidade", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(self.cabecalho, text=parametros.nota_inicial or "As análises usam a posição normal dos dispositivos.",
                  style="Status.TLabel").pack(anchor="w", pady=(2, 12))

        paineis = ttk.Frame(layout)
        paineis.pack(fill="both", expand=True)
        paineis.rowconfigure(0, weight=1)
        paineis.columnconfigure(0, minsize=352)
        paineis.columnconfigure(1, minsize=740, weight=1)
        entradas = ttk.Frame(paineis, padding=12, style="Painel.TFrame")
        resultados = ttk.Frame(paineis)
        entradas.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        resultados.grid(row=0, column=1, sticky="nsew")
        self.montar_entradas(entradas)
        self.montar_resultados(resultados)

        rodape = ttk.Frame(layout)
        rodape.pack(side="bottom", fill="x", pady=(10, 0), before=paineis)
        ttk.Button(rodape, text="Voltar ao desenho", command=self.fechar).pack(side="right")
        ttk.Label(rodape, textvariable=self.status, style="Status.TLabel",
                  wraplength=780).pack(side="left", fill="x")
        self.status.set("Preencha os parâmetros de falha e clique em Calcular.")
        variaveis = (self.ts, self.tt, self.nf, self.na, self.automatico,
                     *(var for par in self.campos_eventos.values() for var in par))
        for variavel in variaveis:
            variavel.trace_add("write", self.marcar_edicao)

        self.janela.grab_set()
        if all(var.get() for par in self.campos_eventos.values() for var in par):
            self.calcular()

    # Entrada de dados

    # Recebe o painel de entrada. Monta o formulário de taxas, reparos e manobras e retorna None.
    def montar_entradas(self, painel):
        ttk.Label(painel, text="Eventos de falha", style="SecaoPainel.TLabel").pack(anchor="w")
        area = ttk.Frame(painel, style="Painel.TFrame")
        area.pack(fill="both", expand=True, pady=(6, 10))
        canvas = tk.Canvas(area, width=304, height=224, background=PAPEL, highlightthickness=0)
        barra = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        campos = ttk.Frame(canvas, style="Painel.TFrame")
        item = canvas.create_window(0, 0, anchor="nw", window=campos)
        campos.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda evento: canvas.itemconfigure(item, width=evento.width))

        campos.columnconfigure(0, weight=1)
        for coluna, rotulo in enumerate(("Evento", "Taxa (falhas/ano)", "TR (h)")):
            ttk.Label(campos, text=rotulo, style="PainelSub.TLabel").grid(
                row=0, column=coluna, sticky="w", padx=(0, 6), pady=2)
        for linha, evento in enumerate(self.rede.eventos, start=1):
            valor_taxa, valor_tr = self.parametros.eventos.get(evento, ("", ""))
            taxa = tk.StringVar(master=self.janela, value=valor_taxa)
            tr = tk.StringVar(master=self.janela, value=valor_tr)
            self.campos_eventos[evento] = (taxa, tr)
            ttk.Label(campos, text=self.rede.rotulo(evento), wraplength=125, style="Painel.TLabel").grid(
                row=linha, column=0, sticky="w", pady=1)
            ttk.Entry(campos, width=10, textvariable=taxa, justify="right").grid(
                row=linha, column=1, sticky="w", padx=(0, 6), pady=1)
            ttk.Entry(campos, width=6, textvariable=tr, justify="right").grid(
                row=linha, column=2, sticky="w", padx=(0, 6), pady=1)

        ttk.Separator(painel).pack(fill="x", pady=(0, 8))
        ttk.Label(painel, text="Manobras de restabelecimento", style="SecaoPainel.TLabel").pack(anchor="w")
        manobras = ttk.Frame(painel, style="Painel.TFrame")
        manobras.pack(fill="x", pady=(6, 0))
        manobras.columnconfigure(1, weight=1)
        for coluna, (rotulo, variavel) in enumerate((
            ("TS (h)  Seccionamento", self.ts), ("TT (h)  Transferência", self.tt),
        )):
            ttk.Label(manobras, text=rotulo, style="PainelSub.TLabel").grid(row=0, column=coluna, sticky="w", padx=(0, 5))
            ttk.Entry(manobras, textvariable=variavel, width=10, justify="right").grid(
                row=1, column=coluna, sticky="w", pady=(2, 5))
        ttk.Checkbutton(manobras, text="Escolher par automaticamente por falha",
                        variable=self.automatico, command=self.ajustar_selecao_manual,
                        style="Painel.TCheckbutton").grid(row=2, column=0, columnspan=2, sticky="w", pady=(2, 4))
        self.seletores_chaves = []
        for linha, (rotulo, variavel, opcoes) in enumerate((
            ("NF de seccionamento", self.nf, self.opcoes_nf),
            ("NA da fonte alternativa", self.na, self.opcoes_na),
        ), start=3):
            ttk.Label(manobras, text=rotulo, style="PainelSub.TLabel").grid(row=linha, column=0, sticky="w", pady=2)
            seletor = ttk.Combobox(manobras, textvariable=variavel, values=tuple(opcoes), width=16)
            seletor.grid(row=linha, column=1, sticky="ew", pady=2)
            self.seletores_chaves.append(seletor)
        self.ajustar_selecao_manual()
        ttk.Label(manobras, text="A fonte alternativa deve suprir o setor transferido.",
                  style="PainelSub.TLabel", wraplength=280).grid(
                      row=5, column=0, columnspan=2, sticky="w", pady=(5, 0))
        ttk.Button(painel, text="Calcular", command=self.calcular, style="Acao.TButton").pack(
            side="bottom", fill="x", pady=(8, 0), before=area)

    # Consulta o modo escolhido e atualiza o estado dos seletores de NF e NA. Retorna None.
    def ajustar_selecao_manual(self):
        estado = "disabled" if self.automatico.get() else "readonly"
        for seletor in self.seletores_chaves:
            seletor.configure(state=estado)

    # Saídas

    # Recebe o painel de resultados. Monta o seletor no cabeçalho e cria as abas de tabelas e gráficos.
    # Retorna None.
    def montar_resultados(self, painel):
        self.barra_caso = ttk.Frame(self.cabecalho)
        self.barra_caso.columnconfigure(2, minsize=297)
        ttk.Label(self.barra_caso, text="Cenário", style="Secao.TLabel").grid(
            row=0, column=0, padx=(0, 8), sticky="w"
        )
        self.seletor_caso = ttk.Combobox(self.barra_caso, textvariable=self.cenario, values=tuple(CENARIOS),
                                        state="readonly", width=31)
        self.seletor_caso.grid(row=0, column=1, sticky="w")
        self.seletor_caso.bind("<<ComboboxSelected>>", lambda _: self.mostrar_resultados())
        ttk.Label(self.barra_caso, textvariable=self.descricao, style="Status.TLabel",
                  wraplength=285).grid(row=0, column=2, sticky="w", padx=(12, 0))
        abas = ttk.Notebook(painel)
        self.abas_resultados = abas
        abas.pack(fill="both", expand=True)

        rotulos_mle = ("Trafo", *(self.rede.rotulo(evento) for evento in self.rede.eventos))
        self.tabela_mle = self.adicionar_tabela(abas, "MLE de tempos (h)", rotulos_mle)
        self.tabela_indices = self.adicionar_tabela(
            abas, "DIC e FIC", ("Trafo", "DIC (h/ano)", "FIC (interrupções/ano)")
        )
        self.montar_comparativo(abas)
        self.montar_operacao(abas)
        abas.bind("<<NotebookTabChanged>>", self.ajustar_seletor_caso)
        ttk.Label(painel, text="DIC e FIC contabilizam interrupções acima de 3 minutos.",
                  style="Status.TLabel", wraplength=525).pack(anchor="w", pady=(6, 0))

    # Recebe opcionalmente o evento de troca de aba. Mostra o seletor nas tabelas e o oculta nas abas de
    # gráficos. Retorna None.
    def ajustar_seletor_caso(self, _=None):
        abas = self.abas_resultados
        selecionada = abas.select()
        usa_caso = selecionada in (str(self.tabela_mle.master), str(self.tabela_indices.master))
        self.seletor_caso.configure(state="readonly" if usa_caso else "disabled")
        if usa_caso:
            # O seletor não altera a altura do cabeçalho nem a posição das abas.
            self.barra_caso.place(relx=1, y=4, anchor="ne")
        else:
            self.barra_caso.place_forget()

    # Recebe o conjunto de abas. Cria a aba do comparativo de DIC e FIC com rolagem e retorna None.
    def montar_comparativo(self, abas):
        self.aba_comparativo = ttk.Frame(abas)
        abas.add(self.aba_comparativo, text="Comparativo")
        painel = self.aba_comparativo
        self.aviso_comparativo = tk.StringVar(master=self.janela)
        ttk.Label(painel, textvariable=self.aviso_comparativo, style="Status.TLabel",
                  wraplength=430).pack(fill="x", padx=8, pady=(3, 0))

        self.area_grafico = tk.Canvas(painel, width=1, height=1, background="white", highlightthickness=0)
        barra = ttk.Scrollbar(painel, orient="horizontal", command=self.area_grafico.xview)
        self.area_grafico.configure(xscrollcommand=barra.set)
        barra.pack(side="bottom", fill="x")
        self.area_grafico.pack(fill="both", expand=True)

        self.figura_indices = Figure(figsize=(5.5, 3.3), facecolor="white")
        self.canvas_indices = FigureCanvasTkAgg(self.figura_indices, master=self.area_grafico)
        self.janela_grafico = self.area_grafico.create_window(
            0, 0, anchor="nw", window=self.canvas_indices.get_tk_widget()
        )
        self.area_grafico.bind("<Configure>", self.redimensionar_comparativo)
        self.mostrar_comparativo()

    # Recebe o evento com as novas dimensões. Ajusta a área e a região de rolagem do gráfico e retorna
    # None.
    def redimensionar_comparativo(self, evento):
        largura = max(evento.width, 95 * len(self.rede.trafos) + 65)
        self.area_grafico.itemconfigure(self.janela_grafico, width=largura, height=evento.height)
        self.area_grafico.configure(scrollregion=(0, 0, largura, evento.height))

    # Usa os índices calculados e os nomes dos trafos. Atualiza o gráfico e o aviso de indisponibilidade
    # de C e retorna None.
    def mostrar_comparativo(self):
        indices = {caso: (resultado.dic, resultado.fic) for caso, resultado in self.resultados.items()}
        rotulos = [
            f"Trafo {trafo}" if self.rede.nomes[trafo] == str(trafo) else self.rede.nomes[trafo]
            for trafo in self.rede.trafos
        ]
        desenhar_grafico_indices(self.figura_indices, rotulos, indices, compacto=True)
        self.aviso_comparativo.set(f"Restabelecimento indisponível. {self.motivo_c}" if self.motivo_c else "")
        self.canvas_indices.draw_idle()

    # Recebe o conjunto de abas. Cria o seletor de falha, o resumo da manobra e o painel dos diagramas.
    # Retorna None.
    def montar_operacao(self, abas):
        self.aba_operacao = ttk.Frame(abas, padding=(14, 10), style="Painel.TFrame")
        abas.add(self.aba_operacao, text="Operação da rede")
        controles = ttk.Frame(self.aba_operacao, style="Painel.TFrame")
        controles.pack(fill="x", pady=(0, 4))
        ttk.Label(controles, text="Falha exibida", style="SecaoPainel.TLabel").pack(
            side="left", padx=(0, 10))
        self.falhas = {self.rede.rotulo(evento): evento for evento in self.rede.eventos}
        inicial = self.parametros.nf if self.parametros.nf in self.rede.eventos else next(
            iter(self.rede.eventos), None)
        self.falha = tk.StringVar(master=self.janela,
                                  value="" if inicial is None else self.rede.rotulo(inicial))
        seletor = ttk.Combobox(controles, values=tuple(self.falhas), textvariable=self.falha,
                              state="readonly", width=24)
        seletor.pack(side="left")
        seletor.bind("<<ComboboxSelected>>", lambda _: self.mostrar_operacao())

        self.resumo_manobra = tk.StringVar(master=self.janela)
        ttk.Label(self.aba_operacao, textvariable=self.resumo_manobra, wraplength=670,
                  style="PainelSub.TLabel").pack(anchor="w", pady=(0, 5))
        ttk.Label(self.aba_operacao, text=legenda_fontes(self.rede),
                  style="PainelSub.TLabel").pack(side="bottom", anchor="w")
        ttk.Label(self.aba_operacao, text="FU  Fusível     NF / NA  Chaves     ×  Falta",
                  style="PainelSub.TLabel").pack(side="bottom", anchor="w")
        self.figura_operacao = Figure(figsize=(5.6, 3.5), facecolor="white")
        self.canvas_operacao = FigureCanvasTkAgg(self.figura_operacao, master=self.aba_operacao)
        self.canvas_operacao.get_tk_widget().pack(fill="both", expand=True, pady=4)
        self.mostrar_operacao()

    # Usa a falha exibida e os resultados calculados. Redesenha os estados normal e após a falta e
    # atualiza o resumo. Retorna None.
    def mostrar_operacao(self):
        fig = self.figura_operacao
        fig.clear()
        self.resumo_manobra.set("")
        if not self.resultados or not self.rede.posicoes:
            fig.text(.5, .5, "Clique em Calcular para visualizar a rede.",
                     ha="center", va="center", fontsize=10, color="#526576")
        else:
            falha = self.falhas[self.falha.get()]
            resultado = self.resultados.get("C")
            manobra = resultado.manobras.get(falha) if resultado else None
            if manobra:
                nf = self.rede.rotulo(manobra.nf)
                na = self.rede.rotulo(manobra.na)
                acao_na = "fecha" if manobra.fechar_na else "permanece aberta"
                total = manobra.quantidade_trafos
                self.resumo_manobra.set(f"NF {nf} abre  ·  NA {na} {acao_na}  ·  "
                                        f"Trafos restabelecidos antes do reparo: {total}")
            elif resultado:
                self.resumo_manobra.set("Sem manobra de restabelecimento adicional para esta falha.")
            else:
                self.resumo_manobra.set(self.motivo_c)
            normal, apos = estados_da_falta(self.rede, self.resultados, falha)
            eixos = fig.subplots(2, 1)
            fig.subplots_adjust(left=.045, right=.97, top=.91, bottom=.075, hspace=.38)
            desenhar_estado(eixos[0], self.rede, normal)
            desenhar_estado(eixos[1], self.rede, apos, falha)
        self.canvas_operacao.draw_idle()

    # Recebe o conjunto de abas, o título e os rótulos das colunas. Cria a aba e retorna a tabela vazia
    # pronta para preencher.
    def adicionar_tabela(self, abas, titulo, colunas):
        painel = ttk.Frame(abas)
        abas.add(painel, text=titulo)
        ids = tuple(f"c{i}" for i in range(len(colunas)))
        tabela = ttk.Treeview(painel, columns=ids, show="headings")
        tabela.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(painel, orient="vertical", command=tabela.yview)
        horizontal = ttk.Scrollbar(painel, orient="horizontal", command=tabela.xview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        tabela.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        painel.rowconfigure(0, weight=1)
        painel.columnconfigure(0, weight=1)
        for i, (coluna, texto) in enumerate(zip(ids, colunas)):
            tabela.heading(coluna, text=texto)
            tabela.column(coluna, width=max(75, 8 * len(texto) + 15), stretch=False,
                          anchor="e" if i else "w")
        tabela.tag_configure("alternada", background="#eef5fa")
        return tabela

    # Atualização dos resultados

    # Recebe os argumentos do rastreamento de um campo. Avisa que é preciso recalcular para atualizar os
    # resultados e retorna None.
    def marcar_edicao(self, *_):
        self.status.set("Parâmetros editados. Clique em Calcular para atualizar.")

    # Lê os valores do formulário e os guarda nos parâmetros compartilhados com o editor. Retorna None.
    def guardar_parametros(self):
        self.parametros.eventos.update({
            evento: (taxa.get(), tr.get()) for evento, (taxa, tr) in self.campos_eventos.items()
        })
        self.parametros.ts, self.parametros.tt = self.ts.get(), self.tt.get()
        self.parametros.nf = self.opcoes_nf.get(self.nf.get())
        self.parametros.na = self.opcoes_na.get(self.na.get())
        self.parametros.automatico = self.automatico.get()

    # Usa os valores atuais do formulário. Recalcula os cenários e atualiza tabelas, gráficos e
    # mensagens. Retorna None.
    def calcular(self):
        self.guardar_parametros()
        try:
            self.resultados, self.motivo_c = self.rede.calcular(self.parametros)
        except ValueError as erro:
            self.resultados = {}
            self.motivo_c = ""
            self.status.set(str(erro))
        else:
            self.status.set("Resultados atualizados." if not self.motivo_c
                            else "Rede base e proteção calculadas. Selecione Restabelecimento automático para ver o que falta.")
        self.mostrar_resultados()
        self.mostrar_comparativo()
        self.mostrar_operacao()

    # Usa o cenário selecionado e seus resultados. Preenche a MLE e a tabela de DIC e FIC e retorna
    # None.
    def mostrar_resultados(self):
        for tabela in (self.tabela_mle, self.tabela_indices):
            tabela.delete(*tabela.get_children())
        caso = CENARIOS[self.cenario.get()]
        resultado = self.resultados.get(caso)
        if resultado is None:
            self.descricao.set(self.motivo_c if caso == "C" and self.motivo_c
                               else "Calcule os cenários para visualizar a MLE e os índices.")
            return
        self.descricao.set(f"{len(self.rede.trafos)} trafos e {len(self.rede.eventos)} eventos de falha.")
        for i, trafo in enumerate(self.rede.trafos):
            nome = self.rede.nomes[trafo]
            tags = ("alternada",) if i % 2 else ()
            self.tabela_mle.insert("", "end", values=(nome, *map(decimal, resultado.mle[i])), tags=tags)
            self.tabela_indices.insert(
                "", "end", values=(nome, decimal(resultado.dic[i]), decimal(resultado.fic[i])), tags=tags
            )

    # Guarda os valores do formulário, fecha a janela de análise e retorna None.
    def fechar(self):
        self.guardar_parametros()
        self.janela.destroy()

