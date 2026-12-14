# Actividad 2. Planificación multiobjetivo de rutas de drones

**Autor:** Juan Parrales Amuedo · **Asignatura:** Diseño Avanzado de Algoritmos.

Comparación de branch-and-bound multiobjetivo, inserción geométrica y simulated annealing multipeso sobre cuatro instancias de 10, 15, 20 y 25 destinos. Incluye cinco réplicas por técnica e instancia, resultados medidos, código, pruebas y memoria en Word.

## Panel de resultados

Descarga el proyecto desde **Code → Download ZIP**, extrae el ZIP y entra en `Actividad_2_Drones`.

**Actualización automática**. Abre `VER_EN_VIVO.cmd` en Windows o ejecuta `python visualizar_resultados.py --live` con Python 3.10 o posterior. Mantén abierta la terminal. El navegador detecta cambios en `results/runs.json` cada 1,5 segundos y actualiza la comparativa, las rutas y el CSV legible. Los resúmenes son derivados, por lo que editarlos no cambia las mediciones.

**Copia sin Python**. Abre `ABRIR_RESULTADOS.html` con doble clic. Tras repetir los experimentos con `python run.py`, recarga el HTML para ver los nuevos datos.

El [panel autónomo](Actividad_2_Drones/results/panel_resultados.html) también se puede descargar y abrir por separado. GitHub muestra el código fuente del HTML; para usar los controles hay que abrir el archivo descargado en un navegador.

## Documentación y resultados

- [Memoria editable en Word](Actividad_2_Drones/docs/Actividad_2_Drones_Juan_Parrales.docx).
- [Copia PDF de siete páginas](Actividad_2_Drones/docs/Actividad_2_Drones_Juan_Parrales.pdf).
- [Guía técnica completa: modelo, algoritmos, métricas y ejecución](Actividad_2_Drones/README.md).
- [Correspondencia con los apuntes docentes](Actividad_2_Drones/docs/FUENTES.md).
- [Resumen para Excel en español](Actividad_2_Drones/results/resumen_legible.csv).
- [Mediciones originales](Actividad_2_Drones/results/runs.json) y [resumen estadístico](Actividad_2_Drones/results/summary.csv).

Ejemplo de la gráfica de tiempo, disponible junto con las de calidad y las fronteras de Pareto en el panel:

![Tiempo de ejecución por número de destinos](Actividad_2_Drones/results/figures/time.svg)

## Ejecutar el código

Requiere Python 3.10 o posterior. El núcleo y el panel usan solo la biblioteca estándar. Todos los comandos siguientes se ejecutan dentro de `Actividad_2_Drones`:

```bash
cd Actividad_2_Drones
python run.py
```

`run.py` ejecuta las 60 pruebas experimentales y genera los resultados y el panel. Para regenerar únicamente la presentación a partir de las mediciones guardadas:

```bash
python visualizar_resultados.py
```

Para comprobar la implementación y las soluciones guardadas:

```bash
python -m unittest discover -s tests -v
python verify_results.py
```

Las carpetas `exact_bb/`, `geo_heuristic/` y `metaheuristic/` contienen los tres métodos; `instances/` contiene el dataset; `results/`, las mediciones y figuras; y `docs/`, la memoria. Las instancias son sintéticas y los resultados corresponden a las configuraciones y al equipo documentados. B&B completó la búsqueda para N=10 y N=15; para N=20 y N=25 alcanzó el límite temporal y sus fronteras no están certificadas.
