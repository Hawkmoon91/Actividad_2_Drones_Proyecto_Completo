# Actividad 2. Planificación multiobjetivo de rutas de drones

**Autor:** Juan Parrales Amuedo. Asignatura: Diseño Avanzado de Algoritmos.

## Consultar los resultados

- **En vivo con Python 3.10 o posterior**. En Windows, abre `VER_EN_VIVO.cmd`. En cualquier sistema, ejecuta `python visualizar_resultados.py --live` desde la carpeta del proyecto. Se abre una página local en el navegador. Mantén la terminal abierta y pulsa Ctrl+C para terminar.
- **Sin Python**. Abre `ABRIR_RESULTADOS.html` para consultar la última copia generada. Si ejecutas de nuevo `python run.py`, recarga la página para ver las mediciones nuevas.

El modo en vivo comprueba cada 1,5 segundos los cambios en `results/runs.json`, las instancias y los datos del entorno. Recalcula las métricas y regenera el panel y `results/resumen_legible.csv`. Si la lectura falla, conserva la última vista válida y muestra un aviso. El HTML descargado por separado es una copia estática. Los cambios locales no se publican automáticamente en GitHub.

La fuente de mediciones es `runs.json`. Los ficheros `summary.json`, `normalization.json` y los CSV son productos derivados. Editarlos por separado no cambia el panel. Para otros resultados, usa `python visualizar_resultados.py --live --results otra_carpeta` y, si corresponde, indica los archivos de instancia con `--instances`. Para actualizar las figuras SVG independientes y el resto de informes experimentales, ejecuta `python run.py`. El Word y el PDF se mantienen como documentos de la entrega.

El panel permite:

- Comparar tiempo, memoria, hipervolumen y diversidad para 10, 15, 20 y 25 destinos, con medias y desviaciones estándar.
- Distinguir resultados certificados de búsquedas B&B que alcanzaron el límite.
- Elegir una réplica y seleccionar puntos de Pareto para ver la ruta correspondiente.
- Explorar A, B y C en el ejemplo certificado de diez destinos y entender qué se gana y qué se sacrifica.
- Ver zonas no-fly, zonas sensibles, cargadores y recargas usadas, además del nivel de batería durante todo el recorrido.
- Consultar las tres gráficas exigidas en el enunciado y descargar gráficos SVG o datos CSV.

El archivo autónomo está en `results/panel_resultados.html`; también puede copiarse o compartirse por separado. Los mapas son sintéticos y los resultados proceden del experimento, no de una simulación animada o de datos inventados para la interfaz.

Para actualizar el panel usando las mediciones guardadas, sin repetir las búsquedas:

```bash
python visualizar_resultados.py
```

Para generar nuevos experimentos y su panel automáticamente:

```bash
python run.py
```

El CSV `results/resumen_legible.csv` tiene encabezados en español, separador `;` y números con coma decimal para importarlo en Excel. Los JSON y CSV originales conservan todos los detalles científicos. La selección de rutas muestra una réplica concreta; no mezcla las cinco como si fueran una sola ejecución.

Implementación de tres enfoques sobre el mismo grafo dirigido: branch-and-bound multiobjetivo, inserción geométrica en el grafo de visibilidad y simulated annealing multipeso con archivo Pareto. Se entregan cuatro instancias, resultados medidos de cinco réplicas, gráficas SVG, pruebas automatizadas y una memoria de siete páginas.

## Ejecutar

Requiere Python 3.10 o posterior. El núcleo y las gráficas SVG usan solo la biblioteca estándar. Comprobado con la versión registrada en `results/environment.json`.

```bash
python run.py
```

El comando genera las instancias si faltan, ejecuta las 60 pruebas experimentales (4 tamaños × 3 técnicas × 5 réplicas) y escribe `results/`. Puede tardar más en otro ordenador. B&B usa un límite de 5 s por ejecución, que incluye su inicialización geométrica. Un proceso independiente mide cada réplica. El tiempo excluye la creación del proceso, las importaciones y la elaboración de informes, e incluye la lectura JSON, el grafo de visibilidad y la búsqueda.

```bash
python run.py --instance instances/N10.json --replicas 5 --output results_custom
python run.py --instance instances/N10.json --bb-seconds 0 --replicas 1 --output exact_N10
python -m unittest discover -s tests -v
python verify_results.py
```

`--bb-seconds 0` elimina el límite y solo termina al agotar el árbol; para N grandes puede ser inabordable. Los argumentos `--attempts 160` y `--iterations 24000` controlan los intentos geométricos y las propuestas SA. Una salida vacía indica que la heurística no halló una ruta, no demuestra que la instancia sea infactible. Solo B&B agotado puede certificarlo.

## Estructura

```text
exact_bb/          Búsqueda exacta, cotas y etiquetas de batería
geo_heuristic/     Inserción visible multiarranque
metaheuristic/     Simulated annealing multipeso
common/           Geometría, modelo, Pareto, métricas y SVG
instances/        N10.json, N15.json, N20.json y N25.json
tests/            Oráculos exhaustivos, batería, geometría y métricas
results/          Resultados originales, CSV, entorno y figuras
results/panel_resultados.html  Panel interactivo autónomo
docs/             Memoria PDF y correspondencia con los apuntes
run.py            Comando único de experimentación
visualizar_resultados.py  Regenerar el panel sin ejecutar optimizadores
ABRIR_RESULTADOS.html  Acceso directo al panel del proyecto extraído
generate_instances.py  Generador determinista y testigos de factibilidad
verify_results.py Validación de todas las soluciones guardadas
build_report.py   Generador opcional de la memoria PDF
```

## Modelo y decisiones explícitas

- N cuenta **destinos**; hay N+1 vértices al añadir el hub 0. Cada destino se visita una sola vez. Una parte de los destinos ofrece recarga, que puede utilizarse o no en esa visita. No hay estaciones independientes ni visitas repetidas: esta elección evita contradecir el circuito Hamiltoniano pedido. Los índices de los destinos son sus posiciones (1 a N); `id` es descriptivo.
- Cada arco representa un vuelo rectilíneo visible. Si cruza o toca un polígono no-fly cerrado, no existe. No se crean puntos de rodeo ni se contraen caminos que atraviesen otros destinos. Un obstáculo puede obligar a cambiar el orden o hacer imposible un circuito.
- Distancia euclídea; riesgo sintético = 0,02 × distancia + suma de longitud del tramo dentro de cada disco sensible × su peso. Las zonas sensibles admiten vuelo; los polígonos no-fly lo prohíben. El riesgo es un índice académico, no una probabilidad de accidente.
- Energía dirigida = techo(distancia × [1 + wind × desplazamiento_x/distancia]). El viento provoca consumos distintos según el sentido. Capacidad B=120 en las instancias entregadas. Recarga completa e instantánea; consumo positivo e independiente de la carga. No se cuenta la carga inicial ni la llegada final al hub.
- Distancia y riesgo de cada arco se redondean a 10⁻⁶ unidades y se acumulan como enteros de punto fijo; la dominancia y las cotas se comparan exactamente. Así no se duplican puntos por el orden de las sumas en coma flotante. Las salidas se convierten a unidades legibles. El error máximo de cuantización por circuito es (N+1) × 0,5 × 10⁻⁶ por objetivo, sin incluir el error de evaluación geométrica. B&B es exacto para este modelo cuantizado.
- Los tres objetivos que se minimizan son distancia, riesgo y número de paradas de recarga. El consumo es una restricción de recurso; no se confunde con el tercer objetivo.
- Un archivo externo conserva todos los vectores no dominados encontrados, con un representante por vector. La opción de frontera de Pareto cumple la alternativa del enunciado; **no se presenta SA como una implementación de NSGA-II**.
- Las instancias son sintéticas y anidadas; no hay una muestra de ciudades ni datos operativos reales. Diez anclas periféricas evitan destinos aislados; los quince puntos adicionales se generan en una banda exterior con semilla fija. Tres polígonos permanecen constantes. La factibilidad se comprueba con un testigo que los optimizadores no consultan.

## Formato JSON

```json
{
  "name": "ejemplo",
  "hub": {"xy": [50, 50]},
  "destinations": [
    {"id": 1, "xy": [10, 50], "charger": true},
    {"id": 2, "xy": [12, 70], "charger": false}
  ],
  "no_fly": [[[25, 28], [39, 28], [39, 40], [25, 40]]],
  "sensitive": [{"center": [45, 47], "radius": 18, "weight": 2.8}],
  "battery_capacity": 120,
  "wind": 0.28,
  "scales": [1000, 1000, 30]
}
```

Los pesos vectoriales se derivan de las coordenadas y los parámetros anteriores. Las escalas fijas guían las ponderaciones de búsqueda; no son las usadas posteriormente para normalizar las métricas. Los cuatro datasets cumplen N=10,15,20,25 y tres polígonos. El ejemplo mínimo ilustra el formato, no sustituye al dataset obligatorio.

## Exactitud y cotas

En un estado (último destino, conjunto pendiente, prefijo) se conservan etiquetas no dominadas (recargas, energía restante). Menos recargas y más batería dominan una etiqueta peor, porque dejan las mismas continuaciones disponibles. Cada llegada a un cargador genera dos opciones: continuar o recargar completamente.

Para cada uno de distancia, riesgo y energía, la suma de mínimos arcos salientes y la suma de mínimos entrantes son relajaciones: todo sufijo Hamiltoniano debe elegir un arco de cada origen y de cada destino de ese subproblema. Su máximo es una cota inferior. La recarga se acota suponiendo que puede hacerse en cualquier punto. Solo se poda si un vector factible conocido cubre esa cota. Las ponderaciones solo ordenan la expansión; no descartan puntos Pareto no soportados.

`info.status=complete` acredita el agotamiento del árbol para ese modelo. `time_limit` deja una frontera aproximada sin garantía de optimalidad ni brecha certificada. No debe interpretarse como una solución exacta. La búsqueda exhaustiva se contrasta con todas las permutaciones de tres problemas de seis destinos; la planificación de batería se contrasta con un oráculo de programación dinámica independiente.

## Métricas y comparación

- `time_s`: tiempo de pared de cada ejecución con `perf_counter`. Se publican media y desviación estándar muestral de cinco réplicas. Las semillas 101–105 están emparejadas entre técnicas.
- `peak_rss_mib`: pico RSS total de un proceso nuevo, incluyendo el intérprete y el grafo. En Windows se usa `PeakWorkingSetSize`; en Unix, `ru_maxrss`. MiB=2²⁰ bytes. La tabla incluye media, desviación y máximo observado. No es memoria incremental exclusiva del algoritmo.
- Una normalización min/max común a las quince salidas de cada instancia (3 técnicas × 5 réplicas) permite comparar técnicas en ese tamaño. Se guardan los límites en `normalization.json`. Si un objetivo es constante se usa denominador 1 y su valor normalizado es 0. No se comparan volúmenes absolutos entre ciudades distintas.
- HV3 = volumen exacto dominado en distancia, riesgo y recargas normalizados, respecto a (1,1;1,1;1,1). HV2 se publica también como proyección distancia-riesgo. No se pierde el tercer objetivo en el análisis principal.
- Diversidad = media de la distancia euclídea normalizada de todos los pares de vectores del archivo. Para menos de dos puntos, `null`. Mayor separación puede indicar cobertura amplia, pero también huecos; no equivale por sí misma a mayor calidad.
- La razón de HV respecto a la unión no dominada observada permite contextualizar la calidad; esa unión **no es el frente óptimo conocido** cuando no existe certificado. Los gráficos de fronteras muestran solo la semilla 101, con el número de recargas codificado por el radio; no mezclan las cinco réplicas como una sola salida.
- Todos parten de su propio cálculo geométrico con la misma semilla e intentos. El SA incluye ese coste y retiene sus soluciones. Se comparan configuraciones de trabajo publicadas, **no presupuestos temporales iguales**; el ranking no demuestra superioridad general de un método.

## Memoria y fuentes

La memoria está en `docs/Actividad_2_Drones_Juan_Parrales.docx`, con copia PDF de siete páginas. El panel complementa esa memoria y permite explorar las mismas mediciones. Los PDF facilitados son la fuente principal. Hay discrepancias entre los títulos y parte de sus contenidos; `docs/FUENTES.md` identifica las páginas realmente utilizadas. Solo se añade una referencia primaria complementaria para el indicador de hipervolumen.

Para generar un PDF a partir de las mediciones con el generador base, opcionalmente:

```bash
python -m pip install -r requirements-report.txt
python build_report.py
```

El núcleo y el panel no requieren instalar este paquete. Se usa ReportLab exclusivamente para generar el PDF base; las figuras SVG, el panel y los experimentos no lo importan. La edición de presentación del Word se entrega como documento editable y no se sobrescribe al ejecutar el programa.

## Repositorio y actualización

Repositorio del trabajo: https://github.com/Hawkmoon91/Actividad_2_Drones_Proyecto_Completo.

Para actualizarlo, subir el contenido de esta carpeta al repositorio, incluyendo `common/dashboard.py`, `common/dashboard_template.html`, `visualizar_resultados.py`, `ABRIR_RESULTADOS.html`, `run.py` y el panel generado. El navegador de archivos de GitHub puede mostrar el código del HTML: para usar el panel, descargarlo y abrirlo en el navegador.

El panel es una herramienta adicional de consulta. La entrega académica mantiene la memoria PDF de hasta siete páginas, código, dataset, cinco réplicas y los gráficos exigidos por el enunciado.
