# Golpea Topos · App de escritorio (Topohit)

Panel para educadoras y administradores del juego Topohit. Windows Forms (.NET Framework 4.8) que se conecta
a la Web API ([ASP.NET-Core-Web-API-Topohit](https://github.com/TankistyT80/ASP.NET-Core-Web-API-Topohit)) con `HttpClient`.

## Pantallas
- **Login**: solo entran los roles `admin` y `educador`. Si la API no responde, ofrece un modo demo con datos de ejemplo.
- **Jugadores**: lista de usuarios. El admin puede crear, editar y eliminar; el educador solo puede ver.
- **Dificultades**: vidas, aceleración y puntos para desbloquear cada dificultad de Infinito.
- **Estadísticas**: General (aciertos, errores y tiempo de reacción por dificultad) y Seguimiento (avisos por niño).
- **Detalle del jugador**: tarjetas, gráfico e historial de partidas de cada usuario.
- **Métricas**: métricas de todos los jugadores, gráficas y modelo de abandono, calculados con Python.

## Cómo arrancarla
1. Arranca la API (perfil http, puerto 5110). La dirección está en `Servicios/Api.cs` (`DIRECCION`).
2. Abre `TopohitEscritorio.sln` en Visual Studio y ejecuta.

## Cambios del 25/11/2026 · la ventana cabe en portátiles con escalado

- Las pantallas están diseñadas a 1440 × 900. En un portátil de 1920 × 1080 al 125 % (1536 × 864) la ventana no cabía en altura.
- Ahora, si no cabe, `FormPrincipal` se hace más baja (lo que deja libre la barra de tareas), el bloque del usuario de la barra
  lateral baja con ella y la pantalla activa va con **barra de desplazamiento**. Si cabe, todo sigue igual que antes.
- La rueda del ratón mueve la pantalla (`IMessageFilter`), salvo encima de una tabla con filas ocultas, que se mueve ella.
- Los avatares de Jugadores y Seguimiento ya salen bien: era la API, que no enviaba `avatarId` (arreglado en la API el 25/11).
- Probado en 1920 × 1080 al 125 %: Jugadores y Estadísticas (General) hasta abajo con la barra. La rueda no se pudo probar
  con el ratón simulado (Windows no entrega la rueda falsa); hay que comprobarla con un ratón de verdad.

## Cambios del 24/11/2026 (4) · sin Historia ni Contrarreloj

- La API y la base de datos ya no tienen Historia ni Contrarreloj (`10_quitar_historia_contrarreloj.sql`): se han
  borrado sus partidas, sus tablas y `level_reached`.
- Se quitan `Modelos/NivelHistoria.cs`, `Modelos/DificultadContrarreloj.cs`, `Api.GetNiveles`, `Api.GetContrarreloj`,
  `Api.GuardarNivel`, `SesionApi.LevelReached` y los datos de ejemplo de esos modos en el modo demo.
- **Hay que actualizar la API y el escritorio a la vez**: el escritorio anterior a este cambio no carga con la API
  nueva, porque pedía `api/modos/historia` (que ya no existe).
- Probado el 25/11: Jugadores, Estadísticas (General y Seguimiento) y Métricas con las 30 partidas de Infinito.

## Cambios del 24/11/2026 (3) · las estadísticas solo enseñan el modo Infinito

- `Datos` **solo carga las partidas de Infinito**. (Las antiguas de Historia y Contrarreloj se borraron después de la
  base de datos: ver (4).) El modo demo también tiene solo partidas de Infinito.
- **Estadísticas · General**:
  - el desplegable de modos desaparece; queda el de dificultad (todas, Fácil, Normal o Difícil);
  - las gráficas y el **resumen** son **por dificultad**, con una fila «Total».
- **Estadísticas · Seguimiento**:
  - la columna «Modo Historia» pasa a **Dificultad** (la más alta que ha jugado y su récord, o «Sin empezar»);
  - la gráfica pasa a **Progreso del grupo en Infinito** (cuántos niños han jugado cada dificultad y su récord medio);
  - el avatar de cada niño es el suyo.
- **Se quita el aviso «Atascado en un nivel»** (decisión del equipo). La columna `intentos_atascado` sigue en
  `CRITERIOS_AVISO` y se reenvía sin cambiarla, porque la API la pide al guardar los criterios.
- **Ficha del jugador**:
  - el desplegable filtra por dificultad;
  - «Se quedó en» enseña la última partida y «Ha llegado a: Difícil · récord 2340»;
  - el historial tiene la columna **Dificultad**.
- Se han quitado el código de Historia de `Calculos` (estrellas, niveles, progreso), `Partida.ModoNivelTexto`,
  `Partida.NivelNumero` y el color `Ui.Morado`.

## Cambios del 24/11/2026 (2) · pantalla Métricas (reto «Mètriques dels jocs»)

- **Barra lateral → Métricas** (`FormMetricas`). Enseña las métricas de **todos** los jugadores de Infinito y el modelo
  que predice si un niño volverá a jugar. Las de cada niño están en su tablet (Perfil → Mis estadísticas).
- Cómo funciona (`Servicios/Metricas.cs`):
  1. Pide las partidas a la API (`GET api/sesiones/todas`) y las guarda en un JSON en la carpeta temporal.
  2. Ejecuta `Python/metricas_escritorio.py`, que se copia junto al `.exe`.
  3. El script deja 8 gráficas en PNG y `resultado.json` con 15 tarjetas y, por cada gráfica, su texto de «cómo se lee»
     (sale debajo de la gráfica; sin conclusiones, como pide el reto).
  4. Haciendo clic en una gráfica se ve en grande.
- El código, los modelos y cada gráfica están explicados en `Topohit-Android-/metricas/EXPLICACION.md`.
- `Python/analisis.py` es una **copia** de `Topohit-Android-/metricas/03_analisis.py`: si se cambia uno, hay que
  cambiar el otro.
- **Datos del modelo:** las métricas y gráficas salen de las partidas **reales**. El modelo necesita muchos jugadores:
  mientras haya menos de 50 reales, se entrena con las 500 sesiones simuladas (`Python/sesiones_simuladas.csv`).
  La tarjeta «Modelo entrenado con» dice cuáles se han usado.
- **Hace falta Python** en el ordenador, con las librerías del proyecto. Lo más fácil: doble clic en
  **`instalar_librerias.bat`** (en esta carpeta): instala Python 3.13 con winget si no está, las librerías y comprueba
  que se cargan. A mano:

  ```
  cd TopohitEscritorio/Python
  python -m pip install -r requirements.txt
  ```

  Si en vuestro PC Python no se llama `python` (por ejemplo `py`), cambiad `PYTHON` en `Servicios/Metricas.cs`.
  Si falta Python o alguna librería, la pantalla lo dice.
- Archivos nuevos:
  - `Pantallas/FormMetricas.cs` y `FormMetricas.Designer.cs`;
  - `Servicios/Metricas.cs`;
  - `Modelos/ResultadoMetricas.cs`;
  - la carpeta `Python/`.

  También cambian `Api.GetTodasSesionesJson` y el botón **Métricas** de `FormPrincipal`.

## Cambios del 24/11/2026 · solo modo Infinito, puntos de desbloqueo y bloqueos del tutor
- El juego **solo tiene Infinito**. La pantalla «Modos y niveles» pasa a ser **Dificultades** (`FormModos`): una tabla
  con Fácil, Normal y Difícil donde se cambian las **vidas**, la **aceleración** y los **puntos para abrir** cada una
  (los que hay que conseguir en la anterior). La columna «Se abre con» lo explica. Fácil siempre está abierta.
  Guardar llama a `PUT api/modos/infinito/{nombre}` solo con las que han cambiado.
- **Ficha del jugador → «Bloquear dificultades»** (`FormBloqueos`, con `ShowDialog`): una casilla por dificultad,
  el motivo que verá el niño y cómo está ahora (abierta, le faltan X puntos, bloqueada por el tutor).
  Usa `GET/PUT/DELETE api/jugadores/{id}/bloqueos/{dificultad}`.
- Necesita la API del 24/11 y `07_solo_infinito.sql`. Desde (3) y (4) ya no hay partidas de Historia ni
  Contrarreloj.
- Archivos nuevos: `Pantallas/FormBloqueos.cs` (+ `.Designer.cs`), `Modelos/EstadoDificultad.cs`, `Modelos/BloqueoPeticion.cs`.

## Cambios del 19/11/2026 · avatar de cada usuario
- **Cada usuario tiene su avatar** (tabla `AVATAR`, columna `USUARIO.avatar_id`). Antes la imagen salía de la temática.
  Necesita la API nueva (`GET api/modos/avatares` y `avatarId` en `api/usuarios`) y `06_avatares.sql` en la BD.
- **Jugadores** y **Detalle del jugador** enseñan su avatar (`Ui.Avatar(avatarId)`).
- **Crear / editar usuario**: debajo de la contraseña está la fila con los 12 avatares; el elegido se marca en naranja
  y se envía como `avatarId` en el POST o el PUT. Las imágenes se crean desde el código (`CrearAvatares`), porque la lista viene de la API.
- Los 12 PNG están en `Imagenes/Avatares/` (copia de los de Android, con el mismo nombre que `AVATAR.recurso`)
  y se copian junto al .exe al compilar. Si falta alguno, sale el topo normal.
- El avatar **no depende de la temática** del usuario: cualquiera puede elegir cualquiera (solo cambia el estilo del dibujo).
- Si la API todavía no tiene `api/modos/avatares`, o en el modo demo, se usan los 12 de siempre (`Datos.AvataresPorDefecto`).

## Cambios del 17/11/2026 y por qué
- **Las pantallas son formularios en vez de UserControls** (`FormJugadores`, `FormModos`, `FormEstadisticas`, `FormDetalleJugador`).
  Se ven igual: `FormPrincipal.MostrarPantalla` mete cada formulario en el panel de la derecha con `TopLevel = false`,
  `FormBorderStyle = None` y `Dock = Fill`, y lo abre con `Show()`. Los UserControls no los hemos visto en clase; los formularios sí.
- **Educadoras y admins también juegan, y sus partidas cuentan en las estadísticas** igual que las de un niño.
  Si no han jugado nunca, no salen en Seguimiento (`Calculos.SaleEnEstadisticas`).
- **Modos y niveles: Guardar solo envía los niveles que han cambiado** y, si algo falla, dice qué nivel.
- **Archivos borrados**: pantallas antiguas que ya no se usaban (`FormPartidas`, `FormEditarNivel`, `FormEditarContrarreloj`,
  `FormEditarInfinito`, `UcPanel`, `UcPartidas` y los UserControls antiguos) y `Modelos/FilaModo`, `FilaNivel` y `FilaRevision`.
- Las imágenes de `Imagenes/` (topo normal, Halloween y Navidad) eran los avatares según la temática de cada niño.
  Ahora solo se usan si falta un PNG de `Imagenes/Avatares/`. Las usa `Properties/Resources.resx`: si se borran, el proyecto no compila.
