# Correspondencia de fuentes y conceptos

Los apuntes PDF adjuntos son la fuente principal. Las páginas indicadas son las numeradas en los propios documentos. Se ha leído el texto de las páginas relevantes, no solo el nombre de archivo. No se redistribuyen los apuntes en el repositorio.

| Fuente suministrada | Páginas utilizadas | Aplicación |
|---|---:|---|
| Tema 4. Optimización combinatoria | 9–13 | Backtracking, árbol de expansión, cotas y ramificación y poda |
| Tema 5. Optimización multiobjetivo | 12–14 y 17 | Intersección inclusiva de segmentos, colinealidad e inclusión en polígonos; estas secciones están en este archivo pese al título |
| Tema 5. Optimización multiobjetivo | 19–28 | Ejercicios de dominancia, pesos, primera frontera y limitaciones de las sumas ponderadas |
| Tema 6. Algoritmos para problemas NP | 9–17 | Modelado de estados y eliminación de redundancias |
| Tema 7. Algoritmos geométricos | 9–17 | Aleatorización y distinción entre familias probabilísticas; estas páginas desarrollan esa materia |
| Tema 8. Algoritmos de aleatorización | 15–18 | Búsqueda por vecindad y simulated annealing |
| Tema 9. Búsqueda local y con candidatos | 7–15 | Optimización multiobjetivo, dominancia, ponderación y aproximación a Pareto |

El enunciado remite a temas 4–8. Se consulta también el tema 9 suministrado porque contiene el desarrollo de Pareto que el título del tema 5 sugiere, pero que allí aparece principalmente en ejercicios.

Dos precisiones matemáticas evitan reproducir erratas de las notas: DFS utiliza una pila LIFO y BFS una cola FIFO; el signo de orientación 2D se calcula con el determinante/producto vectorial. En minimización, SA acepta una propuesta peor cuando U < exp(-Δ/T), con U uniforme en [0,1). No se traslada la desigualdad invertida del pseudocódigo de la p. 18 del tema 8. Estas correcciones se justifican por la descripción verbal del método y por los predicados implementados.

Referencia primaria complementaria para la medida de volumen de la región dominada:

Zitzler, E., y Thiele, L. (1999). Multiobjective Evolutionary Algorithms: A Comparative Case Study and the Strength Pareto Approach. IEEE Transactions on Evolutionary Computation, 3(4), 257–271. https://doi.org/10.1109/4235.797969. Copia de los autores consultada: https://www.eckartzitzler.ch/img/publications/zt1999a.pdf.

La normalización min/max, las escalas fijas de búsqueda, el modelo sintético de riesgo y viento, y el protocolo concreto de pruebas son decisiones de este trabajo; no se atribuyen al material docente.
