# TOPOHIT · Métricas · Pantalla «Métricas» del escritorio (todos los jugadores).
#
# Las rutas de esta documentación son relativas a la carpeta de este archivo
# (GolpeaTopos-Escritorio/TopohitEscritorio/Python/).
#
# Es el "puente" entre el escritorio (C#) y ``./analisis.py``:
#     1. El escritorio pide las partidas a la API (``GET api/sesiones/todas``), las guarda
#        en un JSON y ejecuta:
#        ``python metricas_escritorio.py <partidas.json> <carpeta_de_salida>``
#     2. Este script calcula las métricas y las gráficas con las funciones de
#        ``./analisis.py``.
#     3. Deja en la carpeta de salida las gráficas en PNG y ``resultado.json``, que el
#        escritorio lee para pintar las tarjetas y las gráficas (``../Servicios/Metricas.cs``).
#
# Los cálculos se escriben una sola vez (en ``./analisis.py``) y aquí solo se adaptan los
# datos de la API.
#
# Note:
#     Las métricas y las gráficas salen de las partidas REALES, pero el modelo necesita
#     muchos niños para aprender: mientras haya menos de 50 reales, se entrena con
#     ``./sesiones_simuladas.csv`` y la tarjeta «Modelo entrenado con» lo dice. En la
#     pantalla no hay textos de conclusiones: el reto lo prohíbe.

import os
import sys
import json

import pandas as pd
import analisis

# int: Niños reales que hacen falta, como mínimo, para entrenar el modelo con datos reales.
MINIMO_JUGADORES_REALES = 50

# int: Niños que vuelven y que no, como mínimo, para poder entrenar.
MINIMO_POR_CLASE = 5


# Lee las partidas reales que manda el escritorio (paso 1, pandas).
#
# Abre el JSON de la API, se queda con el modo Infinito (``modeId == 3``: Historia y
# Contrarreloj ya no existen) y cambia los nombres de las columnas de camelCase
# (``sessionId``) a los de la tabla SESION (``session_id``), que son los que usa
# ``./analisis.py``, igual que el CSV simulado. Lo guarda en CSV para cargarlo con
# :func:`analisis.cargar`, que también lo limpia.
#
# Args:
#     ruta_json (str): Ruta del JSON con las partidas que devuelve la API.
#     carpeta (str): Carpeta de salida, donde se deja ``partidas_reales.csv``.
#
# Returns:
#     pandas.DataFrame: Las partidas reales limpias.
def cargar_reales(ruta_json, carpeta):
    with open(ruta_json, encoding="utf-8") as archivo:
        df = pd.DataFrame(json.load(archivo))
    df = df[df["modeId"] == 3]
    df = df.rename(columns={"sessionId": "session_id", "userId": "user_id", "dateTime": "date_time",
                            "sessionLength": "session_length", "errorsMade": "errors_made",
                            "finalScore": "final_score", "nAttempts": "n_attempts",
                            "molesEscaped": "moles_escaped", "maxCombo": "max_combo",
                            "goldenHits": "golden_hits", "avgReactionMs": "avg_reaction_ms",
                            "helpClicks": "help_clicks"})
    ruta_csv = os.path.join(carpeta, "partidas_reales.csv")
    df.to_csv(ruta_csv, index=False)
    return analisis.cargar(ruta_csv)


# Dice si hay bastantes niños reales para entrenar el modelo (paso 2).
#
# Con pocos niños el modelo "aprende" casualidades, y si todos vuelven (o ninguno) no
# hay nada que aprender. En ese caso se usan las sesiones simuladas.
#
# Args:
#     jugadores (pandas.DataFrame): La tabla que devuelve :func:`analisis.tabla_jugadores`.
#
# Returns:
#     bool: True si hay al menos :data:`MINIMO_JUGADORES_REALES` niños y al menos
#     :data:`MINIMO_POR_CLASE` que vuelven y otros tantos que no.
def hay_bastantes(jugadores):
    vuelven = int(jugadores["returning_player"].sum())
    no_vuelven = len(jugadores) - vuelven
    return (len(jugadores) >= MINIMO_JUGADORES_REALES and vuelven >= MINIMO_POR_CLASE
            and no_vuelven >= MINIMO_POR_CLASE)


# dict: Título de cada gráfica en la pantalla (paso 3).
#
# La clave es el nombre del PNG que hace :func:`analisis.crear_graficas`.
NOMBRES = {
    "duracion": "Duración de las partidas",
    "toques_puntos": "Toques y puntuación",
    "actividad_diaria": "Actividad diaria (DAU)",
    "abandonadas_dificultad": "Partidas dejadas a medias por dificultad",
    "partidas_por_nino": "Partidas por niño",
    "matriz_confusion": "Modelo: matriz de confusión",
    "importancias": "Modelo: importancia de las variables",
    "arbol": "Modelo: árbol de decisión",
}


# Prepara las tarjetas de arriba de la pantalla (un título y su número).
#
# Son las métricas derivadas y los indicadores del modelo que pide el reto.
#
# Args:
#     metricas (dict): Lo que devuelve :func:`analisis.metricas_derivadas`.
#     resultado (dict): Lo que devuelve :func:`analisis.entrenar_modelo`.
#     origen (str): Texto de la tarjeta «Modelo entrenado con»
#         (por ejemplo "500 jugadores simulados").
#
# Returns:
#     list[dict]: Una tarjeta por elemento, con ``titulo`` y ``valor`` (los dos texto).
def tarjetas(metricas, resultado, origen):
    return [
        {"titulo": "Jugadores", "valor": str(metricas["player_count"])},
        {"titulo": "Partidas", "valor": str(metricas["sesiones"])},
        {"titulo": "Vuelven a jugar (retention)", "valor": str(metricas["retention_rate"]) + " %"},
        {"titulo": "Solo juegan una (churn)", "valor": str(metricas["churn_rate"]) + " %"},
        {"titulo": "Duración media", "valor": str(metricas["average_session_length"]) + " s"},
        {"titulo": "DAU medio", "valor": str(metricas["dau_medio"])},
        {"titulo": "MAU medio", "valor": str(metricas["mau_medio"])},
        {"titulo": "DAU / MAU", "valor": str(metricas["dau_mau"])},
        {"titulo": "Partidas abandonadas", "valor": str(metricas["partidas_abandonadas"]) + " %"},
        {"titulo": "Ayudas por partida", "valor": str(metricas["ayudas_por_partida"])},
        {"titulo": "Modelo · accuracy", "valor": str(resultado["accuracy"])},
        {"titulo": "Modelo · precision", "valor": str(resultado["precision"])},
        {"titulo": "Modelo · recall", "valor": str(resultado["recall"])},
        {"titulo": "Modelo entrenado con", "valor": origen},
    ]


# Calcula todo lo que enseña la pantalla Métricas y lo deja en la carpeta (paso 4).
#
# Lee las partidas reales, calcula las métricas, entrena el modelo (con datos reales si
# :func:`hay_bastantes`, si no con ``./sesiones_simuladas.csv``), guarda cada gráfica en
# PNG y escribe ``resultado.json`` con las tarjetas y, por cada gráfica, su título, su
# archivo y su texto de "cómo se lee".
#
# Args:
#     ruta_json (str): Ruta del JSON con las partidas que ha descargado el escritorio.
#     carpeta (str): Carpeta donde se dejan los PNG y ``resultado.json``
#         (se crea si no existe).
def main(ruta_json, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    df = cargar_reales(ruta_json, carpeta)
    jugadores = analisis.tabla_jugadores(df)
    metricas = analisis.metricas_derivadas(df, jugadores)

    if hay_bastantes(jugadores):
        resultado = analisis.entrenar_modelo(jugadores)
        origen = str(len(jugadores)) + " jugadores reales"
    else:
        ruta_simuladas = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sesiones_simuladas.csv")
        simuladas = analisis.tabla_jugadores(analisis.cargar(ruta_simuladas))
        resultado = analisis.entrenar_modelo(simuladas)
        origen = str(len(simuladas)) + " jugadores simulados"

    graficas = []
    for nombre, fig in analisis.crear_graficas(df, jugadores, resultado):
        archivo = nombre + ".png"
        fig.savefig(os.path.join(carpeta, archivo), dpi=90, bbox_inches="tight")
        analisis.plt.close(fig)
        graficas.append({"titulo": NOMBRES[nombre], "archivo": archivo, "lectura": analisis.LECTURA[nombre]})

    datos = {"tarjetas": tarjetas(metricas, resultado, origen), "graficas": graficas}
    with open(os.path.join(carpeta, "resultado.json"), "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, indent=2)
    print("Métricas listas en " + carpeta)


# Esta parte es de información externa que no sale en los vídeos
# (sys.argv: el escritorio le pasa al script la ruta del JSON y la carpeta donde dejar las
# gráficas)
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
