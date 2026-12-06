# Estructura · Topohit Escritorio

Qué hay en cada carpeta de la app de escritorio y **por qué** está ahí. Base:
`clase/estructura-base.md` del repo [conocimiento](https://github.com/BorjaD-Dev/conocimiento). Si se crea, se mueve o se borra una carpeta, se cambia aquí en el
mismo commit.

Actualizado: 02/12/2026.

## Árbol

```
GolpeaTopos-Escritorio/
├── TopohitEscritorio.sln
├── instalar_librerias.bat
└── TopohitEscritorio/
    ├── Pantallas/      FormLogin, FormPrincipal, FormJugadores, FormEditarJugador, FormDetalleJugador,
    │                   FormEstadisticas, FormModos, FormBloqueos, FormCambiarContrasena, FormMetricas, Ui
    ├── Modelos/        Usuario, Partida, DificultadInfinito, EstadoDificultad, BloqueoPeticion,
    │                   ResultadoMetricas, ModelosApi
    ├── Servicios/      Api, Datos, Calculos, Cifrado, Metricas
    ├── Imagenes/       Avatares/ y demás imágenes
    ├── Python/         analisis.py, metricas_escritorio.py, requirements.txt, sesiones_simuladas.csv
    ├── Properties/     AssemblyInfo, Settings
    ├── App.config
    └── Program.cs
```

## Carpeta por carpeta

| Carpeta | Qué contiene | Por qué existe | De clase o nuestra |
| --- | --- | --- | --- |
| `Pantallas/` | Un formulario por pantalla (`FormXxx`). `FormPrincipal` es la ventana con la barra lateral que carga las demás. `Ui.cs`: colores, imágenes y estilos del Figma que se repiten en todas las pantallas | Cada pantalla en su archivo; `Ui` evita repetir el mismo estilo en cada formulario | Clase (`FormXxx`: REGLA-0486-009); `Ui` es nuestra |
| `Modelos/` | Las clases que devuelve o recibe la API (`Usuario`, `Partida`…). `ModelosApi.cs` agrupa las pequeñas | Leer el JSON de la API con tipos | Clase (en clase la carpeta es `Models`: PROC-0486-035) |
| `Servicios/Api.cs` | El `HttpClient` y un método por llamada a la API. La dirección está en `DIRECCION` | Que los formularios no hablen con la API directamente | Clase (PROC-0486-035, allí `HttpClientCicle`) |
| `Servicios/Datos.cs` | Listas `static` con los usuarios, partidas y dificultades, el usuario que ha entrado y si es modo demo. Se rellenan al hacer login desde la API (o con datos de ejemplo en modo demo) | Pedir los datos una vez y compartirlos entre pantallas, como la clase `BD` de clase | Nuestra |
| `Servicios/Calculos.cs` | Las estadísticas (resumen por dificultad) y los avisos de Seguimiento, con los criterios que cambia el admin | Que las pantallas solo pinten; los números se calculan en un sitio | Nuestra |
| `Servicios/Cifrado.cs` | Hash bcrypt de la contraseña antes de enviarla | Reto de Protección: la contraseña nunca viaja en claro | Nuestra · bcrypt va en `CODIGO-EXTERNO.md` |
| `Servicios/Metricas.cs` | Pide todas las partidas a la API, ejecuta `Python/metricas_escritorio.py` y lee el `resultado.json` y las gráficas que deja | Pestaña «Mètriques» (opcional del reto) | Nuestra · externo |
| `Imagenes/` | Avatares y demás imágenes | Recursos de la app | Clase (sin ñ ni acentos: REGLA-0486-008) |
| `Python/` | Scripts de métricas y modelo de abandono con sus librerías | El reto de Métricas se hace en Python | Nuestra (Python: módulo OPT) |
| `Properties/` | Lo crea Visual Studio | — | Visual Studio |

## Archivos sueltos importantes

| Archivo | Para qué |
| --- | --- |
| `Program.cs` | Arranque: abre `FormLogin` |
| `App.config` | Configuración de .NET Framework |
| `instalar_librerias.bat` | Instala lo que necesita Python |

## En qué se aparta de la estructura base

- El nombre del repositorio (`GolpeaTopos-Escritorio`): en proyectos nuevos, `<Proyecto>-Escritorio`.
- .NET Framework **4.8**; en clase se usa 4.7.2 (REGLA-0486-007).
- `Modelos` y `Servicios/Api.cs` en vez de `Models` y `HttpClient<Modelo>` (decisión pendiente en la estructura base).
- Falta `CODIGO-EXTERNO.md`.
