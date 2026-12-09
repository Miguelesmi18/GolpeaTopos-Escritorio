# TOPOHIT · Métricas · Análisis y modelo de predicción.
#
# Las rutas de esta documentación son relativas a la carpeta de este archivo
# (GolpeaTopos-Escritorio/TopohitEscritorio/Python/).
#
# La pregunta que queremos responder: ¿por qué hay niños que dejan de jugar?
#
# Qué hace, en orden:
#     1. Carga las partidas y las limpia (pandas).
#     2. Hace una tabla con una fila por niño (pandas).
#     3. Calcula las métricas derivadas: retention, churn... (pandas).
#     4. Entrena un árbol de decisión que adivina si un niño volverá a jugar
#        mirando solo su PRIMERA partida (scikit-learn).
#     5. Dibuja las gráficas (matplotlib).
#     6. Lo guarda todo en ``../../../Topohit-Android-/metricas/graficas/`` (PNG) y
#        ``../../../Topohit-Android-/metricas/graficas/metricas.json``.
#
# Quién lo usa:
#     - Nosotros, ejecutando ``../../../Topohit-Android-/metricas/03_analisis.py`` desde su
#       carpeta: ``python 03_analisis.py``.
#     - El escritorio (C#): ``./metricas_escritorio.py`` importa este archivo.
#
# Note:
#     Este archivo es una COPIA de ``../../../Topohit-Android-/metricas/03_analisis.py``
#     (allí se llama así): si se cambia uno, hay que cambiar el otro.
#
# See Also:
#     ``../../../Topohit-Android-/metricas/EXPLICACION.md``: la explicación larga
#     (modelos, cada gráfica y sus conclusiones).

import os
import json

import pandas as pd
import numpy as np

# list[str]: Columnas de la PRIMERA partida que mira el modelo para adivinar si el niño vuelve.
#
# - ``session_length``: cuánto duró la partida (s).
# - ``final_score``: puntos.
# - ``errores_por_minuto``: errores / minutos jugados (la calculamos nosotros).
# - ``help_clicks``: veces que pulsó la ayuda (?).
# - ``abandoned``: 1 si salió a medias desde la pausa.
# - ``avg_reaction_ms``: lo que tarda de media en golpear un topo (ms).
FEATURES = ["session_length",
            "final_score",
            "errores_por_minuto",
            "help_clicks",
            "abandoned",
            "avg_reaction_ms"]

# int: Duración máxima de una partida (s).
#
# Más es absurdo: la tablet se ha quedado encendida en pausa o el dato está mal guardado.
DURACION_MAXIMA = 30 * 60

# int: Errores por minuto como mucho (1 por segundo). Más es absurdo para un niño.
ERRORES_MINUTO_MAXIMO = 60


# Carga las partidas de un CSV y las limpia (paso 1, pandas).
#
# Lee el CSV (una fila = una partida) en un DataFrame y lo prepara: quita filas
# repetidas o imposibles, convierte la fecha y añade las columnas que vamos a
# necesitar. El reto pide limpiar los datos antes de analizarlos: si hay una partida
# de 0 segundos, por ejemplo, al dividir entre la duración saldría un error.
#
# Limpieza (valores vacíos, repetidos e imposibles):
#     - Sin filas a las que les falte lo básico (``dropna``).
#     - Sin partidas repetidas (el mismo ``session_id`` dos veces).
#     - Sin duraciones de 0 s o absurdas ni puntos o errores negativos.
#     - Sin más de 1 error por segundo: eso no es un niño jugando, es alguien
#       aporreando la pantalla (en el playtest hay una partida de prueba con
#       394 errores en 129 s).
#
# Columnas que añade o cambia:
#     - ``date_time`` pasa de texto a fecha, para agrupar por día y por mes
#       (``format="ISO8601"`` acepta fechas con y sin milisegundos, como llegan de la API).
#     - ``dia``: el día, sin la hora. ``mes``: el mes (2026-10, 2026-11...).
#     - ``errores_por_minuto``: 5 errores en 30 s no es lo mismo que en 3 minutos.
#       Es la variable de la "regla de frustración" del reto.
#     - ``avg_reaction_ms``: si un niño no golpea ningún topo está vacío; el modelo no
#       acepta vacíos, así que se pone la media de todos (``fillna``).
#     - ``abandoned``: de True/False a 1/0, porque el modelo solo entiende números.
#
# Args:
#     ruta_csv (str): Ruta del CSV con las partidas, con los nombres de columna
#         de la tabla SESION.
#
# Returns:
#     pandas.DataFrame: Las partidas limpias y con las columnas nuevas.
def cargar(ruta_csv):
    df = pd.read_csv(ruta_csv)

    df = df.dropna(subset=["session_id", "user_id", "date_time", "session_length",
                           "errors_made", "final_score"])
    df = df.drop_duplicates("session_id")
    df = df[(df["session_length"] > 0) & (df["session_length"] <= DURACION_MAXIMA)]
    df = df[(df["final_score"] >= 0) & (df["errors_made"] >= 0)].copy()

    df["date_time"] = pd.to_datetime(df["date_time"], format="ISO8601")
    df["dia"] = df["date_time"].dt.normalize()
    df["mes"] = df["date_time"].dt.to_period("M")

    df["errores_por_minuto"] = df["errors_made"] / (df["session_length"] / 60)
    df = df[df["errores_por_minuto"] <= ERRORES_MINUTO_MAXIMO].copy()

    df["avg_reaction_ms"] = df["avg_reaction_ms"].fillna(df["avg_reaction_ms"].mean())

    df["abandoned"] = df["abandoned"].astype(int)
    return df


# Hace una tabla con una fila por niño (paso 2, pandas).
#
# Ordena las partidas por fecha y, por cada niño (``user_id``), se queda con su
# PRIMERA partida, cuántas ha jugado y si ha vuelto. La pregunta es sobre NIÑOS, no
# sobre partidas, y el reto pide predecir si vuelve con los datos de su primera
# partida (lo único que sabemos de un niño nuevo).
#
# Args:
#     df (pandas.DataFrame): Las partidas limpias que devuelve :func:`cargar`.
#
# Returns:
#     pandas.DataFrame: Una fila por niño con su primera partida, ``sesiones``
#     (cuántas partidas tiene) y ``returning_player`` (1 si ha jugado 2 o más;
#     0 si solo una).
def tabla_jugadores(df):
    df = df.sort_values("date_time")
    partidas = df.groupby("user_id").size()
    jugadores = df.groupby("user_id").first()
    jugadores["sesiones"] = partidas
    jugadores["returning_player"] = (partidas >= 2).astype(int)
    return jugadores


# Calcula las métricas derivadas que pide el reto (paso 3, pandas).
#
# Son el "resumen" del juego que sale en las tarjetas del escritorio:
#     - ``player_count``: niños distintos.
#     - ``retention_rate``: % de niños que vuelven. ``churn_rate``: % que solo juegan una vez.
#     - DAU: niños distintos que juegan cada día (media de todos los días).
#     - MAU: lo mismo por mes. DAU/MAU: qué parte de los niños del mes juega un día
#       cualquiera (cerca de 1 = casi todos los días; cerca de 0 = de vez en cuando).
#
# Args:
#     df (pandas.DataFrame): Las partidas limpias que devuelve :func:`cargar`.
#     jugadores (pandas.DataFrame): La tabla que devuelve :func:`tabla_jugadores`.
#
# Returns:
#     dict: ``sesiones``, ``player_count``, ``returning_players``, ``retention_rate``,
#     ``churn_rate``, ``average_session_length``, ``dau_medio``, ``mau_medio``,
#     ``dau_mau``, ``partidas_abandonadas`` (%) y ``ayudas_por_partida``.
def metricas_derivadas(df, jugadores):
    dau = df.groupby("dia")["user_id"].nunique()
    mau = df.groupby("mes")["user_id"].nunique()
    player_count = len(jugadores)
    vuelven = int(jugadores["returning_player"].sum())
    return {
        "sesiones": int(len(df)),
        "player_count": int(player_count),
        "returning_players": vuelven,
        "retention_rate": round(vuelven * 100 / player_count, 2),
        "churn_rate": round((player_count - vuelven) * 100 / player_count, 2),
        "average_session_length": round(float(df["session_length"].mean()), 1),
        "dau_medio": round(float(dau.mean()), 2),
        "mau_medio": round(float(mau.mean()), 2),
        "dau_mau": round(float(dau.mean() / mau.mean()), 3),
        "partidas_abandonadas": round(float(df["abandoned"].mean() * 100), 2),
        "ayudas_por_partida": round(float(df["help_clicks"].mean()), 2),
    }


from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score

# Esta parte es de información externa que no sale en los vídeos
# (precision, recall y matriz de confusión: el PDF de Métricas los pide
#  y en el vídeo de la optativa solo sale accuracy_score)
from sklearn.metrics import precision_score, recall_score, confusion_matrix

# int: Profundidad máxima del árbol (``max_depth``): como mucho 3 preguntas seguidas.
#
# Con más, el dibujo no se lee y el árbol empieza a "memorizar" a los niños de
# entrenamiento en vez de aprender reglas.
PROFUNDIDAD = 3


# Separa X (las preguntas) e y (la respuesta) en entrenamiento (80 %) y prueba (20 %).
#
# - ``stratify=y``: las dos partes tienen la misma proporción de niños que vuelven y que no.
# - ``random_state=42``: la separación sale siempre igual, para que los números se puedan
#   repetir.
#
# Args:
#     jugadores (pandas.DataFrame): La tabla que devuelve :func:`tabla_jugadores`.
#
# Returns:
#     list: ``X_train, X_test, y_train, y_test``, en ese orden (como ``train_test_split``).
def separar(jugadores):
    X = jugadores[FEATURES]
    y = jugadores["returning_player"]
    return train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)


# Entrena el árbol de decisión que adivina si un niño volverá a jugar (paso 4, scikit-learn).
#
# Enseña al árbol a adivinar ``returning_player`` (y) a partir de las :data:`FEATURES`
# de la primera partida (X). Lo entrena con el 80 % de los niños y lo examina con el
# 20 % que no ha visto nunca.
#
# Por qué un árbol (y no regresión logística o random forest, que también se vieron en
# clase): se puede DIBUJAR y leer como preguntas de sí o no ("¿más de 4 errores por
# minuto?"), así comprobamos si ha descubierto la regla de frustración que programamos,
# que es lo que pide el reto. :func:`comparar_modelos` lo confirma: con nuestros datos
# acierta más que la regresión logística y solo 1 niño de 54 menos que el random forest.
#
# Args:
#     jugadores (pandas.DataFrame): La tabla que devuelve :func:`tabla_jugadores`.
#
# Returns:
#     dict: Con estas claves:
#         - ``modelo``: el árbol entrenado.
#         - ``accuracy``: de todos los niños de prueba, qué parte acierta.
#         - ``precision``: cuando dice "vuelve", qué parte de las veces es verdad.
#         - ``recall``: de los que vuelven de verdad, qué parte encuentra.
#         - ``matriz``: matriz de confusión
#           ``[[no vuelve bien, no vuelve mal], [vuelve mal, vuelve bien]]``.
#         - ``importancias``: cuánto usa el árbol cada variable (suman 1).
#         - ``jugadores_entrenamiento`` y ``jugadores_prueba``.
def entrenar_modelo(jugadores):
    X_train, X_test, y_train, y_test = separar(jugadores)

    modelo = DecisionTreeClassifier(max_depth=PROFUNDIDAD, random_state=42)
    modelo.fit(X_train, y_train)

    y_pred = modelo.predict(X_test)

    importancias = pd.DataFrame({"feature": FEATURES, "importancia": modelo.feature_importances_})

    return {
        "modelo": modelo,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 3),
        "precision": round(float(precision_score(y_test, y_pred)), 3),
        "recall": round(float(recall_score(y_test, y_pred)), 3),
        "matriz": confusion_matrix(y_test, y_pred),
        "importancias": importancias,
        "jugadores_entrenamiento": int(len(X_train)),
        "jugadores_prueba": int(len(X_test)),
    }


# Compara el árbol con los otros dos modelos vistos en clase.
#
# Entrena la regresión logística y el random forest con LOS MISMOS niños y compara su
# accuracy y su recall con los del árbol, para poder justificar con números por qué lo
# elegimos. A la regresión logística se le da ``max_iter=5000`` para que termine de
# aprender (si no, avisa). Solo se usa al lanzar este script, no en el escritorio.
#
# Args:
#     jugadores (pandas.DataFrame): La tabla que devuelve :func:`tabla_jugadores`.
#
# Returns:
#     dict: El nombre de cada modelo con su ``accuracy`` y su ``recall``.
def comparar_modelos(jugadores):
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier

    X_train, X_test, y_train, y_test = separar(jugadores)
    modelos = {
        "Árbol de decisión (max_depth=3)": DecisionTreeClassifier(max_depth=PROFUNDIDAD, random_state=42),
        "Regresión logística": LogisticRegression(max_iter=5000),
        "Random forest (100 árboles)": RandomForestClassifier(n_estimators=100, random_state=42),
    }
    comparacion = {}
    for nombre in modelos:
        modelo = modelos[nombre]
        modelo.fit(X_train, y_train)
        y_pred = modelo.predict(X_test)
        comparacion[nombre] = {"accuracy": round(float(accuracy_score(y_test, y_pred)), 3),
                               "recall": round(float(recall_score(y_test, y_pred)), 3)}
    return comparacion


import matplotlib

# Esta parte es de información externa que no sale en los vídeos
# (backend Agg: dibujar sin abrir ventanas; hace falta porque el escritorio ejecuta el script
# por debajo)
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.tree import plot_tree

# list[str]: Las tres dificultades del modo Infinito, en el orden en que se dibujan.
DIFICULTADES = ["Fácil", "Normal", "Difícil"]

# dict: Color de cada dificultad: verde, ámbar y rojo como un semáforo (comprobados para
# daltonismo).
COLORES = {"Fácil": "#2F7D32", "Normal": "#D98E04", "Difícil": "#A8322D"}

# str: Color de las gráficas que no separan por dificultad.
AZUL = "#3B7DD8"

# dict: Nombre en castellano de cada una de las :data:`FEATURES`, para las gráficas del modelo.
NOMBRES_FEATURES = {"session_length": "Duración (s)", "final_score": "Puntos",
                    "errores_por_minuto": "Errores por minuto", "help_clicks": "Ayudas pedidas",
                    "abandoned": "Abandonó (0/1)", "avg_reaction_ms": "Reacción (ms)"}

# dict: Texto de "qué muestra y cómo se lee" de cada gráfica, SIN conclusiones.
#
# Es el que enseña la pantalla Métricas del escritorio debajo de cada gráfica.
LECTURA = {
    "duracion": "Cada barra es un tramo de segundos; su altura, cuántas partidas duraron eso.",
    "toques_puntos": "Cada punto es una partida: a la derecha, más toques; arriba, más puntos. Verde: Fácil · ámbar: Normal · rojo: Difícil.",
    "actividad_diaria": "Cada punto es un día de clase; su altura, cuántos niños distintos jugaron ese día (DAU).",
    "abandonadas_dificultad": "De cada 100 partidas de esa dificultad, cuántas se dejan a medias desde la pausa.",
    "partidas_por_nino": "Todos los niños son el 100 %. Cada barra: % de ellos que ha jugado esas partidas (1 = no ha vuelto). Entre paréntesis, cuántos son.",
    "matriz_confusion": "Filas: lo que pasó de verdad. Columnas: lo que dijo el modelo. La diagonal son los aciertos.",
    "importancias": "Cuánto usa el árbol cada dato de la primera partida para decidir. Suman 1 entre todas.",
    "arbol": "Cada caja es una pregunta: si se cumple, a la izquierda. Azul: la mayoría vuelve; naranja: no vuelve.",
}


# Pone encima de cada barra un texto (por ejemplo "n=33").
#
# Args:
#     ejes (matplotlib.axes.Axes): Los ejes donde están las barras.
#     barras (matplotlib.container.BarContainer): Las barras que devuelve ``ejes.bar``.
#     textos (list[str]): Un texto por barra, en el mismo orden.
def etiquetas(ejes, barras, textos):
    for barra, texto in zip(barras, textos):
        ejes.text(barra.get_x() + barra.get_width() / 2, barra.get_height() + 2, texto,
                  ha="center", fontsize=9, color="#333333")


# Dibuja las 8 gráficas del informe (paso 5, matplotlib).
#
# Cada gráfica responde a UNA pregunta del reto; el evaluador pidió "menos pero
# mejor". Las conclusiones solo van aquí y en
# ``../../../Topohit-Android-/metricas/EXPLICACION.md``: el reto prohíbe ponerlas
# en la pantalla «Mètriques», donde solo sale el texto de :data:`LECTURA`.
#
# Gráficas (nombre, qué muestra y conclusión):
#     1. ``duracion`` (histograma): ¿cómo se distribuyen los datos? Eje X = segundos
#        (en tramos); eje Y = partidas. Conclusión (67 partidas reales): duran de 1 s
#        a algo más de 3 minutos, media de 75 s y la mitad por debajo de 52 s: partidas
#        cortas, a la medida de un niño de Infantil.
#     2. ``toques_puntos`` (dispersión): ¿hay correlaciones? Cada punto es una partida;
#        eje X = toques (``n_attempts`` = aciertos + errores); eje Y = puntos; color =
#        dificultad. Conclusión: a más toques, más puntos (correlación de 0,91). Con 67
#        partidas aún no se nota que en Difícil cada toque valga más (15,2 puntos por
#        toque en Fácil, 14,1 en Normal y 15,3 en Difícil).
#     3. ``actividad_diaria`` (líneas): ¿cómo evoluciona la actividad? Eje X = días de
#        clase; eje Y = niños distintos que juegan (DAU). No se dibujan las partidas por
#        día porque salía la misma línea. Conclusión: juega 1 niño casi todos los días
#        (pruebas del equipo); los picos de 3 a 5 son los playtest (10-11/11, 25/11, 1/12
#        y 4/12). DAU/MAU = 0,19.
#     4. ``abandonadas_dificultad`` (barras): ¿en qué punto abandonan? % de partidas
#        dejadas a medias por dificultad, siempre de 0 a 100 % para no exagerar.
#        Conclusión: se abandona poco: 17 % en Fácil, 12 % en Normal y 0 % en Difícil;
#        más en Fácil porque ahí están los que acaban de empezar.
#     5. ``partidas_por_nino`` (barras): la pregunta principal. Niños según las partidas
#        jugadas (1, 2, 3, 4 y "5 o más"); el total es el 100 %. La barra "1" es el churn.
#        Conclusión: 3 de 20 niños (15 %) no volvieron; casi todos son compañeros que
#        prueban el juego, así que el abandono lo estudia el modelo con datos simulados.
#     6. ``matriz_confusion``: ¿acierta el modelo? Filas = lo que pasó; columnas = lo que
#        dijo el modelo; la diagonal son los aciertos. Conclusión: acierta casi 9 de cada
#        10 solo con la primera partida.
#     7. ``importancias``: ¿ha descubierto la regla? Cuánto usa el árbol cada dato (suman
#        1). Conclusión: errores por minuto (0,79) y ayudas (0,15), las dos variables de
#        la regla de frustración.
#     8. ``arbol``: cómo decide. Sí = izquierda, No = derecha; azul = la mayoría vuelve,
#        naranja = no. Conclusión: la primera pregunta es "¿errores por minuto ≤ 3,97?"
#        (la regla programada son 4) y la segunda "¿ayudas ≤ 1,5?" (la regla son 2).
#
# Args:
#     df (pandas.DataFrame): Las partidas limpias que devuelve :func:`cargar`.
#     jugadores (pandas.DataFrame): La tabla que devuelve :func:`tabla_jugadores`.
#     resultado (dict): El modelo que devuelve :func:`entrenar_modelo`.
#
# Returns:
#     list[tuple[str, matplotlib.figure.Figure]]: Parejas (nombre, figura). El nombre
#     es la clave de :data:`LECTURA` y el nombre del PNG.
def crear_graficas(df, jugadores, resultado):
    graficas = []

    fig = plt.figure(figsize=(8, 5))
    plt.hist(df["session_length"], bins=20, color=AZUL, edgecolor="white")
    plt.xlabel("Duración de la partida (segundos)")
    plt.ylabel("Partidas")
    plt.title("¿Cuánto dura una partida?")
    graficas.append(("duracion", fig))

    fig = plt.figure(figsize=(8, 5))
    for dificultad in DIFICULTADES:
        filas = df[df["difficulty"] == dificultad]
        plt.scatter(filas["n_attempts"], filas["final_score"], alpha=0.5, s=25, color=COLORES[dificultad])
    plt.xlabel("Toques en la partida (aciertos + errores)")
    plt.ylabel("Puntuación final")
    plt.xlim(left=0)
    plt.ylim(bottom=0)
    plt.title("¿Más toques dan más puntos?")
    graficas.append(("toques_puntos", fig))

    dau = df.groupby("dia")["user_id"].nunique()
    fig = plt.figure(figsize=(10, 4.5))
    plt.plot(dau.index, dau.values, marker="o", markersize=4, color=AZUL, linewidth=2)
    plt.xlabel("Día")
    plt.ylabel("Niños que juegan ese día (DAU)")
    plt.ylim(bottom=0)
    plt.title("¿Cuántos niños juegan cada día?")
    fig.autofmt_xdate()
    graficas.append(("actividad_diaria", fig))

    abandonadas = (df.groupby("difficulty")["abandoned"].mean() * 100).reindex(DIFICULTADES).fillna(0)
    partidas = df.groupby("difficulty").size().reindex(DIFICULTADES).fillna(0)
    fig, ejes = plt.subplots(figsize=(8, 5))
    barras = ejes.bar(DIFICULTADES, abandonadas.values, color=[COLORES[d] for d in DIFICULTADES])
    etiquetas(ejes, barras, [str(round(v)) + " %  (de " + str(int(n)) + ")" for v, n in zip(abandonadas, partidas)])
    ejes.set_ylim(0, 100)
    ejes.set_ylabel("% de partidas dejadas a medias")
    ejes.set_title("¿En qué dificultad se dejan las partidas a medias?")
    graficas.append(("abandonadas_dificultad", fig))

    partidas_nino = jugadores["sesiones"].clip(upper=5)
    grupos = [1, 2, 3, 4, 5]
    ninos = partidas_nino.value_counts().reindex(grupos, fill_value=0)
    total = len(jugadores)
    porcentaje = ninos * 100 / total
    fig, ejes = plt.subplots(figsize=(8, 5))
    barras = ejes.bar(["1 (no vuelve)", "2", "3", "4", "5 o más"], porcentaje.values, color=AZUL)
    etiquetas(ejes, barras, [str(round(v)) + " %  (" + str(n) + ")" for v, n in zip(porcentaje, ninos)])
    ejes.set_ylim(0, 100)
    ejes.set_xlabel("Partidas jugadas en total")
    ejes.set_ylabel("% del total de niños")
    ejes.set_title("¿Cuántas partidas juega cada niño? (total: " + str(total) + " niños = 100 %)")
    graficas.append(("partidas_por_nino", fig))

    matriz = resultado["matriz"]
    fig = plt.figure(figsize=(5.5, 5))
    plt.imshow(matriz, cmap="Blues")
    for fila in range(2):
        for columna in range(2):
            color = "black"
            if matriz[fila][columna] > matriz.max() / 2:
                color = "white"
            plt.text(columna, fila, str(matriz[fila][columna]), ha="center", va="center",
                     fontsize=18, color=color)
    plt.xticks([0, 1], ["No vuelve", "Vuelve"])
    plt.yticks([0, 1], ["No vuelve", "Vuelve"])
    plt.xlabel("Lo que dice el modelo")
    plt.ylabel("Lo que pasó de verdad")
    plt.title("Modelo: aciertos y fallos")
    graficas.append(("matriz_confusion", fig))

    importancias = resultado["importancias"].sort_values("importancia")
    fig = plt.figure(figsize=(8, 5))
    plt.barh([NOMBRES_FEATURES[f] for f in importancias["feature"]], importancias["importancia"], color=AZUL)
    plt.xlim(0, 1)
    plt.xlabel("Importancia (0 a 1)")
    plt.title("Modelo: ¿qué datos usa para decidir?")
    graficas.append(("importancias", fig))

    fig = plt.figure(figsize=(16, 8))
    plot_tree(resultado["modelo"], feature_names=[NOMBRES_FEATURES[f] for f in FEATURES],
              class_names=["No vuelve", "Vuelve"], filled=True, rounded=True, fontsize=10,
              impurity=False)
    plt.title("Modelo: el árbol de decisión (Sí = izquierda, No = derecha)", fontsize=14)
    graficas.append(("arbol", fig))

    return graficas


# Enseña cómo son los datos antes de limpiarlos y después los carga.
#
# Lo pide el reto: columnas, tipos y valores vacíos (``info``), resumen de cada número
# (``describe``) y las primeras filas (``head``). Después llama a :func:`cargar` y dice
# cuántas partidas quedan tras la limpieza.
#
# Args:
#     ruta_csv (str): Ruta del CSV con las partidas.
#
# Returns:
#     pandas.DataFrame: Las partidas limpias.
def inspeccionar(ruta_csv):
    crudo = pd.read_csv(ruta_csv)
    crudo.info()
    print(crudo.describe())
    print(crudo.head())
    df = cargar(ruta_csv)
    print(ruta_csv + ": " + str(len(crudo)) + " partidas al cargar, " + str(len(df)) + " después de limpiar")
    return df


# Ejecuta los pasos 1 a 5 y guarda las gráficas y los números (paso 6).
#
# Guarda las gráficas en ``../../../Topohit-Android-/metricas/graficas/*.png`` y los
# números en ``../../../Topohit-Android-/metricas/graficas/metricas.json`` (si se ejecuta
# desde ``../../../Topohit-Android-/metricas/``), y enseña por pantalla la comparación de
# modelos. Así tenemos las imágenes para la presentación y los números para
# ``../../../Topohit-Android-/metricas/EXPLICACION.md``. Es lo mismo que hace la pantalla
# Métricas del escritorio.
#
# De dónde sale cada cosa:
#     - Métricas y gráficas: las partidas REALES de la base de datos
#       (``../../../Topohit-Android-/metricas/datos/playtest.csv``, que descarga
#       ``../../../Topohit-Android-/metricas/01_playtest.py`` de la API).
#     - Modelo: las sesiones SIMULADAS
#       (``../../../Topohit-Android-/metricas/datos/sesiones_simuladas.csv``). Con 20 niños
#       reales no puede aprender, y el reto pide simular de 200 a 500 sesiones.
#
# Args:
#     ruta_reales (str): Ruta del CSV con las partidas reales.
#     ruta_simuladas (str): Ruta del CSV con las sesiones simuladas.
def guardar_todo(ruta_reales, ruta_simuladas):
    df = inspeccionar(ruta_reales)
    jugadores = tabla_jugadores(df)
    metricas = metricas_derivadas(df, jugadores)

    simuladas = tabla_jugadores(inspeccionar(ruta_simuladas))
    resultado = entrenar_modelo(simuladas)
    comparacion = comparar_modelos(simuladas)

    os.makedirs("graficas", exist_ok=True)
    for nombre, fig in crear_graficas(df, jugadores, resultado):
        fig.savefig("graficas/" + nombre + ".png", dpi=100, bbox_inches="tight")
        plt.close(fig)

    modelo = {}
    for clave in ["accuracy", "precision", "recall", "jugadores_entrenamiento", "jugadores_prueba"]:
        modelo[clave] = resultado[clave]
    modelo["matriz"] = resultado["matriz"].tolist()
    modelo["importancias"] = {}
    for _, fila in resultado["importancias"].iterrows():
        modelo["importancias"][fila["feature"]] = round(float(fila["importancia"]), 3)

    datos = {"metricas": metricas, "modelo": modelo, "comparacion_modelos": comparacion,
             "datos": {"metricas_y_graficas": "partidas reales (" + ruta_reales + ")",
                       "modelo": "sesiones simuladas (" + ruta_simuladas + ")"}}
    with open("graficas/metricas.json", "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)

    print(json.dumps(datos, ensure_ascii=False, indent=2))
    print("Guardado: graficas/*.png y graficas/metricas.json")


# Esta parte es de información externa que no sale en los vídeos
# (__main__: lo de dentro solo se ejecuta al lanzar este archivo con python; cuando el
#  escritorio lo importa con "import analisis", no se ejecuta)
if __name__ == "__main__":
    guardar_todo("datos/playtest.csv", "datos/sesiones_simuladas.csv")
