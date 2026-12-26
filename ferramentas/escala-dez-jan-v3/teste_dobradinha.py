"""Compara a escala de janeiro sem e com uma dobradinha (duas folgas seguidas) a mais para cada pessoa."""

from conferencia import cobertura_cozinha
from gerar import ler
from modelo import ABERTOS, JAN, SETORES, dom
from otimizador import resolver

base = ler()
for s in SETORES:
    if s.nome not in ("Salão", "Cozinha"):
        continue
    for com in (False, True):
        e = {**base, s.nome: resolver(s, base, 50, base, com)}
        r = e[s.nome]
        uteis = [x for x in ABERTOS if x in JAN and not dom(x)]
        if s.nome == "Salão":
            curtos = sum(sum(r[n][x] != "F" for n in r if n != "Juliana") < 5 for x in uteis)
        else:
            curtos = sum(c[0] < 7 or c[1] < 6 for c in (cobertura_cozinha(r, x) for x in uteis))
        print(s.nome, "com" if com else "sem", "dobradinha: dias curtos", curtos,
              "· dobras", sum(r[n][x] == "B" for n in r for x in JAN))
