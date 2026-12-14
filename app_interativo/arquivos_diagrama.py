"""Leitura e gravação do formato JSON editável do editor."""

# Imports
import json
from dataclasses import dataclass, field
from math import isfinite
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

# Imports internos
from app_interativo.continuidade import ParametrosContinuidade
from app_interativo.subestacoes import eh_subestacao


# Dados e constantes
PASTA_TEMPLATES_INCLUIDOS = Path(__file__).resolve().parent.parent / "templates"
PASTA_TEMPLATES = (
    Path(sys.executable).resolve().parent / "templates"
    if getattr(sys, "frozen", False) else PASTA_TEMPLATES_INCLUIDOS
)
VERSAO = 1
DISPOSITIVOS = ("FU", "NF", "NA")
LIMITE_POSICAO = 100  # Posições relativas à área; valores fora de 0 a 1 ficam além da vista inicial.


# Definições
@dataclass
class Diagrama:
    """Guarda o desenho e os dados de continuidade. As posições são relativas à área."""

    nos: dict = field(default_factory=dict)
    nomes: dict = field(default_factory=dict)
    externos: set = field(default_factory=set)
    trechos: list = field(default_factory=list)
    dispositivos: dict = field(default_factory=dict)
    potencias: dict = field(default_factory=dict)
    comprimentos: dict = field(default_factory=dict)
    parametros: ParametrosContinuidade = field(default_factory=ParametrosContinuidade)


# Recebe um identificador interno de nó. Retorna o código JSON, usando externo:N para os pontos
# externos.
def codigo_no(no):
    return f"externo:{no[1]}" if isinstance(no, tuple) else no


# Entrada de dados

# Recebe o código JSON de um nó. Retorna seu identificador interno ou lança ValueError para um código
# inválido.
def ler_no(codigo):
    if eh_subestacao(codigo) or (type(codigo) is int and codigo > 0):
        return codigo
    if isinstance(codigo, str) and codigo.startswith("externo:"):
        numero = codigo.removeprefix("externo:")
        if numero.isascii() and numero.isdecimal() and int(numero) > 0:
            return "externo", int(numero)
    raise ValueError("Há um identificador de nó inválido.")


# Recebe um valor JSON, o nome do campo e os limites inferior e superior opcionais. Retorna o número
# validado ou lança ValueError.
def ler_numero_json(valor, campo, minimo=0, maximo=None):
    if (type(valor) not in (float, int) or not isfinite(valor) or valor < minimo
            or (maximo is not None and valor > maximo)):
        raise ValueError(f"Valor inválido em {campo}.")
    return valor


# Recebe o objeto JSON de um evento. Retorna o par de textos com taxa de falha e tempo de reparo.
def ler_falha(item):
    if not isinstance(item, dict):
        raise ValueError("Os parâmetros do evento de falha devem estar em um objeto JSON.")
    taxa = item.get("taxa_por_ano", "")
    reparo = item.get("reparo_h", "")
    if not isinstance(taxa, str) or not isinstance(reparo, str):
        raise ValueError("Informe a taxa e o tempo de reparo como textos no arquivo.")
    return taxa, reparo


# Recebe o par de nós em JSON, o tipo esperado e os dispositivos. Retorna o trecho correspondente ou
# None se a seleção estiver vazia.
def ler_chave(par, tipo, dispositivos):
    if par is None:
        return None
    if isinstance(par, list) and len(par) == 2:
        trecho = tuple(map(ler_no, par))
        if trecho in dispositivos and dispositivos[trecho][0] == tipo:
            return trecho
    raise ValueError(f"A chave {tipo} selecionada deve corresponder a um trecho com esse dispositivo.")


# Recebe o caminho do JSON. Valida a estrutura e retorna um Diagrama com posições relativas, topologia e
# parâmetros.
def ler_diagrama(caminho):
    """Valida o arquivo inteiro antes de disponibilizar o desenho para o editor."""
    documento = json.loads(caminho.read_text(encoding="utf-8-sig"))
    if not isinstance(documento, dict) or type(documento.get("versao")) is not int or documento["versao"] != VERSAO:
        raise ValueError("Versão de diagrama incompatível.")
    nos, trechos = documento.get("nos"), documento.get("trechos")
    continuidade = documento.get("continuidade", {})
    if not isinstance(nos, list) or not isinstance(trechos, list) or not isinstance(continuidade, dict):
        raise ValueError("O arquivo deve conter as listas de nós e trechos e os parâmetros de continuidade.")

    diagrama = Diagrama()
    for item in nos:
        if not isinstance(item, dict):
            raise ValueError("Cada nó deve estar em um objeto JSON.")
        no = ler_no(item.get("id"))
        if no in diagrama.nos:
            raise ValueError(f"O nó {codigo_no(no)} está repetido.")
        x = ler_numero_json(item.get("x"), "posição horizontal do nó", -LIMITE_POSICAO, LIMITE_POSICAO)
        y = ler_numero_json(item.get("y"), "posição vertical do nó", -LIMITE_POSICAO, LIMITE_POSICAO)
        diagrama.nos[no] = (x, y)
        if isinstance(no, tuple):
            diagrama.externos.add(no)
        if "nome" in item:
            nome = item["nome"]
            if type(no) is not int or not isinstance(nome, str) or not nome.strip() or len(nome) > 24:
                raise ValueError("O nome de um trafo deve ter de 1 a 24 caracteres.")
            diagrama.nomes[no] = nome
        if "potencia_kva" in item:
            if type(no) is not int:
                raise ValueError("A potência deve estar associada a um trafo.")
            diagrama.potencias[no] = ler_numero_json(item["potencia_kva"], "potência do trafo")

    eventos = {}
    for item in nos:
        # A falha da primeira SE fica em continuidade.falha_se. As demais SEs guardam a sua no nó.
        if "falha" in item:
            no = ler_no(item["id"])
            if not eh_subestacao(no):
                raise ValueError("Só as subestações guardam dados de falha no próprio nó.")
            eventos[no] = ler_falha(item["falha"])

    ligacoes = set()
    destinos_externos = set()
    for item in trechos:
        if not isinstance(item, dict):
            raise ValueError("Cada trecho deve estar em um objeto JSON.")
        origem, destino = ler_no(item.get("de")), ler_no(item.get("para"))
        if origem == destino or origem not in diagrama.nos or destino not in diagrama.nos:
            raise ValueError("Cada trecho deve ligar dois nós distintos e existentes.")
        if origem in diagrama.externos or destino in destinos_externos:
            raise ValueError("Um ponto externo só pode ser o destino de uma ligação.")
        if destino in diagrama.externos:
            destinos_externos.add(destino)
        trecho = (origem, destino)
        if trecho in ligacoes or (destino, origem) in ligacoes:
            raise ValueError("Há mais de um trecho entre os mesmos nós.")
        ligacoes.add(trecho)
        diagrama.trechos.append(trecho)
        if "comprimento_km" in item:
            diagrama.comprimentos[trecho] = ler_numero_json(item["comprimento_km"], "comprimento do trecho")
        if "dispositivo" in item:
            tipo, fechado = item["dispositivo"], item.get("fechado")
            if tipo not in DISPOSITIVOS or type(fechado) is not bool:
                raise ValueError("Informe o tipo e o estado de cada dispositivo.")
            diagrama.dispositivos[trecho] = (tipo, fechado)
        if "falha" in item:
            eventos[trecho] = ler_falha(item["falha"])
    if "falha_se" in continuidade:
        eventos["SE"] = ler_falha(continuidade["falha_se"])

    ts = continuidade.get("ts_h", "")
    tt = continuidade.get("tt_h", "")
    nota = continuidade.get("nota", "")
    automatico = continuidade.get("automatico", False)
    if not all(isinstance(valor, str) for valor in (ts, tt, nota)) or type(automatico) is not bool:
        raise ValueError("Os tempos, a nota e o modo de restabelecimento têm tipos inválidos.")
    diagrama.parametros = ParametrosContinuidade(
        eventos=eventos, ts=ts, tt=tt, nota_inicial=nota, automatico=automatico,
        nf=ler_chave(continuidade.get("nf"), "NF", diagrama.dispositivos),
        na=ler_chave(continuidade.get("na"), "NA", diagrama.dispositivos),
    )
    return diagrama


# Saídas

# Recebe o par de textos com taxa e reparo de um evento. Retorna o objeto JSON correspondente.
def dados_falha(evento):
    taxa, reparo = evento
    return {"taxa_por_ano": taxa, "reparo_h": reparo}


# Recebe um Diagrama com posições relativas. Retorna o dicionário com nós, trechos, dispositivos e
# parâmetros pronto para serializar.
def documento_diagrama(diagrama):
    """Converte posições, dispositivos e parâmetros em dados simples para o JSON."""
    nos = []
    for no, (x, y) in diagrama.nos.items():
        item = {"id": codigo_no(no), "x": round(x, 8), "y": round(y, 8)}
        if no in diagrama.nomes:
            item["nome"] = diagrama.nomes[no]
        if no in diagrama.potencias:
            item["potencia_kva"] = diagrama.potencias[no]
        if eh_subestacao(no) and no != "SE" and no in diagrama.parametros.eventos:
            item["falha"] = dados_falha(diagrama.parametros.eventos[no])
        nos.append(item)

    parametros = diagrama.parametros
    trechos = []
    for trecho in diagrama.trechos:
        origem, destino = trecho
        item = {"de": codigo_no(origem), "para": codigo_no(destino)}
        if trecho in diagrama.comprimentos:
            item["comprimento_km"] = diagrama.comprimentos[trecho]
        if trecho in diagrama.dispositivos:
            item["dispositivo"], item["fechado"] = diagrama.dispositivos[trecho]
        if trecho in parametros.eventos:
            item["falha"] = dados_falha(parametros.eventos[trecho])
        trechos.append(item)

    continuidade = {"ts_h": parametros.ts, "tt_h": parametros.tt, "automatico": parametros.automatico}
    if parametros.nota_inicial:
        continuidade["nota"] = parametros.nota_inicial
    if "SE" in parametros.eventos:
        continuidade["falha_se"] = dados_falha(parametros.eventos["SE"])
    for tipo, trecho in (("NF", parametros.nf), ("NA", parametros.na)):
        if trecho in diagrama.dispositivos and diagrama.dispositivos[trecho][0] == tipo:
            continuidade[tipo.lower()] = list(map(codigo_no, trecho))
    return {"versao": VERSAO, "nos": nos, "trechos": trechos, "continuidade": continuidade}


# Recebe o caminho de destino e o Diagrama. Grava o JSON em UTF-8, substitui o destino após a gravação e
# retorna None.
def gravar_diagrama(caminho, diagrama):
    """Salva em UTF-8, substituindo o arquivo de destino só após a gravação completa."""
    conteudo = json.dumps(documento_diagrama(diagrama), ensure_ascii=False, allow_nan=False, indent=2)
    arquivo = NamedTemporaryFile(mode="w", encoding="utf-8", dir=caminho.parent, delete=False)
    temporario = Path(arquivo.name)
    try:
        with arquivo:
            arquivo.write(conteudo + "\n")
        temporario.replace(caminho)
    finally:
        temporario.unlink(missing_ok=True)
