"""Estilos compartilhados pelas janelas do editor."""

# Imports
from tkinter import ttk


# Dados e constantes
FUNDO = "#f1f5f9"
PAPEL = "#ffffff"
TEXTO = "#142c42"
SECUNDARIO = "#4e647b"
ACENTO = "#087467"
BORDA = "#d8e2ec"
REALCE = "#e5f4ef"


# Definições

# Recebe a janela Tk. Configura cores, tipografia e estados dos componentes e retorna None.
def aplicar_tema(janela):
    estilo = ttk.Style(janela)
    estilo.theme_use("clam")
    estilo.configure(".", font=("Segoe UI", 10), foreground=TEXTO, background=FUNDO)
    estilo.configure("TFrame", background=FUNDO)
    estilo.configure("Painel.TFrame", background=PAPEL)
    estilo.configure("TLabel", background=FUNDO, foreground=TEXTO)
    estilo.configure("Painel.TLabel", background=PAPEL)
    estilo.configure("Painel.TCheckbutton", background=PAPEL)
    estilo.configure("PainelSub.TLabel", background=PAPEL, foreground=SECUNDARIO,
                     font=("Segoe UI", 9))
    estilo.configure("Titulo.TLabel", font=("Segoe UI", 22, "bold"))
    estilo.configure("Secao.TLabel", font=("Segoe UI", 11, "bold"))
    estilo.configure("SecaoPainel.TLabel", background=PAPEL, font=("Segoe UI", 11, "bold"))
    estilo.configure("Status.TLabel", foreground=SECUNDARIO, font=("Segoe UI", 9))
    estilo.configure("TButton", background=PAPEL, bordercolor=BORDA, padding=(10, 7),
                     lightcolor=PAPEL, darkcolor=PAPEL, focusthickness=1, focuscolor=ACENTO)
    estilo.map("TButton", background=[("pressed", "#deebe8"), ("active", REALCE)],
               bordercolor=[("focus", ACENTO), ("active", "#a9cbbb")])
    estilo.configure("Barra.TButton", padding=(8, 7))
    estilo.configure("Zoom.TButton", padding=(7, 1))
    estilo.configure("Acao.TButton", background=ACENTO, foreground=PAPEL,
                     bordercolor=ACENTO, lightcolor=ACENTO, darkcolor=ACENTO)
    estilo.map("Acao.TButton", background=[("pressed", "#04574d"), ("active", "#096358")],
               foreground=[("!disabled", PAPEL)])
    estilo.configure("TMenubutton", background=PAPEL, bordercolor=BORDA, lightcolor=PAPEL,
                     darkcolor=PAPEL, arrowsize=12, padding=(9, 7))
    estilo.map("TMenubutton", background=[("active", REALCE)])
    estilo.configure("Barra.TMenubutton", padding=(8, 7), arrowsize=8, arrowcolor=ACENTO)
    estilo.configure("TEntry", fieldbackground=PAPEL, bordercolor=BORDA, padding=(6, 4),
                     lightcolor=PAPEL, darkcolor=PAPEL, insertcolor=TEXTO)
    estilo.map("TEntry", bordercolor=[("focus", ACENTO)])
    estilo.configure("TCombobox", fieldbackground=PAPEL, background=PAPEL,
                     bordercolor=BORDA, lightcolor=PAPEL, darkcolor=PAPEL,
                     arrowcolor=SECUNDARIO, padding=(6, 4), arrowsize=12)
    estilo.map("TCombobox", fieldbackground=[("disabled", "#e7edf3"), ("readonly", PAPEL)],
               foreground=[("disabled", "#8797a5"), ("readonly", TEXTO)],
               selectbackground=[("readonly", PAPEL)], selectforeground=[("readonly", TEXTO)],
               bordercolor=[("focus", ACENTO)])
    estilo.configure("TNotebook", background=FUNDO, bordercolor=BORDA, lightcolor=BORDA,
                     darkcolor=BORDA, padding=0)
    estilo.configure("TNotebook.Tab", background="#e7edf4", foreground=SECUNDARIO,
                     bordercolor=FUNDO, lightcolor=FUNDO, darkcolor=FUNDO, padding=(6, 4, 6, 2))
    estilo.map("TNotebook.Tab", background=[("selected", PAPEL), ("active", "#dcece7")],
               foreground=[("selected", ACENTO)],
               padding=[("selected", "6 4 6 2"), ("!selected", "6 4 6 2")])
    estilo.configure("Treeview", background=PAPEL, fieldbackground=PAPEL,
                     foreground=TEXTO, bordercolor=BORDA, rowheight=28, relief="flat")
    estilo.configure("Treeview.Heading", background="#eaf1f7", foreground=TEXTO,
                     bordercolor=BORDA, lightcolor="#eaf1f7", darkcolor="#eaf1f7",
                     font=("Segoe UI", 9, "bold"), padding=(7, 6))
    estilo.map("Treeview", background=[("selected", REALCE)], foreground=[("selected", TEXTO)])
    for orientacao in ("Horizontal", "Vertical"):
        estilo.configure(f"{orientacao}.TScrollbar", background="#cbd8e4", troughcolor="#edf2f7",
                         bordercolor="#edf2f7", lightcolor="#cbd8e4", darkcolor="#cbd8e4",
                         arrowcolor=SECUNDARIO, arrowsize=11)
        estilo.map(f"{orientacao}.TScrollbar", background=[("active", "#aabfd3")])
    janela.option_add("*TCombobox*Listbox.background", PAPEL)
    janela.option_add("*TCombobox*Listbox.foreground", TEXTO)
    janela.option_add("*TCombobox*Listbox.selectBackground", REALCE)
    janela.option_add("*TCombobox*Listbox.selectForeground", TEXTO)

