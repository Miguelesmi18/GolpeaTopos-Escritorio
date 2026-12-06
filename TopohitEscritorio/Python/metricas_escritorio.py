# =====================================================================
#  TOPOHIT · Métricas · Pantalla «Métricas» del escritorio (todos los jugadores)
#
#  QUÉ HACE: es el "puente" entre el escritorio (C#) y analisis.py.
#   1. El escritorio pide las partidas a la API (GET api/sesiones/todas), las guarda en un
#      JSON y ejecuta:   python metricas_escritorio.py <partidas.json> <carpeta_de_salida>
#   2. Este script calcula las métricas y las gráficas con las funciones de analisis.py.
#   3. Deja en la carpeta de salida las gráficas en PNG y resultado.json, que el
#      escritorio lee para pintar las tarjetas y las gráficas (Servicios/Metricas.cs).
#
#  POR QUÉ ASÍ: los cálculos se escriben una sola vez (en analisis.py) y aquí solo se
#  adaptan los datos de la API. analisis.py es una COPIA de Topohit-Android-/metricas/
#  03_analisis.py: si se cambia uno, hay que cambiar el otro.
#
#  OJO: las métricas y las gráficas salen de las partidas REALES. Pero el modelo
#  necesita muchos niños para aprender: mientras haya menos de 50 reales, se entrena con
#  las sesiones simuladas (sesiones_simuladas.csv) y la tarjeta «Modelo entrenado con» lo dice.
#  Sin textos de conclusiones en la pantalla: el reto lo prohíbe.
# =====================================================================

import os
import sys
import json

# ---------------------------------------------------------------------
# Paso 1: Pandas - Leer las partidas reales que manda el escritorio
# ---------------------------------------------------------------------
# QUÉ HACE: abre el JSON de la API, se queda con el modo Infinito y cambia los nombres de
#   las columnas (la API los da en camelCase: sessionId) a los de la tabla SESION (session_id).
# POR QUÉ: analisis.py trabaja con los nombres de la tabla SESION, igual que el CSV simulado.
#   Así las mismas funciones sirven para los datos reales y para los simulados.
import pandas as pd
import analisis

MINIMO_JUGADORES_REALES = 50
MINIMO_POR_CLASE = 5          # niños que vuelven y que no, como mínimo, para poder entrenar


def cargar_reales(ruta_json, carpeta):
    with open(ruta_json, encoding="utf-8") as archivo:
        df = pd.DataFrame(json.load(archivo))
    df = df[df["modeId"] == 3]           # solo Infinito: Historia y Contrarreloj ya no existen
    df = df.rename(columns={"sessionId": "session_id", "userId": "user_id", "dateTime": "date_time",
                            "sessionLength": "session_length", "errorsMade": "errors_made",
                            "finalScore": "final_score", "nAttempts": "n_attempts",
                            "molesEscaped": "moles_escaped", "maxCombo": "max_combo",
                            "goldenHits": "golden_hits", "avgReactionMs": "avg_reaction_ms",
                            "helpClicks": "help_clicks"})
    # Se guarda en CSV para cargarlo con analisis.cargar(), que también lo limpia
    ruta_csv = os.path.join(carpeta, "partidas_reales.csv")
    df.to_csv(ruta_csv, index=False)
    return analisis.cargar(ruta_csv)


# ---------------------------------------------------------------------
# Paso 2: ¿Hay bastantes niños reales para entrenar el modelo?
# ---------------------------------------------------------------------
# QUÉ HACE: devuelve True si hay al menos 50 niños reales y al menos 5 que vuelven y 5 que no.
# POR QUÉ: con pocos niños el modelo "aprende" casualidades, y si todos vuelven (o ninguno)
#   no hay nada que aprender. En ese caso usamos las sesiones simuladas.
def hay_bastantes(jugadores):
    vuelven = int(jugadores["returning_player"].sum())
    no_vuelven = len(jugadores) - vuelven
    return (len(jugadores) >= MINIMO_JUGADORES_REALES and vuelven >= MINIMO_POR_CLASE
            and no_vuelven >= MINIMO_POR_CLASE)


# ---------------------------------------------------------------------
# Paso 3: Preparar lo que enseña la pantalla
# ---------------------------------------------------------------------
# Título de cada gráfica en la pantalla (el nombre es el del PNG que hace analisis.py)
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


# QUÉ HACE: la lista de tarjetas de arriba de la pantalla (un número y su título).
# POR QUÉ: son las métricas derivadas y los indicadores del modelo que pide el reto.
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


# ---------------------------------------------------------------------
# Paso 4: Todo junto
# ---------------------------------------------------------------------
# QUÉ HACE: lee las partidas reales, calcula las métricas, entrena el modelo (con datos
#   reales o simulados), guarda cada gráfica en PNG y escribe resultado.json con las
#   tarjetas y, por cada gráfica, su título, su archivo y su texto de "cómo se lee".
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
# (sys.argv: el escritorio le pasa al script la ruta del JSON y la carpeta donde dejar las gráficas)
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
