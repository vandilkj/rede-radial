"""Editor visual para aprender a montar as matrizes A e R."""

# Imports
from math import hypot
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, font, messagebox, simpledialog, ttk

# Imports internos
from mle_caso_a import TAXA_FALHA_TRECHO_KM, calcular_alcance, montar_adjacencia

from app_interativo import NOME_APP, __version__
from app_interativo.arquivos_diagrama import (
    DISPOSITIVOS, PASTA_TEMPLATES, PASTA_TEMPLATES_INCLUIDOS,
    Diagrama, documento_diagrama, gravar_diagrama, ler_diagrama,
)
from app_interativo.continuidade import (
    ParametrosContinuidade,
    RedeContinuidade,
    TelaContinuidade,
    decimal,
    ler_numero,
)
from app_interativo.icones import aplicar_icone_aplicativo, montar_icones
from app_interativo.tema import ACENTO, BORDA, FUNDO, PAPEL, SECUNDARIO, TEXTO, aplicar_tema


# Dados e constantes
RAIO = 20
TITULO_JANELA = f"{NOME_APP} {__version__}"
ROTULO_ANALISE = "Análise de continuidade"
TIPOS_ARQUIVO_DIAGRAMA = (("Diagrama JSON", "*.json"),)


# Definições
class AvisoAlteracoes(simpledialog.Dialog):
    """Pede uma decisão sobre as alterações do diagrama atual."""

    # Recebe o quadro do diálogo. Mostra a pergunta sobre as alterações pendentes.
    def body(self, quadro):
        self.configure(background=FUNDO)
        quadro.configure(background=FUNDO)
        ttk.Label(
            quadro, text="Deseja salvar as alterações do diagrama antes de continuar?",
            wraplength=340, padding=(14, 10, 14, 4),
        ).pack()

    # Cria as três opções. Salvar começa com o foco e Esc cancela o aviso.
    def buttonbox(self):
        faixa = ttk.Frame(self, padding=(18, 4, 18, 14))
        faixa.pack(anchor="e")
        salvar = ttk.Button(faixa, text="Salvar", style="Acao.TButton", command=lambda: self.responder(True))
        salvar.pack(side="left", padx=(0, 6))
        ttk.Button(faixa, text="Descartar", command=lambda: self.responder(False)).pack(side="left", padx=(0, 6))
        ttk.Button(faixa, text="Cancelar", command=self.cancel).pack(side="left")
        self.initial_focus = salvar
        self.bind("<Return>", self.acionar_botao)
        self.bind("<Escape>", self.cancel)

    # Recebe o evento de Enter. Aciona o botão com foco e impede que o evento continue.
    def acionar_botao(self, evento):
        if isinstance(evento.widget, ttk.Button):
            evento.widget.invoke()
        return "break"

    # Recebe a decisão de salvar ou descartar. Registra a resposta e fecha o diálogo.
    def responder(self, salvar):
        self.result = salvar
        self.cancel()


class EditorRede:
    """Mantém o desenho e atualiza as matrizes do grafo orientado."""

    # Recebe a janela Tk principal. Inicializa a rede vazia, as ferramentas do editor e as tabelas das
    # matrizes.
    def __init__(self, janela):
        self.janela = janela
        self.nos = {}
        self.trechos = []
        self.nomes = {}
        self.potencias = {}
        self.comprimentos = {}
        self.externos = set()
        self.dispositivos = {}
        self.parametros_continuidade = ParametrosContinuidade()
        self.modo = "mover"
        self.origem = None
        self.selecao = None
        self.arrastando = None
        self.proximo_trafo = 1
        self.proximo_externo = 1
        self.tamanho_area = None
        self.arquivo_atual = None
        self.template_atual = None
        self.documento_base = documento_diagrama(Diagrama())
        self.status = tk.StringVar(value="Adicione uma subestação ou escolha um exemplo em Menu → Templates.")

        aplicar_icone_aplicativo(janela)
        janela.title(TITULO_JANELA)
        janela.geometry("1180x680")
        janela.minsize(1060, 620)
        janela.configure(background=FUNDO)
        aplicar_tema(janela)
        self.icones = montar_icones(janela)

        # Recebe o painel, o rótulo, o nome do ícone, o comando e o estilo opcional. Retorna o botão
        # configurado.
        def criar_botao(painel, rotulo, icone, comando, estilo="Barra.TButton"):
            return ttk.Button(painel, width=0, text=rotulo, image=self.icones[icone], compound="left",
                              command=comando, style=estilo)

        self.fonte_matriz = font.Font(root=janela, family="Segoe UI", size=10, weight="bold")
        layout = ttk.Frame(janela, padding=20)
        layout.pack(fill="both", expand=True)
        cabecalho = ttk.Frame(layout)
        cabecalho.pack(fill="x", pady=(0, 12))
        ttk.Label(cabecalho, text=NOME_APP, style="Titulo.TLabel").pack(side="left")
        self.montar_menu(cabecalho)

        barra = ttk.Frame(layout)
        barra.pack(fill="x", pady=(0, 10))
        for rotulo, tipo in (
            ("Subestação", "SE"), ("Trafo", "trafo"), ("Ponto externo", "externo"),
        ):
            botao = criar_botao(barra, rotulo, tipo, lambda t=tipo: self.escolher_insercao(t))
            botao.pack(side="left", padx=(0, 5))
            botao.bind("<ButtonRelease-1>", lambda evento, t=tipo: self.soltar_paleta(evento, t))

        for rotulo, icone, comando in (
            ("Ligar nós", "ligar", self.escolher_ligacao),
            ("Selecionar / mover", "mover", self.escolher_movimento),
            ("Renomear trafo", "renomear", self.renomear_selecao),
            ("Remover", "remover", self.remover_selecao),
        ):
            criar_botao(barra, rotulo, icone, comando).pack(side="left", padx=(0, 5))

        barra_dispositivos = ttk.Frame(layout)
        barra_dispositivos.pack(fill="x", pady=(0, 10))
        ttk.Label(barra_dispositivos, text="Dispositivos").pack(side="left", padx=(0, 8))
        for tipo in DISPOSITIVOS:
            botao = criar_botao(barra_dispositivos, tipo, tipo, lambda t=tipo: self.escolher_dispositivo(t))
            botao.pack(side="left", padx=(0, 5))
            botao.bind("<ButtonRelease-1>", lambda evento, t=tipo: self.soltar_paleta(evento, t))
        criar_botao(barra_dispositivos, "Abrir / fechar chave", "alternar", self.alternar_chave).pack(
            side="left", padx=(0, 5))
        criar_botao(barra_dispositivos, "Retirar dispositivo", "retirar", self.retirar_dispositivo).pack(side="left")
        criar_botao(barra_dispositivos, ROTULO_ANALISE, "continuidade", self.abrir_continuidade,
                    estilo="Acao.TButton").pack(side="right")
        criar_botao(barra_dispositivos, "Dados do elemento", "dados", self.editar_dados).pack(side="left", padx=(6, 0))

        paineis = ttk.Frame(layout)
        paineis.pack(fill="both", expand=True)
        paineis.rowconfigure(0, weight=1)
        paineis.columnconfigure(0, weight=1)
        paineis.columnconfigure(1, minsize=346)
        esquerda = ttk.Frame(paineis, style="Painel.TFrame")
        direita = ttk.Frame(paineis)
        esquerda.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        direita.grid(row=0, column=1, sticky="nsew")
        cabecalho_diagrama = ttk.Frame(esquerda, style="Painel.TFrame")
        cabecalho_diagrama.pack(fill="x", padx=14, pady=8)
        ttk.Label(cabecalho_diagrama, text="Diagrama unifilar", style="SecaoPainel.TLabel").pack(side="left")
        ttk.Label(cabecalho_diagrama, text="Tracejado = chave aberta", style="PainelSub.TLabel").pack(side="right")
        ttk.Label(direita, text="Matrizes da rede", style="Secao.TLabel").pack(anchor="w", pady=8)

        self.area = tk.Canvas(esquerda, background=PAPEL, highlightthickness=1, highlightbackground=BORDA)
        self.area.pack(fill="both", expand=True)
        self.area.bind("<Configure>", self.redimensionar_area)
        self.area.bind("<Button-1>", self.clicar_area)
        self.area.bind("<B1-Motion>", self.mover_no)
        self.area.bind("<ButtonRelease-1>", lambda _: self.soltar_no())

        abas = ttk.Notebook(direita)
        abas.pack(fill="both", expand=True)
        self.grades = []
        for titulo in ("A · Adjacência", "R · Alcance"):
            aba = ttk.Frame(abas)
            abas.add(aba, text=titulo)
            grade = tk.Canvas(aba, width=325, height=310, background=PAPEL, highlightthickness=0)
            lateral = ttk.Scrollbar(aba, orient="vertical", command=grade.yview)
            inferior = ttk.Scrollbar(aba, orient="horizontal", command=grade.xview)
            grade.configure(yscrollcommand=lateral.set, xscrollcommand=inferior.set)
            grade.grid(row=0, column=0, sticky="nsew")
            lateral.grid(row=0, column=1, sticky="ns")
            inferior.grid(row=1, column=0, sticky="ew")
            aba.rowconfigure(0, weight=1)
            aba.columnconfigure(0, weight=1)
            self.grades.append(grade)

        ttk.Label(direita, text="Linhas = origem   ·   Colunas = destino", style="Status.TLabel").pack(anchor="w", pady=(8, 0))
        ttk.Label(layout, textvariable=self.status, style="Status.TLabel").pack(anchor="w", pady=(10, 0))
        janela.bind("<Escape>", lambda _: self.escolher_movimento())
        janela.bind("<Delete>", lambda _: self.remover_selecao())
        janela.bind("<Control-n>", lambda _: self.novo_diagrama())
        janela.bind("<Control-o>", lambda _: self.importar_diagrama())
        janela.bind("<Control-s>", lambda _: self.salvar_diagrama())
        janela.bind("<F1>", lambda _: self.mostrar_ajuda())
        janela.protocol("WM_DELETE_WINDOW", self.sair)
        self.atualizar_matrizes()

    # Integração com a análise de continuidade

    # Usa a rede desenhada e os parâmetros da sessão. Abre e retorna a janela de continuidade.
    def abrir_continuidade(self):
        internos, _ = self.matriz_atual()
        nos = (*internos, *(no for no in self.nos if no in self.externos))
        nomes = {no: self.rotulo_no(no) for no in nos}
        posicoes = {no: (x, -y) for no, (x, y) in self.nos.items()}
        rede = RedeContinuidade(
            nomes, self.externos, self.trechos, self.dispositivos,
            posicoes=posicoes, comprimentos=self.comprimentos.copy(), potencias=self.potencias.copy(),
        )
        return TelaContinuidade(self.janela, rede, self.parametros_continuidade)

    # Edição da rede

    # Usa o nó ou trecho selecionado. Abre a edição de potência ou comprimento e atualiza o dado após a
    # confirmação. Retorna None.
    def editar_dados(self):
        if self.selecao is None:
            self.status.set("Selecione um trafo ou um trecho para editar seus dados.")
            return
        tipo, item = self.selecao
        if tipo == "no":
            if not isinstance(item, int):
                self.status.set("Selecione um trafo para informar sua potência em kVA.")
                return
            dados, chave, unidade = self.potencias, item, "Potência (kVA)"
        else:
            dados, chave, unidade = self.comprimentos, self.trechos[item], "Comprimento (km)"

        antigo = dados.get(chave)
        entrada = simpledialog.askstring(
            "Dados do elemento", unidade, initialvalue="" if antigo is None else decimal(antigo),
            parent=self.janela,
        )
        if entrada is None:
            return
        try:
            valor = ler_numero(entrada, unidade) if entrada.strip() else None
        except ValueError as erro:
            self.status.set(str(erro))
            return
        if valor is None:
            dados.pop(chave, None)
        else:
            dados[chave] = valor
            if tipo != "no":
                taxa, reparo = self.parametros_continuidade.eventos.get(chave, ("", ""))
                if not taxa or (antigo is not None and taxa == decimal(antigo * TAXA_FALHA_TRECHO_KM)):
                    self.parametros_continuidade.eventos[chave] = (
                        decimal(valor * TAXA_FALHA_TRECHO_KM), reparo
                    )
        self.desenhar_rede()
        self.status.set("Dados do elemento atualizados.")

    # Recebe o tipo de nó. Ativa a ferramenta de inserção e mostra a orientação no editor. Retorna None.
    def escolher_insercao(self, tipo):
        self.modo = tipo
        self.origem = None
        self.status.set("Clique na área branca para posicionar o elemento.")
        self.desenhar_rede()

    # Recebe o evento de soltura e o tipo de elemento. Aplica a ferramenta na área do desenho e retorna
    # break quando consome o evento, ou None.
    def soltar_paleta(self, evento, tipo):
        x = evento.x_root - self.area.winfo_rootx()
        y = evento.y_root - self.area.winfo_rooty()
        if 0 <= x < self.area.winfo_width() and 0 <= y < self.area.winfo_height():
            evento.widget.state(("!pressed",))
            if tipo in DISPOSITIVOS:
                selecao = self.item_no_trecho(x, y)
                if selecao is None:
                    self.status.set(f"Solte {tipo} sobre a linha de um trecho.")
                else:
                    self.instalar_dispositivo(self.trechos[selecao[1]], tipo)
            else:
                self.adicionar_no(tipo, x, y)
            return "break"
        return None

    # Recebe o tipo e as coordenadas do nó. Adiciona o elemento ao desenho, atualiza as matrizes e
    # retorna None.
    def adicionar_no(self, tipo, x, y):
        if tipo == "SE":
            if "SE" in self.nos:
                self.status.set("Já existe uma subestação. Para reposicioná-la, arraste o nó SE.")
                return
            no = "SE"
        elif tipo == "externo":
            no = ("externo", self.proximo_externo)
            self.proximo_externo += 1
            self.externos.add(no)
        else:
            while str(self.proximo_trafo) in self.nomes.values():
                self.proximo_trafo += 1
            no = self.proximo_trafo
            self.proximo_trafo += 1

        self.nos[no] = self.limitar_posicao(x, y)
        self.selecao = ("no", no)
        self.escolher_movimento()
        self.status.set(f"{self.rotulo_no(no)} no desenho. Use Ligar nós para criar um trecho.")
        self.atualizar_matrizes()

    # Prepara o editor para selecionar a origem e o destino de um trecho. Retorna None.
    def escolher_ligacao(self):
        self.modo = "ligar"
        self.origem = None
        self.selecao = None
        self.status.set("Escolha o nó de origem e depois o nó de destino.")
        self.desenhar_rede()

    # Ativa o modo de seleção e movimento e limpa a origem e o arraste em curso. Retorna None.
    def escolher_movimento(self):
        self.modo = "mover"
        self.origem = None
        self.arrastando = None
        self.status.set("Arraste um nó para alterar sua posição.")
        self.desenhar_rede()

    # Recebe o evento de clique no desenho. Executa a ferramenta ativa ou seleciona o elemento atingido.
    # Retorna None.
    def clicar_area(self, evento):
        x, y = evento.x, evento.y
        if self.modo in ("SE", "trafo", "externo"):
            self.adicionar_no(self.modo, x, y)
            return

        no = next((item for item, (nx, ny) in reversed(self.nos.items())
                   if hypot(nx - x, ny - y) <= RAIO), None)
        if self.modo == "ligar":
            if no is not None:
                self.clicar_ligacao(no)
            return

        selecao_na_linha = self.item_no_trecho(x, y)
        if self.modo in DISPOSITIVOS:
            if self.modo == "NA" and no is not None:
                self.clicar_ligacao(no, "NA")
            elif selecao_na_linha is not None:
                self.instalar_dispositivo(self.trechos[selecao_na_linha[1]], self.modo)
            return

        self.selecao = ("no", no) if no is not None else selecao_na_linha
        if no is not None:
            nx, ny = self.nos[no]
            self.arrastando = (no, nx - x, ny - y)
            self.status.set(f"Nó {self.rotulo_no(no)} selecionado.")
        elif selecao_na_linha is not None:
            trecho = self.trechos[selecao_na_linha[1]]
            rotulo = self.rotulo_trecho(trecho)
            if selecao_na_linha[0] == "dispositivo":
                tipo, fechado = self.dispositivos[trecho]
                estado = "em serviço" if tipo == "FU" else ("fechada" if fechado else "aberta")
                self.status.set(f"Dispositivo selecionado: {tipo} {estado} em {rotulo}.")
            else:
                self.status.set(f"Trecho selecionado: {rotulo}.")
        else:
            self.status.set("Clique em um nó, na linha ou no símbolo do dispositivo.")
        self.desenhar_rede()

    # Recebe as coordenadas do clique no desenho. Retorna a categoria e o índice do dispositivo ou
    # trecho atingido, ou None.
    def item_no_trecho(self, x, y):
        for tipo, margem in (("dispositivo", 1), ("trecho", 4)):
            itens = self.area.find_overlapping(x - margem, y - margem, x + margem, y + margem)
            for item in reversed(itens):
                for tag in self.area.gettags(item):
                    classe, _, indice = tag.partition(":")
                    if classe == tipo:
                        return tipo, int(indice)
        return None

    # Recebe o nó clicado e um dispositivo opcional. Guarda a origem ou tenta concluir a ligação no
    # destino. Retorna None.
    def clicar_ligacao(self, no, dispositivo=None):
        if self.origem is None:
            if no in self.externos:
                self.status.set("Escolha um nó interno como origem. O ponto externo é o destino.")
                return
            self.origem = no
            self.status.set(f"Origem {self.rotulo_no(no)} selecionada. Clique no destino.")
        else:
            origem, self.origem = self.origem, None
            self.adicionar_trecho(origem, no, dispositivo)
        self.desenhar_rede()

    # Recebe o identificador de um nó. Retorna seu nome exibido, usando a numeração do ponto externo
    # quando for o caso.
    def rotulo_no(self, no):
        return f"Externo {no[1]}" if no in self.externos else self.nomes.get(no, str(no))

    # Recebe o par orientado de nós. Retorna o rótulo que liga os nomes de origem e destino.
    def rotulo_trecho(self, trecho):
        return " → ".join(self.rotulo_no(no) for no in trecho)

    # Usa o transformador selecionado e pede um novo nome. Aplica a edição se confirmada e retorna None.
    def renomear_selecao(self):
        if self.selecao is None or self.selecao[0] != "no" or not isinstance(self.selecao[1], int):
            self.status.set("Selecione um transformador para renomear.")
            return
        no = self.selecao[1]
        nome = simpledialog.askstring(
            "Renomear transformador", "Nome exibido no desenho e nas matrizes",
            initialvalue=self.rotulo_no(no), parent=self.janela,
        )
        if nome is not None:
            self.renomear_trafo(no, nome)

    # Recebe o identificador do trafo e o novo nome. Valida o nome, atualiza os rótulos e retorna None.
    def renomear_trafo(self, no, nome):
        nome = nome.strip()
        if not nome or len(nome) > 24:
            self.status.set("Informe um nome de 1 a 24 caracteres.")
            return
        usados = {self.rotulo_no(outro).casefold() for outro in self.nos if outro != no}
        if nome.casefold() == "se" or nome.casefold() in usados:
            self.status.set("Escolha um nome diferente dos já usados e da sigla SE.")
            return
        self.nomes[no] = nome
        self.atualizar_matrizes()
        self.status.set(f"Transformador renomeado para {nome}.")

    # Recebe FU, NF ou NA. Instala o dispositivo no trecho selecionado ou ativa a ferramenta para o
    # próximo clique. Retorna None.
    def escolher_dispositivo(self, tipo):
        self.origem = None
        if self.selecao is not None and self.selecao[0] in ("trecho", "dispositivo"):
            self.instalar_dispositivo(self.trechos[self.selecao[1]], tipo)
            return
        self.modo = tipo
        if tipo == "NA":
            self.status.set("Clique em um trecho ou escolha dois nós para criar uma ligação aberta.")
        else:
            self.status.set(f"Clique no trecho que receberá {tipo} ou arraste o botão até a linha.")
        self.desenhar_rede()

    # Recebe o trecho e o tipo. Instala FU e NF fechadas ou NA aberta e atualiza o desenho. Retorna
    # None.
    def instalar_dispositivo(self, trecho, tipo):
        if trecho in self.dispositivos:
            self.status.set("Esse trecho já tem um dispositivo. Retire-o antes de colocar outro.")
            return
        self.dispositivos[trecho] = (tipo, tipo != "NA")
        self.selecao = ("dispositivo", self.trechos.index(trecho))
        self.escolher_movimento()
        self.atualizar_matrizes()
        self.status.set(f"{tipo} instalada em {self.rotulo_trecho(trecho)}.")

    # Consulta a seleção do editor. Retorna o trecho quando ele contém um dispositivo ou None nos demais
    # casos.
    def dispositivo_selecionado(self):
        if self.selecao is not None and self.selecao[0] in ("trecho", "dispositivo"):
            trecho = self.trechos[self.selecao[1]]
            if trecho in self.dispositivos:
                return trecho
        self.status.set("Selecione o trecho com o dispositivo.")
        return None

    # Usa a NF ou NA selecionada. Valida o fechamento quando necessário, alterna o estado da chave e
    # retorna None.
    def alternar_chave(self):
        trecho = self.dispositivo_selecionado()
        if trecho is None:
            return
        tipo, fechado = self.dispositivos[trecho]
        if tipo == "FU":
            self.status.set("FU é um fusível. A manobra manual está disponível para as chaves NF e NA.")
            return
        if not fechado and not self.validar_fechamento(*trecho):
            return
        self.dispositivos[trecho] = (tipo, not fechado)
        self.atualizar_matrizes()
        estado = "aberta" if fechado else "fechada"
        self.status.set(f"{tipo} {estado} em {self.rotulo_trecho(trecho)}.")

    # Usa o trecho selecionado com dispositivo. Retira o dispositivo e mantém o trecho fechado quando a
    # topologia permite. Retorna None.
    def retirar_dispositivo(self):
        trecho = self.dispositivo_selecionado()
        if trecho is None:
            return
        _, fechado = self.dispositivos[trecho]
        if not fechado and not self.validar_fechamento(*trecho):
            self.status.set(self.status.get() + " Para excluir a ligação, selecione a linha e use Remover.")
            return
        del self.dispositivos[trecho]
        self.selecao = ("trecho", self.trechos.index(trecho))
        self.atualizar_matrizes()
        self.status.set(f"Dispositivo retirado de {self.rotulo_trecho(trecho)}.")

    # Consulta a topologia e o estado dos dispositivos. Retorna a lista dos trechos fechados.
    def trechos_fechados(self):
        return [trecho for trecho in self.trechos if self.dispositivos.get(trecho, (None, True))[1]]

    # Recebe origem e destino. Retorna um booleano que indica se o fechamento é permitido pela topologia
    # do editor.
    def validar_fechamento(self, origem, destino):
        if destino in self.externos:
            return True
        if destino == "SE":
            self.status.set("A subestação é o ponto de partida da rede.")
            return False
        if any(alvo == destino for _, alvo in self.trechos_fechados()):
            self.status.set(f"O nó {self.rotulo_no(destino)} já tem um trecho de entrada fechado.")
            return False
        nos, adjacencia = self.matriz_atual()
        if calcular_alcance(adjacencia)[nos.index(destino), nos.index(origem)]:
            self.status.set("Esse trecho fecharia um ciclo. Abra outra ligação primeiro.")
            return False
        return True

    # Recebe origem, destino e um dispositivo opcional. Valida e insere um trecho comum ou uma ligação
    # com NA aberta. Retorna None.
    def adicionar_trecho(self, origem, destino, dispositivo=None):
        if origem == destino:
            self.status.set("Escolha dois nós diferentes.")
            return
        if origem in self.externos:
            self.status.set("O ponto externo é o destino da ligação.")
            return
        trecho = (origem, destino)
        if trecho in self.trechos or (destino, origem) in self.trechos:
            self.status.set("Já existe um trecho entre esses nós. Selecione a linha para editar o dispositivo.")
            return
        if destino in self.externos and any(alvo == destino for _, alvo in self.trechos):
            self.status.set("Esse ponto externo já tem uma ligação. Selecione outro ponto.")
            return
        if dispositivo != "NA" and not self.validar_fechamento(origem, destino):
            return

        self.trechos.append(trecho)
        if dispositivo == "NA":
            self.instalar_dispositivo(trecho, dispositivo)
        else:
            self.atualizar_matrizes()
            self.status.set(f"Trecho {self.rotulo_trecho(trecho)} adicionado. Escolha outra origem para continuar.")

    # Recebe as coordenadas do centro do nó. Retorna o par ajustado para caber na área de desenho.
    def limitar_posicao(self, x, y):
        margem = RAIO + 5
        return (max(margem, min(x, self.area.winfo_width() - margem)),
                max(margem, min(y, self.area.winfo_height() - margem - 15)))

    # Recebe o evento de movimento do mouse. Atualiza as coordenadas do nó arrastado e retorna None.
    def mover_no(self, evento):
        if self.arrastando is not None:
            no, dx, dy = self.arrastando
            self.nos[no] = self.limitar_posicao(evento.x + dx, evento.y + dy)
            self.desenhar_rede()

    # Encerra o arraste do nó atual e retorna None.
    def soltar_no(self):
        self.arrastando = None

    # Usa a seleção atual. Remove o nó, trecho ou dispositivo correspondente, limpa seus dados
    # associados quando necessário e retorna None.
    def remover_selecao(self):
        if self.selecao is None:
            self.status.set("Selecione um nó, um trecho ou um dispositivo para remover.")
            return

        tipo, item = self.selecao
        if tipo == "dispositivo":
            self.retirar_dispositivo()
            return
        if tipo == "no":
            del self.nos[item]
            self.nomes.pop(item, None)
            self.potencias.pop(item, None)
            self.comprimentos = {trecho: km for trecho, km in self.comprimentos.items()
                                 if item not in trecho}
            self.externos.discard(item)
            self.trechos = [trecho for trecho in self.trechos if item not in trecho]
            self.dispositivos = {trecho: dados for trecho, dados in self.dispositivos.items()
                                 if item not in trecho}
            eventos = self.parametros_continuidade.eventos
            for evento in tuple(eventos):
                if isinstance(evento, tuple) and item in evento:
                    del eventos[evento]
        else:
            trecho = self.trechos.pop(item)
            self.dispositivos.pop(trecho, None)
            self.parametros_continuidade.eventos.pop(trecho, None)
            self.comprimentos.pop(trecho, None)

        self.selecao = None
        self.escolher_movimento()
        self.status.set("Seleção removida.")
        self.atualizar_matrizes()

    # Entrada e saída de diagramas

    # Recebe o cabeçalho. Adiciona o menu de arquivos com o submenu de templates.
    def montar_menu(self, cabecalho):
        botao = ttk.Menubutton(cabecalho, text="Menu", image=self.icones["menu"],
                               compound="left", style="Barra.TMenubutton")
        menu = tk.Menu(botao, tearoff=False)
        templates = tk.Menu(menu, tearoff=False)
        templates.configure(postcommand=lambda: self.atualizar_templates(templates))
        self.atualizar_templates(templates)

        menu.add_command(label="Novo diagrama", command=self.novo_diagrama, accelerator="Ctrl+N")
        menu.add_cascade(label="Templates", menu=templates)
        menu.add_command(label="Importar diagrama…", command=self.importar_diagrama, accelerator="Ctrl+O")
        menu.add_separator()
        menu.add_command(label="Salvar diagrama", command=self.salvar_diagrama, accelerator="Ctrl+S")
        menu.add_command(label="Exportar diagrama…", command=self.exportar_diagrama)
        menu.add_separator()
        menu.add_command(label="Ajuda", command=self.mostrar_ajuda, accelerator="F1")
        menu.add_command(label=f"Sobre o {NOME_APP}", command=self.mostrar_sobre)
        menu.add_command(label="Sair", command=self.sair)
        botao.configure(menu=menu)
        botao.pack(side="right")

    # Recebe o submenu. Lista os exemplos incluídos e as cópias que o usuário salvou.
    def atualizar_templates(self, menu):
        menu.delete(0, "end")
        pastas = dict.fromkeys((PASTA_TEMPLATES_INCLUIDOS, PASTA_TEMPLATES))
        arquivos = {
            caminho.name.casefold(): caminho
            for pasta in pastas for caminho in pasta.glob("*.json") if caminho.is_file()
        }
        for nome in sorted(arquivos):
            caminho = arquivos[nome]
            menu.add_command(label=caminho.stem,
                             command=lambda arquivo=caminho: self.carregar_diagrama(arquivo, como_template=True))
        if menu.index("end") is None:
            menu.add_command(label="Nenhum template disponível", state="disabled")

    # Abre o seletor de arquivos e carrega o JSON escolhido. Se a escolha for cancelada, mantém o
    # desenho atual. Retorna None.
    def importar_diagrama(self):
        arquivo = filedialog.askopenfilename(
            parent=self.janela, title="Importar diagrama", filetypes=TIPOS_ARQUIVO_DIAGRAMA,
            initialdir=PASTA_TEMPLATES if PASTA_TEMPLATES.is_dir() else PASTA_TEMPLATES.parent,
        )
        if arquivo:
            self.carregar_diagrama(Path(arquivo))

    # Recebe o caminho do JSON e indica se ele é um template de partida. Valida o arquivo e substitui
    # o desenho após tratar eventuais alterações pendentes.
    def carregar_diagrama(self, caminho, como_template=False):
        if not self.confirmar_alteracoes():
            return
        try:
            diagrama = ler_diagrama(caminho)
        except (OSError, ValueError, OverflowError) as erro:
            messagebox.showerror("Importar diagrama", f"Não foi possível abrir {caminho.name}.\n\n{erro}",
                                 parent=self.janela)
            return
        largura, altura = self.tamanho_area
        self.nos = {no: self.limitar_posicao(x * largura, y * altura) for no, (x, y) in diagrama.nos.items()}
        self.nomes = diagrama.nomes
        self.externos = diagrama.externos
        self.trechos = diagrama.trechos
        self.dispositivos = diagrama.dispositivos
        self.potencias = diagrama.potencias
        self.comprimentos = diagrama.comprimentos
        self.parametros_continuidade = diagrama.parametros
        self.proximo_trafo = max((no for no in self.nos if isinstance(no, int)), default=0) + 1
        self.proximo_externo = max((no[1] for no in self.externos), default=0) + 1
        self.arquivo_atual = None if como_template else caminho
        self.template_atual = caminho if como_template else None
        self.documento_base = documento_diagrama(self.diagrama_atual())
        self.selecao = None
        self.escolher_movimento()
        self.atualizar_matrizes()
        self.janela.title(f"{TITULO_JANELA} – {caminho.stem}")
        self.status.set(f"{caminho.stem} carregado. Abra {ROTULO_ANALISE} para analisar a rede.")

    # Usa o desenho e os parâmetros da sessão. Retorna o diagrama com posições relativas à área.
    def diagrama_atual(self):
        largura, altura = self.tamanho_area or (1, 1)
        return Diagrama(
            nos={no: (x / largura, y / altura) for no, (x, y) in self.nos.items()},
            nomes=self.nomes, externos=self.externos, trechos=self.trechos, dispositivos=self.dispositivos,
            potencias=self.potencias, comprimentos=self.comprimentos, parametros=self.parametros_continuidade,
        )

    # Recebe o título da caixa de diálogo. Retorna o caminho escolhido para o JSON ou None.
    def escolher_destino(self, titulo):
        origem = self.arquivo_atual or self.template_atual
        nome = f"{origem.stem} - cópia.json" if origem else "meu_diagrama.json"
        pasta = PASTA_TEMPLATES
        try:
            pasta.mkdir(exist_ok=True)
        except OSError:
            pasta = Path.home()
        arquivo = filedialog.asksaveasfilename(
            parent=self.janela, title=titulo, filetypes=TIPOS_ARQUIVO_DIAGRAMA,
            initialdir=pasta, initialfile=nome, defaultextension=".json",
        )
        return Path(arquivo) if arquivo else None

    # Recebe o caminho e o título da operação. Grava o diagrama atual e retorna se houve sucesso.
    def gravar_arquivo(self, caminho, titulo):
        try:
            gravar_diagrama(caminho, self.diagrama_atual())
        except (OSError, ValueError) as erro:
            messagebox.showerror(titulo, f"Não foi possível salvar {caminho.name}.\n\n{erro}",
                                 parent=self.janela)
            return False
        return True

    # Atualiza o arquivo de trabalho ou pede um nome na primeira gravação. Retorna se gravou.
    def salvar_diagrama(self):
        caminho = self.arquivo_atual or self.escolher_destino("Salvar diagrama")
        if caminho is None or not self.gravar_arquivo(caminho, "Salvar diagrama"):
            return False
        self.arquivo_atual = caminho
        self.template_atual = None
        self.documento_base = documento_diagrama(self.diagrama_atual())
        self.janela.title(f"{TITULO_JANELA} – {caminho.stem}")
        self.status.set(f"Diagrama salvo em {caminho}.")
        return True

    # Pede um destino e grava uma cópia do diagrama atual. Mantém o arquivo de trabalho selecionado.
    def exportar_diagrama(self):
        caminho = self.escolher_destino("Exportar diagrama")
        if caminho is None:
            return
        if self.arquivo_atual is not None and caminho.resolve() == self.arquivo_atual.resolve():
            messagebox.showinfo("Exportar diagrama", "Escolha outro destino para a cópia do diagrama.",
                                parent=self.janela)
            return
        if self.gravar_arquivo(caminho, "Exportar diagrama"):
            self.status.set(f"Cópia do diagrama exportada para {caminho}.")

    # Compara o desenho atual com seu estado inicial ou salvo. Retorna se a troca pode continuar.
    def confirmar_alteracoes(self):
        if documento_diagrama(self.diagrama_atual()) == self.documento_base:
            return True
        resposta = AvisoAlteracoes(self.janela, "Alterações pendentes").result
        if resposta:
            return self.salvar_diagrama()
        return resposta is False

    # Inicia um desenho vazio após tratar as alterações do diagrama atual.
    def novo_diagrama(self):
        if self.confirmar_alteracoes():
            self.limpar()

    # Fecha a janela após tratar as alterações do diagrama atual.
    def sair(self):
        if self.confirmar_alteracoes():
            self.janela.destroy()

    # Mostra os primeiros passos de edição, análise e gravação.
    def mostrar_ajuda(self):
        messagebox.showinfo(
            "Ajuda do editor",
            "Use Menu → Templates para começar por um exemplo ou Novo diagrama para desenhar uma rede.\n\n"
            "Adicione os nós, use Ligar nós para conectá-los e selecione Dados do elemento para editar "
            "a potência ou o comprimento.\n\n"
            f"Abra {ROTULO_ANALISE} para calcular a MLE, o DIC e o FIC e visualizar as manobras.\n\n"
            "Salvar atualiza o arquivo de trabalho. Exportar grava uma cópia em outro local.",
            parent=self.janela,
        )

    # Mostra a versão instalada e a finalidade do aplicativo.
    def mostrar_sobre(self):
        messagebox.showinfo(
            f"Sobre o {NOME_APP}",
            f"{NOME_APP}\nVersão {__version__}\n\n"
            "Editor de redes radiais e ferramenta de análise da continuidade do fornecimento.",
            parent=self.janela,
        )

    # Esvazia o desenho e os parâmetros da sessão, reinicia a numeração e retorna None.
    def limpar(self):
        self.nos.clear()
        self.externos.clear()
        self.trechos.clear()
        self.nomes.clear()
        self.dispositivos.clear()
        self.potencias.clear()
        self.comprimentos.clear()
        self.parametros_continuidade = ParametrosContinuidade()
        self.proximo_trafo = 1
        self.proximo_externo = 1
        self.selecao = None
        self.arrastando = None
        self.arquivo_atual = None
        self.template_atual = None
        self.documento_base = documento_diagrama(Diagrama())
        self.janela.title(TITULO_JANELA)
        self.escolher_movimento()
        self.status.set("Adicione uma subestação ou escolha um exemplo em Menu → Templates.")
        self.atualizar_matrizes()

    # Matrizes e desenho

    # Usa os nós internos e seus trechos fechados. Retorna a ordem dos nós e a matriz de adjacência A.
    def matriz_atual(self):
        internos = (no for no in self.nos if no not in self.externos)
        nos = tuple(sorted(internos, key=lambda no: 0 if no == "SE" else no))
        trechos = [(origem, destino, None, None) for origem, destino in self.trechos_fechados()
                   if origem not in self.externos and destino not in self.externos]
        return nos, montar_adjacencia(nos, trechos)

    # Usa a topologia atual. Recalcula A e R, atualiza as tabelas e o desenho e retorna None.
    def atualizar_matrizes(self):
        nos, adjacencia = self.matriz_atual()
        alcance = calcular_alcance(adjacencia)
        altura, margem = 29, 13
        nomes = [self.rotulo_no(no) for no in nos]
        larguras = [max(29, self.fonte_matriz.measure(nome) + 12) for nome in nomes]
        largura_linhas = max(larguras, default=29)
        fim_grade = margem + largura_linhas
        colunas = []
        for nome, largura in zip(nomes, larguras):
            colunas.append((nome, fim_grade, largura))
            fim_grade += largura

        for grade, matriz in zip(self.grades, (adjacencia, alcance)):
            grade.delete("all")
            for nome, x, largura in colunas:
                grade.create_text(x + largura / 2, margem + altura / 2, text=nome,
                                  fill=TEXTO, font=self.fonte_matriz)
            for i, linha in enumerate(nomes):
                y = margem + (i + 1) * altura
                grade.create_text(margem + largura_linhas / 2, y + altura / 2, text=linha,
                                  fill=TEXTO, font=self.fonte_matriz)
                for j, (_, x, largura) in enumerate(colunas):
                    valor = matriz[i, j]
                    grade.create_rectangle(x, y, x + largura, y + altura, outline=BORDA,
                                           fill="#d9f0eb" if valor else "#f3f7fa")
                    grade.create_text(x + largura / 2, y + altura / 2, text=str(valor),
                                      fill=ACENTO if valor else SECUNDARIO, font=("Segoe UI", 11))
            grade.configure(scrollregion=(0, 0, fim_grade + margem,
                                          2 * margem + (len(nos) + 1) * altura))
        self.desenhar_rede()

    # Recebe o evento com as novas dimensões. Reposiciona os nós proporcionalmente, redesenha a grade e
    # retorna None.
    def redimensionar_area(self, evento):
        if self.tamanho_area is not None:
            largura, altura = self.tamanho_area
            for no, (x, y) in self.nos.items():
                self.nos[no] = self.limitar_posicao(x * evento.width / largura, y * evento.height / altura)
        self.tamanho_area = (evento.width, evento.height)
        self.area.delete("grade")
        for x in range(16, evento.width, 24):
            for y in range(16, evento.height, 24):
                self.area.create_oval(x, y, x + 1, y + 1, fill="#dce6ef", outline="", tags=("grade",))
        self.area.tag_lower("grade")
        self.desenhar_rede()

    # Usa as posições, os trechos, os dispositivos e a seleção atual. Redesenha o diagrama e retorna
    # None.
    def desenhar_rede(self):
        area = self.area
        area.delete("rede")
        largura, altura = area.winfo_width(), area.winfo_height()

        if not self.nos:
            area.create_text(largura / 2, altura / 2, text="Arraste um elemento para cá",
                             fill=SECUNDARIO, font=("Segoe UI", 11), tags=("rede",))

        for i, (origem, destino) in enumerate(self.trechos):
            x1, y1 = self.nos[origem]
            x2, y2 = self.nos[destino]
            distancia = hypot(x2 - x1, y2 - y1)
            if distancia > 2 * RAIO:
                dx, dy = (x2 - x1) / distancia, (y2 - y1) / distancia
                tipo, fechado = self.dispositivos.get((origem, destino), (None, True))
                trecho_ativo = self.selecao == ("trecho", i)
                cor = ACENTO if trecho_ativo else SECUNDARIO
                tags = ("rede", f"trecho:{i}")
                raio_destino = 6 if destino in self.externos else RAIO
                area.create_line(x1 + RAIO * dx, y1 + RAIO * dy,
                                 x2 - raio_destino * dx, y2 - raio_destino * dy,
                                 fill=cor, width=4 if trecho_ativo else 3, arrow="last" if fechado else "none",
                                 arrowshape=(12, 13, 5), dash=() if fechado else (5, 4),
                                 tags=tags)
                x, y = (x1 + x2) / 2, (y1 + y2) / 2
                km = self.comprimentos.get((origem, destino))
                if km is not None and distancia > 58:
                    offset_x, offset_y = (27, 0) if abs(dy) > 0.75 else (0, -15)
                    area.create_text(x + offset_x, y + offset_y, text=f"{decimal(km)} km",
                                     fill=SECUNDARIO, font=("Segoe UI", 8), tags=tags)
                if tipo is not None:
                    tags_dispositivo = ("rede", f"dispositivo:{i}")
                    dispositivo_ativo = self.selecao == ("dispositivo", i)
                    contorno = ACENTO if dispositivo_ativo else SECUNDARIO
                    area.create_rectangle(x - 13, y - 10, x + 13, y + 10,
                                          fill=ACENTO if dispositivo_ativo else PAPEL, outline=contorno,
                                          width=2 if dispositivo_ativo else 1, tags=tags_dispositivo)
                    area.create_text(x, y, text=tipo, fill=PAPEL if dispositivo_ativo else contorno,
                                     font=("Segoe UI", 9, "bold"), tags=tags_dispositivo)

        for no, (x, y) in self.nos.items():
            ativo = self.selecao == ("no", no) or self.origem == no
            contorno = ACENTO if ativo else "#307384"
            if no in self.externos:
                area.create_oval(x - 5, y - 5, x + 5, y + 5, fill=ACENTO if ativo else PAPEL,
                                 outline=contorno, width=2, tags=("rede",))
                area.create_text(x, y + 17, text=self.rotulo_no(no), fill=TEXTO,
                                 font=("Segoe UI", 9), tags=("rede",))
                continue

            fill = TEXTO if no == "SE" else "#e1f3ef"
            area.create_oval(x - RAIO, y - RAIO, x + RAIO, y + RAIO,
                             fill=fill, outline=contorno, width=3 if ativo else 1, tags=("rede",))
            rotulo = self.rotulo_no(no)
            texto_central = rotulo if len(rotulo) <= 3 else str(no)
            area.create_text(x, y, text=texto_central, fill=PAPEL if no == "SE" else ACENTO,
                             font=("Segoe UI", 11, "bold"), tags=("rede",))
            detalhe = rotulo if texto_central != rotulo else ""
            potencia = self.potencias.get(no)
            if potencia is not None:
                detalhe = f"{detalhe}  {decimal(potencia)} kVA".strip()
            if detalhe:
                legenda = area.create_text(x, y + RAIO + 3, text=detalhe, anchor="n", fill=TEXTO,
                                           font=("Segoe UI", 9), tags=("rede",))
                fundo_legenda = area.create_rectangle(*area.bbox(legenda), fill=PAPEL, outline="",
                                                     tags=("rede",))
                area.tag_lower(fundo_legenda, legenda)


# Execução

# Cria a janela principal, inicia o editor e mantém o aplicativo aberto até a janela ser encerrada.
# Retorna None.
def main():
    janela = tk.Tk()
    EditorRede(janela)
    janela.mainloop()


if __name__ == "__main__":
    main()

