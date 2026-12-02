# python experimentos.py
import json
import math
import time
from multiprocessing import Pool

from app import algoritmo_genetico

OTIMOS = {"br17": 39, "ftv33": 1286, "ftv38": 1530, "p43": 5620, "ry48p": 14422, "ft53": 6905, "ftv70": 1950}  # TSPLIB
SEMENTES = range(1, 31)


def ler_tsplib(nome):  
    n, numeros, lendo = 0, [], False
    for linha in open(f"dados/{nome}.atsp"):
        if linha.startswith("DIMENSION"):
            n = int(linha.split(":")[1])
        elif linha.startswith("EDGE_WEIGHT_SECTION"):
            lendo = True
        elif linha.strip() == "EOF":
            break
        elif lendo:
            numeros += [int(v) for v in linha.split()]
    return [[0 if i == j else numeros[i * n + j] for j in range(n)] for i in range(n)]


def joinville(n):  # pontos reais, ruas OSM
    d = json.load(open("dados/joinville31.json"))
    return [linha[:n] for linha in d["km"][:n]]


def instancia(nome):
    return joinville(int(nome[9:])) if nome.startswith("joinville") else ler_tsplib(nome)


def exato(D):  # Held-Karp
    n = len(D)
    dp = {(1 << k, k): D[0][k] for k in range(1, n)}
    for _ in range(2, n):
        novo = {}
        for (S, k), v in dp.items():
            for j in range(1, n):
                if not S & (1 << j):
                    c = v + D[k][j]
                    if c < novo.get((S | (1 << j), j), math.inf):
                        novo[(S | (1 << j), j)] = c
        dp = novo
    return min(v + D[k][0] for (S, k), v in dp.items())


def custo(rota, D):  # sentido da rota
    return sum(D[a][b] for a, b in zip(rota, rota[1:]))


def vizinho_mais_proximo(D):  # heurística gulosa
    rota, livres = [0], set(range(1, len(D)))
    while livres:
        b = min(livres, key=lambda j: D[rota[-1]][j])
        rota.append(b)
        livres.discard(b)
    return custo(rota + [0], D)


def assimetria(D):  # diferença ida e volta
    n = len(D)
    pares = [(i, j) for i in range(n) for j in range(i + 1, n)]
    dif = [abs(D[i][j] - D[j][i]) / max(1e-9, (D[i][j] + D[j][i]) / 2) for i, j in pares]
    return dict(pares_diferentes=sum(d > 1e-6 for d in dif) / len(pares), dif_media=sum(dif) / len(dif))


def rodar(tarefa):  # uma execução
    nome, modo, s, geracoes = tarefa
    D = instancia(nome)
    usar = D
    if modo == "simetrica":  # ignora o sentido
        usar = [[(D[i][j] + D[j][i]) / 2 for j in range(len(D))] for i in range(len(D))]
    t0 = time.time()
    ordem, _ = algoritmo_genetico(usar, geracoes=geracoes, semente=s)
    seg = time.time() - t0
    rota = [0] + ordem + [0]
    return dict(nome=nome, modo=modo, semente=s, geracoes=geracoes, seg=seg, rota=rota,
                km=custo(rota, D), km_inverso=custo(rota[::-1], D))


if __name__ == "__main__":
    nomes = ["joinville11", "br17", "joinville31", "ftv33", "ftv38", "p43", "ry48p", "ft53", "ftv70"]
    referencias = {}
    for n in nomes:
        D = instancia(n)
        ref = dict(n=len(D), vmp=vizinho_mais_proximo(D), entrada=custo(list(range(len(D))) + [0], D), **assimetria(D))
        if n in OTIMOS:
            ref["otimo"] = OTIMOS[n]
        elif len(D) <= 16:
            ref["otimo"] = exato(D)
        referencias[n] = ref
        print(n, ref, flush=True)
    tarefas = [(n, "assimetrica", s, 2000) for n in nomes for s in SEMENTES]
    tarefas += [(n, "assimetrica", s, 500) for n in nomes for s in SEMENTES]
    tarefas += [(n, "simetrica", s, 2000) for n in nomes for s in SEMENTES]
    with Pool(2) as pool:
        res = []
        for i, r in enumerate(pool.imap_unordered(rodar, tarefas), 1):
            res.append(r)
            if i % 50 == 0:
                print(i, len(tarefas), flush=True)
    json.dump({"referencias": referencias, "execucoes": res}, open("resultados.json", "w"))
