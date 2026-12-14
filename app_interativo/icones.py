"""Ícones do aplicativo e da barra de ferramentas do editor."""

# Imports
import ctypes
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageTk

# Imports internos
from app_interativo.tema import ACENTO, PAPEL


# Dados e constantes
ICONE_APLICATIVO = Path(__file__).with_name("recursos") / "rede_radial.ico"
ID_APLICATIVO_WINDOWS = "RedeRadial.Editor"

# Cada sequência é um traço desenhado em uma área de 24 × 24.
TRACOS = {
    "SE": (
        ((3, 21), (3, 8), (12, 3), (21, 8), (21, 21), (3, 21)),
        ((13, 7), (9, 13), (15, 13), (11, 18)),
    ),
    "trafo": (
        ((2, 12), (4, 12), (5, 8), (7, 7), (9, 8), (10, 12), (9, 16), (7, 17), (5, 16), (4, 12)),
        ((22, 12), (20, 12), (19, 8), (17, 7), (15, 8), (14, 12), (15, 16), (17, 17), (19, 16), (20, 12)),
    ),
    "externo": (
        ((13, 5), (21, 5), (21, 19), (13, 19)),
        ((3, 12), (16, 12)), ((12, 8), (16, 12), (12, 16)),
    ),
    "ligar": (
        ((7, 12), (17, 12)),
        ((2, 9), (7, 9), (7, 15), (2, 15), (2, 9)),
        ((17, 9), (22, 9), (22, 15), (17, 15), (17, 9)),
    ),
    "mover": (
        ((3, 12), (21, 12)), ((12, 3), (12, 21)),
        ((6, 9), (3, 12), (6, 15)), ((18, 9), (21, 12), (18, 15)),
        ((9, 6), (12, 3), (15, 6)), ((9, 18), (12, 21), (15, 18)),
    ),
    "renomear": (
        ((4, 16), (16, 4), (20, 8), (8, 20), (3, 21), (4, 16)),
        ((13, 7), (17, 11)),
    ),
    "remover": (
        ((4, 6), (20, 6)), ((9, 6), (9, 3), (15, 3), (15, 6)),
        ((6, 6), (7, 21), (17, 21), (18, 6)), ((10, 10), (10, 17)), ((14, 10), (14, 17)),
    ),
    "menu": (
        ((4, 6), (20, 6)), ((4, 12), (20, 12)), ((4, 18), (20, 18)),
    ),
    "FU": (
        ((2, 12), (6, 12)), ((18, 12), (22, 12)),
        ((6, 8), (18, 8), (18, 16), (6, 16), (6, 8)), ((6, 12), (18, 12)),
    ),
    "NF": (((2, 12), (8, 12), (16, 12), (22, 12)), ((8, 9), (8, 15)), ((16, 9), (16, 15))),
    "NA": (((2, 12), (8, 12), (15, 6)), ((16, 12), (22, 12)), ((16, 10), (16, 14))),
    "alternar": (
        ((3, 8), (21, 8)), ((17, 4), (21, 8), (17, 12)),
        ((21, 16), (3, 16)), ((7, 12), (3, 16), (7, 20)),
    ),
    "retirar": (
        ((12, 3), (17, 4), (20, 7), (21, 12), (20, 17), (17, 20), (12, 21),
         (7, 20), (4, 17), (3, 12), (4, 7), (7, 4), (12, 3)),
        ((8, 12), (16, 12)),
    ),
    "dados": (
        ((5, 3), (15, 3), (19, 7), (19, 21), (5, 21), (5, 3)),
        ((15, 3), (15, 7), (19, 7)), ((8, 11), (16, 11)), ((8, 15), (16, 15)),
    ),
    "continuidade": (
        ((3, 3), (3, 21), (21, 21)),
        ((8, 17), (8, 12)), ((13, 17), (13, 8)), ((18, 17), (18, 5)),
    ),
}


# Definições

# Recebe a janela principal. Define o ícone das janelas e a identidade na barra de tarefas do Windows.
def aplicar_icone_aplicativo(janela):
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ID_APLICATIVO_WINDOWS)
        janela.iconbitmap(default=str(ICONE_APLICATIVO))
        janela.iconbitmap(str(ICONE_APLICATIVO))
        return

    with Image.open(ICONE_APLICATIVO) as icone:
        imagens = [ImageTk.PhotoImage(icone.ico.getimage((n, n)), master=janela) for n in (16, 32, 48, 64)]
    janela.iconphoto(True, *imagens)


# Recebe a janela Tk para ajustar o tamanho à escala da tela. Retorna um dicionário de imagens por nome
# de ícone.
def montar_icones(janela):
    """Cria imagens para usar à esquerda dos rótulos dos botões."""
    tamanho = max(16, round(janela.winfo_fpixels("0.18i")))
    espaco_rotulo = round(tamanho / 4)
    icones = {}
    for nome, tracos in TRACOS.items():
        desenho = Image.new("RGBA", (96, 96))
        caneta = ImageDraw.Draw(desenho)
        cor = PAPEL if nome == "continuidade" else ACENTO
        for traco in tracos:
            caneta.line([(4 * x, 4 * y) for x, y in traco], fill=cor, width=8, joint="curve")
        imagem = Image.new("RGBA", (tamanho + espaco_rotulo, tamanho))
        imagem.paste(desenho.resize((tamanho, tamanho), Image.Resampling.LANCZOS))
        icones[nome] = ImageTk.PhotoImage(imagem, master=janela)
    return icones
