"""Identificação, ordem e nomes das subestações do diagrama."""


# Definições

# Recebe um identificador de nó. Retorna se ele é uma subestação: SE para a primeira e SE2, SE3, ...
# para as demais.
def eh_subestacao(no):
    if not isinstance(no, str) or not no.startswith("SE"):
        return False
    numero = no[2:]
    return numero == "" or (numero.isascii() and numero.isdecimal() and str(int(numero)) == numero
                            and int(numero) >= 2)


# Recebe o identificador de uma subestação. Retorna seu número, começando em 1.
def numero_subestacao(no):
    return 1 if no == "SE" else int(no[2:])


# Recebe o número da subestação. Retorna seu identificador interno e no JSON.
def id_subestacao(numero):
    return "SE" if numero == 1 else f"SE{numero}"


# Recebe os nós existentes. Retorna o identificador da próxima subestação livre.
def proxima_subestacao(nos):
    usados = {numero_subestacao(no) for no in nos if eh_subestacao(no)}
    numero = 1
    while numero in usados:
        numero += 1
    return id_subestacao(numero)


# Recebe um identificador de nó. Retorna a chave que ordena subestações, trafos e pontos externos.
def ordem_no(no):
    if eh_subestacao(no):
        return 0, numero_subestacao(no)
    if isinstance(no, tuple):
        return 2, no[1]
    return 1, no


# Recebe a subestação e quantas existem no diagrama. Retorna SE quando há uma só ou SE1, SE2, ...
def rotulo_subestacao(no, quantidade):
    return "SE" if quantidade == 1 else f"SE{numero_subestacao(no)}"
