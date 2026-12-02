# streamlit run app.py
import math
import random

import numpy as np
import pydeck as pdk
import requests
import streamlit as st



def matriz_distancias(pts):  # ida diferente da volta   
    try:
        coords = ";".join(f"{lng},{lat}" for lat, lng in pts)
        r = requests.get(f"https://router.project-osrm.org/table/v1/driving/{coords}",
                         params={"annotations": "distance"}, timeout=30).json()
        return (np.array(r["distances"]) / 1000).tolist()
    except Exception:  # sem internet
        def reta(a, b):
            la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
            h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
            return 2 * 6371 * math.asin(math.sqrt(h)) * 1.3
        return [[reta(a, b) for b in pts] for a in pts]


class Beetle:  # besouro = rota
    def __init__(self, genes, custo):
        self.genes = genes  # genoma
        self.custo = custo  # km da rota
        self.fit = 0.0

    def __repr__(self):
        return str(self.fit)


def decodificar(genes):  # genes rota
    return [int(i) + 1 for i in np.argsort(genes)]


#######Primeiro Bloco######
def createBeetle(n, avaliar):  # rota aleatória
    genes = [random.random() for _ in range(n)]
    return Beetle(genes, avaliar(genes))


def initialPop(size, n, avaliar):  # população inicial
    return [createBeetle(n, avaliar) for _ in range(size)]


########Segundo Bloco######
def fit(population):  # fitness janelado
    pior = max(b.custo for b in population)
    for b in population:
        b.fit = pior - b.custo


def roleta(population):  # sorteio proporcional
    pesos = [b.fit for b in population]
    if sum(pesos) == 0:  
        return random.choice(population)
    return random.choices(population, weights=pesos, k=1)[0]


def GenRoulette(population, avaliar):  # seleção roleta
    pai2 = roleta(population)
    pai1 = roleta(population)
    for _ in range(10):  # pais diferentes
        if pai1 is not pai2:
            break
        pai1 = roleta(population)
    return Breed(pai1, pai2, avaliar)


def Breed(pai1, pai2, avaliar):  # cruzamento
    genes = [pai1.genes[i] if i % 2 == 0 else pai2.genes[i] for i in range(len(pai1.genes))]
    return mutation(Beetle(genes, avaliar(genes)), avaliar)


def mutation(son, avaliar):  # mutação 10%
    if random.random() < 0.10:
        i = random.randrange(len(son.genes))
        son.genes[i] = min(1.0, max(0.0, son.genes[i] + random.uniform(-1, 1)))
        son.custo = avaliar(son.genes)
    return son


def Generation(population, size, avaliar):  # nova geração
    fit(population)
    NewPopulation = [min(population, key=lambda b: b.custo)]  # elitismo
    while len(NewPopulation) < size:
        NewPopulation.append(GenRoulette(population, avaliar))
    return NewPopulation


def algoritmo_genetico(D, size=50, geracoes=2000, semente=42):
    random.seed(semente)  # seed fixa
    n = len(D) - 1

    def avaliar(genes):  # km da volta
        rota = [0] + decodificar(genes) + [0]
        return sum(D[a][b] for a, b in zip(rota, rota[1:]))  # sentido da rota

    Population = initialPop(size, n, avaliar)
    for _ in range(geracoes):
        Population = Generation(Population, size, avaliar)
    melhor = min(Population, key=lambda b: b.custo)  # melhor besouro
    return decodificar(melhor.genes), melhor.custo


def mostrar_rota(titulo, rota, D, pts, nomes):  # km, lista e mapa
    km = sum(D[a][b] for a, b in zip(rota, rota[1:]))
    volta = sum(D[b][a] for a, b in zip(rota, rota[1:]))  # sentido inverso
    st.subheader(f"{titulo}: {km:.1f} km")
    st.write(f"A mesma rota no sentido inverso: {volta:.1f} km")
    for i, p in enumerate(rota):
        st.write(f"{i}. {nomes[p]}")

    try:  # traçado pelas ruas
        coords = ";".join(f"{pts[p][1]},{pts[p][0]}" for p in rota)
        r = requests.get(f"https://router.project-osrm.org/route/v1/driving/{coords}",
                         params={"overview": "full", "geometries": "geojson"}, timeout=30).json()
        caminho = r["routes"][0]["geometry"]["coordinates"]
    except Exception:  # traçado em reta
        caminho = [[pts[p][1], pts[p][0]] for p in rota]

    marcadores = [{"lon": pts[p][1], "lat": pts[p][0], "num": str(i)} for i, p in enumerate(rota[:-1])]
    st.pydeck_chart(pdk.Deck(
        map_provider="carto", map_style=pdk.map_styles.CARTO_ROAD,  # mapa da cidade
        initial_view_state=pdk.ViewState(latitude=pts[0][0], longitude=pts[0][1], zoom=11.5),
        layers=[
            pdk.Layer("PathLayer", [{"path": caminho}], get_path="path",  # trajeto
                      get_color=[42, 111, 176], width_min_pixels=4),
            pdk.Layer("ScatterplotLayer", marcadores, get_position="[lon, lat]",  # pontos
                      get_fill_color=[209, 73, 91], radius_min_pixels=13),
            pdk.Layer("TextLayer", marcadores, get_position="[lon, lat]", get_text="num",  # número
                      get_color=[255, 255, 255], get_size=16),
        ],
    ))


def tela():
    st.title("Rota mais curta")
    texto = st.text_area(
        "Pontos",
        label_visibility="collapsed",
        height=260,
        value="""Origem, -26.3044, -48.8487
Costa e Silva, -26.2789, -48.8735
Glória, -26.2926, -48.8679
América, -26.2896, -48.8452
Bom Retiro, -26.2712, -48.8505
Saguaçu, -26.2905, -48.8271
Iririú, -26.2860, -48.8125
Itaum, -26.3370, -48.8270
Guanabara, -26.3200, -48.8300
Petrópolis, -26.3450, -48.8550
Anita Garibaldi, -26.3150, -48.8640""",
    )

    if st.button("Calcular"):
        nomes, pts = [], []
        for linha in texto.strip().splitlines():  # lê os pontos
            nome, lat, lng = [p.strip() for p in linha.rsplit(",", 2)]
            nomes.append(nome)
            pts.append((float(lat), float(lng)))

        D = matriz_distancias(pts)
        ordem, km = algoritmo_genetico(D)  # otimização

        mostrar_rota("Rota otimizada", [0] + ordem + [0], D, pts, nomes)
        mostrar_rota("Rota na ordem do texto", list(range(len(pts))) + [0], D, pts, nomes)  # ordem digitada


if st.runtime.exists():
    tela()
