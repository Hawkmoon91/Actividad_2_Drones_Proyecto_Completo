"""Genera la memoria de siete páginas desde los resultados guardados.

Opcional: python build_report.py --repo-url https://github.com/usuario/repositorio
No vuelve a ejecutar los experimentos. ReportLab es la única dependencia.
"""
import argparse
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Table,TableStyle,Flowable,KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT,TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4

ROOT=Path(__file__).resolve().parent
FONT='Helvetica';BOLD='Helvetica-Bold'
if Path('C:/Windows/Fonts/arial.ttf').exists():
    pdfmetrics.registerFont(TTFont('TaskArial','C:/Windows/Fonts/arial.ttf'))
    pdfmetrics.registerFont(TTFont('TaskArialBold','C:/Windows/Fonts/arialbd.ttf'))
    pdfmetrics.registerFontFamily('TaskArial',normal='TaskArial',bold='TaskArialBold',italic='TaskArial',boldItalic='TaskArialBold')
    FONT='TaskArial';BOLD='TaskArialBold'
COL={'exact_bb':colors.HexColor('#125a9c'),'geo_heuristic':colors.HexColor('#d97706'),'metaheuristic':colors.HexColor('#16806a')}
NAME={'exact_bb':'B&B','geo_heuristic':'Geo','metaheuristic':'SA'}
NAVY=colors.HexColor('#18314f')
W=A4[0]-84
STYLE=ParagraphStyle('Body',fontName=FONT,fontSize=11,leading=14,spaceAfter=7,textColor=colors.HexColor('#172334'))
HEAD=ParagraphStyle('Head',parent=STYLE,fontName=BOLD,fontSize=14,leading=18,spaceBefore=5,spaceAfter=9,keepWithNext=True,textColor=NAVY)
SUB=ParagraphStyle('Sub',parent=STYLE,fontName=BOLD,fontSize=11,leading=14,spaceBefore=4,spaceAfter=5,keepWithNext=True)
TITLE=ParagraphStyle('Title',parent=STYLE,fontName=BOLD,fontSize=18,leading=22,spaceAfter=10,textColor=NAVY)
CAPTION=ParagraphStyle('Caption',parent=STYLE,fontSize=11,leading=13,spaceAfter=6)
CELL=ParagraphStyle('Cell',parent=STYLE,fontSize=11,leading=13,spaceAfter=0)
TH=ParagraphStyle('TH',parent=CELL,fontName=BOLD,textColor=colors.white)


def P(s,style=STYLE):
    return Paragraph(s,style)


def table(rows,widths,header=True):
    content=[[P(escape(str(v)).replace('\n','<br/>'),TH if i==0 and header else CELL) for v in row] for i,row in enumerate(rows)]
    t=Table(content,colWidths=widths,repeatRows=1 if header else 0,hAlign='LEFT')
    commands=[('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),('LINEBELOW',(0,0),(-1,0),.5,colors.HexColor('#b8c5d3')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f1f5f8')])]
    if header:
        commands.append(('BACKGROUND',(0,0),(-1,0),NAVY))
    t.setStyle(TableStyle(commands))
    return t


def legend(c,x,y,width):
    c.setFont(FONT,11)
    for k,(alg,col) in enumerate(COL.items()):
        px=x+k*width/3
        c.setStrokeColor(col);c.setFillColor(col)
        c.line(px,y+3,px+17,y+3)
        c.drawString(px+22,y,NAME[alg])


class LinePlot(Flowable):
    def __init__(self,summary,field,width,height,title,ylabel,log=False,with_legend=True):
        Flowable.__init__(self);self.width=width;self.height=height
        self.summary=summary;self.field=field;self.title=title;self.ylabel=ylabel
        self.log=log;self.with_legend=with_legend

    def draw(self):
        c=self.canv;c.saveState();c.setFont(BOLD,11);c.setFillColor(NAVY)
        c.drawCentredString(self.width/2,self.height-14,self.title)
        left=61;right=12;bottom=49 if self.with_legend else 37;top=29
        pw=self.width-left-right;ph=self.height-top-bottom
        vals=[r[self.field] for r in self.summary if r[self.field] is not None]
        transform=math.log10 if self.log else lambda x:x
        lo=math.floor(math.log10(min(vals))) if self.log else 0
        hi=math.ceil(math.log10(max(vals))) if self.log else max(vals)*1.12
        if hi==lo:hi=lo+1
        xx=lambda n:left+pw*(n-10)/15
        yy=lambda v:bottom+ph*(transform(v)-lo)/(hi-lo)
        c.setFont(FONT,11);c.setLineWidth(.4)
        ticks=list(range(int(lo),int(hi)+1)) if self.log else [lo+(hi-lo)*k/3 for k in range(4)]
        for v in ticks:
            y=bottom+ph*(v-lo)/(hi-lo)
            c.setStrokeColor(colors.HexColor('#dbe3eb'));c.line(left,y,self.width-right,y)
            c.setFillColor(colors.HexColor('#334155'))
            label=f'{10**v:g}' if self.log else f'{v:.2f}'
            c.drawRightString(left-7,y-3,label)
        for n in (10,15,20,25):
            c.drawCentredString(xx(n),bottom-16,str(n))
        c.drawCentredString(left+pw/2,bottom-31,'N destinos')
        c.saveState();c.translate(13,bottom+ph/2);c.rotate(90);c.drawCentredString(0,0,self.ylabel);c.restoreState()
        for alg,col in COL.items():
            rows=sorted((r for r in self.summary if r['algorithm']==alg),key=lambda r:r['N'])
            c.setStrokeColor(col);c.setFillColor(col);c.setLineWidth(1.7)
            ps=[(xx(r['N']),yy(r[self.field])) for r in rows if r[self.field] is not None]
            for a,b in zip(ps,ps[1:]):c.line(*a,*b)
            for r,(x,y) in zip(rows,ps):
                if self.log and alg=='exact_bb' and not r['complete']:
                    p=c.beginPath();p.moveTo(x,y+4);p.lineTo(x+4,y);p.lineTo(x,y-4);p.lineTo(x-4,y);p.close()
                    c.setFillColor(colors.white);c.drawPath(p,fill=1,stroke=1);c.setFillColor(col)
                else:c.circle(x,y,2.7,fill=1,stroke=0)
        if self.with_legend:legend(c,left,0,pw)
        c.restoreState()


class ParetoGrid(Flowable):
    def __init__(self,runs,width,height):
        Flowable.__init__(self);self.runs=runs;self.width=width;self.height=height

    def draw(self):
        c=self.canv;c.saveState()
        for k,n in enumerate((10,15,20,25)):
            ox=(k%2)*(self.width/2+3);oy=self.height-(k//2+1)*self.height/2
            width=self.width/2-5;height=self.height/2-5
            selected=[r for r in self.runs if r['N']==n and r['seed']==101]
            ps=[s['objectives'] for r in selected for s in r['solutions']]
            dmin=min(p[0] for p in ps)*.1;dmax=max(p[0] for p in ps)*.1
            rmin=min(p[1] for p in ps);rmax=max(p[1] for p in ps)
            ds=max(dmax-dmin,1);rs=max(rmax-rmin,1)
            x0=ox+60;y0=oy+39;pw=width-72;ph=height-69
            xx=lambda d:x0+pw*(d*.1-dmin)/ds
            yy=lambda r:y0+ph*(r-rmin)/rs
            c.setFont(BOLD,11);c.setFillColor(NAVY);c.drawCentredString(ox+width/2,oy+height-13,f'N = {n}')
            c.setFont(FONT,11)
            for j in range(3):
                x=x0+pw*j/2;y=y0+ph*j/2
                c.setStrokeColor(colors.HexColor('#e1e6ed'));c.setLineWidth(.4);c.line(x,y0,x,y0+ph);c.line(x0,y,x0+pw,y)
                c.setFillColor(colors.HexColor('#334155'));c.drawCentredString(x,y0-15,f'{dmin+ds*j/2:.0f}');c.drawRightString(x0-7,y-3,f'{rmin+rs*j/2:.0f}')
            c.drawCentredString(x0+pw/2,y0-30,'Distancia (km)')
            c.saveState();c.translate(ox+13,y0+ph/2);c.rotate(90);c.drawCentredString(0,0,'Riesgo');c.restoreState()
            for r in selected:
                alg=r['algorithm'];c.setStrokeColor(COL[alg]);c.setFillColor(COL[alg]);c.setLineWidth(1)
                for s in r['solutions']:
                    d,risk,charges=s['objectives'];x=xx(d);y=yy(risk);radius=2.5+.55*charges
                    if alg=='exact_bb':c.circle(x,y,radius,fill=0,stroke=1)
                    elif alg=='geo_heuristic':c.rect(x-radius,y-radius,2*radius,2*radius,fill=0,stroke=1)
                    else:
                        p=c.beginPath();p.moveTo(x,y+radius);p.lineTo(x-radius,y-radius);p.lineTo(x+radius,y-radius);p.close();c.drawPath(p,fill=0,stroke=1)
        c.restoreState()


def footer(c,doc):
    c.saveState();c.setFont(FONT,11);c.setFillColor(colors.HexColor('#506073'))
    c.drawString(42,25,'Juan Parrales Amuedo - Diseño Avanzado de Algoritmos')
    c.drawRightString(A4[0]-42,25,f'{doc.page} / 7');c.restoreState()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo-url');args=ap.parse_args()
    if args.repo_url and not args.repo_url.startswith(('https://github.com/','https://gitlab.com/')):
        ap.error('Se requiere la URL HTTPS real de GitHub o GitLab.')
    summary=json.loads((ROOT/'results/summary.json').read_text(encoding='utf-8'))
    runs=json.loads((ROOT/'results/runs.json').read_text(encoding='utf-8'))
    env=json.loads((ROOT/'results/environment.json').read_text(encoding='utf-8'))
    row=lambda n,alg:next(r for r in summary if r['N']==n and r['algorithm']==alg)
    fmt=lambda x,d=3:f'{x:.{d}f}'.replace('.',',')
    story=[]
    add=story.append
    # Página 1: problema y formulación completa.
    add(P('Planificación multiobjetivo de rutas de drones',TITLE))
    add(P('<b>Actividad 2. Convocatoria ordinaria</b><br/>Juan Parrales Amuedo<br/>12 de diciembre de 2026'))
    add(P('1. Introducción',HEAD))
    add(P('Se implementan y comparan una búsqueda exacta por ramificación y poda (B&amp;B), una heurística geométrica y un recocido simulado (SA). Se busca un conjunto de compromisos entre distancia, riesgo y paradas de recarga, en lugar de suponer que existe una única ruta mejor en todos los criterios. El diseño sigue los apuntes de la asignatura [1-5]; el volumen de la región dominada se apoya además en [6].'))
    add(P('2. Modelado formal',HEAD))
    add(P('Sea G=(V,A), con V={0,1,...,N}; 0 es el hub central y 1,...,N son destinos. Los tamaños exigidos cuentan destinos: hay N+1 vértices. Un subconjunto S de destinos dispone de cargador. La ruta es π=(0,v1,...,vN,0), donde (v1,...,vN) es una permutación. Esta elección permite un circuito Hamiltoniano sin repetir estaciones. No se introducen estaciones independientes ni puntos auxiliares.'))
    add(P('Un arco (i,j) existe solo si el segmento entre sus coordenadas no cruza ni toca ningún polígono no-fly cerrado y su consumo no supera B. La ausencia de un arco obliga a cambiar el orden de visita; no se sustituye por un camino que atraviese otros destinos. Se acepta que un grafo así pueda no admitir circuito.'))
    add(P('<b>Pesos.</b> d(i,j) es la distancia euclídea. El riesgo es 0,02d más la suma de las longitudes dentro de discos sensibles multiplicadas por su intensidad. Se calcula analíticamente el tramo interior de cada disco. Las coordenadas usan 100 m; el riesgo es un índice sintético. El consumo dirigido es e(i,j)=techo[d(i,j)+0,28(xj-xi)]. El viento hace asimétrica la energía.'))
    add(P('<b>Objetivos:</b> minimizar f(π,y)=(D,R,C), con D=Σ d(i,j), R=Σ r(i,j) sobre los arcos del circuito y C=Σ yk. La variable yk vale 1 si se recarga tras visitar vk y 0 en otro caso; yk=0 cuando vk no pertenece a S. La carga inicial y el regreso al hub no cuentan como paradas.'))
    add(P('<b>Batería:</b> b0=B; b(k+1)=bk+(B-bk)yk-e(vk,v(k+1)), con 0≤bk≤B y y0=0. Las recargas son completas, instantáneas y el consumo no depende del peso transportado. Cada destino se visita una sola vez, todos los arcos son visibles y la energía disponible debe permitir también el último vuelo al hub.'))
    add(P('Distancia y riesgo se cuantizan por arco a 10⁻⁶ unidades y se suman como enteros; las cotas y la dominancia quedan libres del ruido de suma en coma flotante. La garantía de exactitud se refiere a este modelo cuantizado. El error de cuantización por circuito y objetivo es como máximo (N+1)·0,5·10⁻⁶, aparte del redondeo geométrico.'))
    add(PageBreak())
    # Página 2: algoritmos y justificación de las podas.
    add(P('3. Descripción de los algoritmos',HEAD))
    add(P('3.1. B&amp;B multiobjetivo y batería',SUB))
    add(P('El árbol enumera permutaciones de destinos mediante recorrido en profundidad, con pila implícita LIFO [1]. Un estado conserva el último vértice, los destinos pendientes, el prefijo y sus costes D y R. Para ese prefijo mantiene etiquetas (c,b): recargas realizadas y energía restante. Al llegar a un cargador se ramifica entre continuar y recargar. Una etiqueta con menos o iguales recargas y más o igual batería domina a otra y puede reemplazarla sin perder continuaciones.'))
    add(P('Para cada peso q de distancia, riesgo y energía, se forma una relajación sobre los orígenes {último}∪pendientes y los destinos pendientes∪{hub}. Se suma el arco saliente mínimo de cada origen y, por separado, el entrante mínimo de cada destino. Se toma Lq como el máximo de ambas sumas. Cada circuito completo necesita cubrir esas entradas y salidas; por tanto ambas son cotas inferiores, aunque puedan elegir arcos incompatibles.'))
    add(P('La cota de recargas es LC=min(c,b)[c+máx(0,techo((LE-b)/B))]. Permite recargar imaginariamente en cualquier punto, por lo que nunca exige más recargas que una continuación real. Solo se poda si un vector factible del archivo cubre (D+LD,R+LR,LC). Las ponderaciones ordenan ramas prometedoras, sin eliminar las no soportadas por una suma ponderada. Al cerrar el circuito se verifica el arco de vuelta y la batería.'))
    add(P('La búsqueda inicializa su archivo con los mismos 160 intentos geométricos que los otros métodos. <b>complete</b> certifica el agotamiento del árbol y el frente óptimo del modelo; <b>time_limit</b> devuelve exclusivamente un frente aproximado. Se conserva un representante por vector, no todas las rutas empatadas. No se afirma una brecha de optimalidad cuando se interrumpe.'))
    add(P('3.2. Heurística geométrica de inserción',SUB))
    add(P('Se construye el grafo de visibilidad comprobando orientación, intersecciones, extremos, colinealidad e inclusión [2]. El determinante 2D fija el signo de orientación; tocar un borde está prohibido. Desde un circuito hub-destino-hub se insertan destinos en arcos visibles, escogiendo entre las tres inserciones más económicas. Ocho vectores de pesos y 160 arranques exploran compromisos distintos; los primeros ocho arranques son deterministas.'))
    add(P('El coste de inserción combina distancia y riesgo escalados, y energía como proxy para recargas; esta aproximación solo guía la construcción. Al terminar se calcula el número mínimo real de recargas para esa ruta: se avanza hasta el cargador más lejano alcanzable antes de agotar la batería. Una parada anterior no mejora ninguna continuación, pues una batería llena más adelante domina ese recurso. La validez y el número de recargas se contrastan con un oráculo independiente de programación dinámica.'))
    add(P('3.3. Complejidad',SUB))
    add(P('Con M lados de obstáculos, P puntos archivados, A intentos y K propuestas: el grafo cuesta O(N²M); la inserción con ordenación O(A·N³ log N); SA añade O(K(N+P)). B&amp;B mantiene coste factorial O(N!·(N²+P)) en el peor caso. La memoria del modelo es O(N²); B&amp;B añade una caché de hasta 60 000 cotas y O(PN) para rutas archivadas. Las etiquetas de batería y la recursión añaden O(N²). El archivo Pareto puede crecer exponencialmente.'))
    add(PageBreak())
    # Página 3: SA, setup y métricas.
    add(P('3.4. SA y archivo de Pareto',HEAD))
    add(P('SA inicia su archivo con la heurística geométrica de la misma semilla. Ejecuta ocho cadenas de 3000 propuestas, una por peso: (1,0,0), (0,1,0), (0,0,1), (0,5;0,5;0), (0,7;0,1;0,2), (0,1;0,7;0,2), (0,2;0,2;0,6) y (0,34;0,33;0,33). La función escalar usa las escalas fijas (1000,1000,30). La temperatura desciende geométricamente de 0,04 a 0,00005 por cadena. Se usan intercambios, inversión de tramos y reubicación de destinos.'))
    add(P('Una propuesta infactible se rechaza. Si Δ es el incremento escalar, se acepta cuando Δ≤0 o U&lt;exp(-Δ/T), con U uniforme en [0,1). Esta es la regla de minimización coherente con la explicación de los apuntes [4]. Todos los candidatos factibles actualizan el archivo, incluso los rechazados para el movimiento. Las sumas ponderadas pueden omitir puntos no soportados [2,5]; el archivo externo aplica dominancia de tres objetivos, sin truncarlo ni dar garantía de cobertura completa. Se utiliza la alternativa Pareto del enunciado; no se implementa NSGA-II.'))
    add(P('4. Setup experimental',HEAD))
    py=env['python'].split()[0]
    add(P(f'Python {escape(py)}, {escape(env["platform"].split("-")[0])}, CPU {escape(env.get("cpu_model",env["processor"]))}, {env["logical_cpus"]} procesadores lógicos. Ejecución secuencial, un proceso nuevo por réplica. Se generan cuatro instancias anidadas N=10,15,20,25, tres rectángulos no-fly, dos discos sensibles, B=120 y cargadores en los destinos cuyo índice de generación no es 2 módulo 4. Diez anclas periféricas evitan puntos aislados; los demás se generan en una banda exterior con semilla 20261212. Se verifica un testigo factible sin usarlo en los optimizadores.'))
    add(P('Se realizan 60 ejecuciones: 4 tamaños × 3 técnicas × 5 semillas (101-105). B&amp;B dispone de 5 s, incluyendo su inicialización; se guardan estado y nodos. SA evalúa 24 000 propuestas y Geo realiza 160 intentos. Son configuraciones de trabajo publicadas, no presupuestos temporales iguales. Cada método incluye su propio grafo e inicialización.'))
    add(P('<b>Medición.</b> perf_counter mide lectura JSON, grafo y búsqueda; excluye arranque de proceso, importaciones y elaboración de informes. La memoria es el pico RSS total del proceso, incluido el intérprete: PeakWorkingSetSize en Windows, expresado en MiB. Se publica media y desviación muestral (n=5), y el máximo de los cinco picos de memoria.'))
    add(P('<b>Calidad.</b> Para cada N, los mínimos y máximos de todas las salidas y réplicas fijan una normalización común z=(f-mín)/(máx-mín); si el rango es cero se usa denominador 1. El HV3 es la unión exacta de cajas [z,(1,1;1,1;1,1)], calculada por barrido [6]. HV2 proyecta distancia-riesgo. La diversidad es la distancia euclídea media entre todos los pares normalizados; con menos de dos puntos no se define. No se comparan volúmenes entre N como si compartieran escala.'))
    add(P('<b>Verificación.</b> Quince pruebas cubren predicados geométricos, consumo dirigido, retorno al hub, capacidad exacta, cuantización, dominancia y HV con solapes conocidos. B&amp;B se compara con todas las permutaciones de tres instancias de seis destinos; la recarga greedy, con DP sobre dos instancias y 1440 permutaciones. Se vuelven a validar todas las soluciones experimentales y los HV almacenados.'))
    add(PageBreak())
    # Página 4: tiempo y memoria.
    add(P('5. Resultados: coste y finalización',HEAD))
    rows=[['N','Método','Tiempo (s)\nmedia ± s','RSS (MiB)\nmedia / máx.','Exactas\n/ 5']]
    for r in summary:
        rows.append([r['N'],NAME[r['algorithm']],f'{fmt(r["time_s_mean"])} ± {fmt(r["time_s_sd"])}',f'{fmt(r["peak_rss_mib_mean"],2)} / {fmt(r["peak_rss_mib_max"],2)}',str(r['complete']) if r['algorithm']=='exact_bb' else '-'])
    add(table(rows,[32,65,151,154,W-402]))
    add(Spacer(1,10))
    add(LinePlot(summary,'time_s_mean',W,218,'Figura 1. Tiempo medio frente a N','Tiempo (s), log',log=True))
    add(P('Los rombos vacíos señalan B&amp;B interrumpido: los puntos de N=20 y N=25 están censurados por el límite. Su meseta no representa un tiempo de resolución exacta. La pequeña diferencia respecto a 5 s incluye lectura, construcción del grafo y comprobación final.',CAPTION))
    g25=row(25,'geo_heuristic');s25=row(25,'metaheuristic')
    add(P(f'B&amp;B completa las cinco réplicas de N=10 y N=15; no certifica N=20 ni N=25. Para N=25, Geo tarda {fmt(g25["time_s_mean"])} s y SA {fmt(s25["time_s_mean"])} s de media. El pico RSS incluye una base del intérprete próxima a 19 MiB; por ello pequeñas diferencias entre heurísticas no miden memoria incremental del optimizador. Las variaciones de RSS entre N en B&amp;B dependen de la parte del árbol recorrida y de la caché, además del tamaño del problema.'))
    add(PageBreak())
    # Página 5: HV y diversidad, gráficos y números exactos.
    add(P('5.1. Calidad y robustez estocástica',HEAD))
    charts=Table([[LinePlot(summary,'hv3_mean',W/2-5,190,'Figura 2. Hipervolumen','HV3'),LinePlot(summary,'diversity_mean',W/2-5,190,'Figura 3. Diversidad','Distancia media')]],colWidths=[W/2,W/2])
    charts.setStyle(TableStyle([('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),0),('VALIGN',(0,0),(-1,-1),'TOP')]))
    add(charts)
    add(P('Medias de cinco réplicas. Las escalas son comunes a las tres técnicas dentro de cada N. HV3 mayor implica mayor región dominada; una mayor distancia entre pares no prueba mejor convergencia ni uniformidad.',CAPTION))
    rows=[['N','Método','HV3\nmedia ± s','HV2\nmedia','Divers.\nmedia','|F|\nmedia']]
    for r in summary:
        rows.append([r['N'],NAME[r['algorithm']],f'{fmt(r["hv3_mean"])} ± {fmt(r["hv3_sd"])}',fmt(r['hv2_mean']),fmt(r['diversity_mean']),fmt(r['front_size_mean'],1)])
    add(table(rows,[30,60,143,80,100,W-413]))
    add(Spacer(1,9))
    ratio=row(15,'metaheuristic')['hv_ratio_to_observed_union_mean']*100
    ratio25=row(25,'metaheuristic')['hv_ratio_to_observed_union_mean']*100
    add(P(f'SA reproduce el frente certificado de N=10 en las cinco réplicas. En N=15 alcanza de media el {fmt(ratio,1)} % del HV del frente certificado. Para N=20 y N=25 no se conoce el frente óptimo: SA alcanza respectivamente el {fmt(row(20,"metaheuristic")["hv_ratio_to_observed_union_mean"]*100,1)} % y {fmt(ratio25,1)} % del HV de la unión observada de todas las salidas. Esta referencia es empírica y no certifica cercanía al óptimo.'))
    add(P('Geo es más rápido y obtiene soluciones factibles en las 20 réplicas, pero muestra menor HV y variación entre semillas. En N=25, SA tiene mayor HV medio que B&amp;B limitado y Geo; su desviación y el número de puntos archivados muestran variación de cobertura. Cinco réplicas permiten describir este comportamiento, no sostener una superioridad estadística general.'))
    add(PageBreak())
    # Página 6: cuatro fronteras, recargas visibles.
    add(P('5.2. Fronteras aproximadas y compromisos',HEAD))
    add(P('Figura 4. Proyección distancia-riesgo de los archivos tridimensionales de la semilla 101. Círculo azul: B&amp;B; cuadrado naranja: Geo; triángulo verde: SA. El tamaño aumenta con las recargas: radio = 2,5 + 0,55C puntos. Los valores exactos y los planes de recarga están en fronts.csv y runs.json.'))
    add(ParetoGrid(runs,W,415))
    add(P('Se muestran puntos, sin unirlos mediante una curva que sugiera soluciones intermedias inexistentes. Dos puntos que se dominan en esta proyección pueden coexistir en el archivo si tienen distinto número de recargas. El filtrado de Pareto siempre considera los tres objetivos. En N=10 los puntos de SA coinciden con los del frente certificado.'))
    chosen=next(r for r in runs if r['N']==10 and r['algorithm']=='exact_bb' and r['seed']==101)
    examples=sorted(chosen['solutions'],key=lambda x:x['objectives'][0])
    rr=[['Distancia (km)','Riesgo','Recargas']]+[[fmt(s['objectives'][0]*.1,2),fmt(s['objectives'][1],2),s['objectives'][2]] for s in examples]
    add(table(rr,[W/3]*3))
    add(Spacer(1,7))
    add(P('Tabla 3. Frente certificado de N=10. Minimizar solo distancia seleccionaría la primera alternativa; aceptar más recorrido puede reducir riesgo o paradas. No se impone una prioridad que descarte esos compromisos. Los mapas de rutas para cada N, incluidos obstáculos y recargas usadas, se entregan en results/figures/route_N*.svg.'))
    add(PageBreak())
    # Página 7: discusión, conclusiones, fuentes y repositorio.
    add(P('6. Discusión',HEAD))
    add(P('El enfoque geométrico proporciona circuitos iniciales rápidos; incorporar el archivo Pareto y SA mejora su calidad en estas instancias. B&amp;B aporta certificados para los tamaños pequeños, pero el crecimiento combinatorio impide completar los grandes dentro del presupuesto. Un límite de cinco segundos no permite atribuir escalabilidad polinómica a B&amp;B ni comparar su exactitud con una heurística.'))
    add(P('La comparación está condicionada por cuatro mapas anidados, una sola geometría de obstáculos y un modelo académico de viento y riesgo. Las semillas varían el muestreo de búsqueda, no las ciudades. La recarga solo en destinos equipados conserva el carácter Hamiltoniano, pero no cubre estaciones independientes repetibles. Añadir tiempos de carga, ventanas de entrega, carga útil o caminos de rodeo exige ampliar el modelo y repetir las pruebas.'))
    add(P('HV combina convergencia y cobertura, depende de la normalización y del punto de referencia. La distancia media puede favorecer puntos dispersos y de peor calidad; el tamaño del archivo tampoco basta. Las sumas ponderadas de SA orientan la búsqueda y pueden omitir regiones no convexas. Se evita afirmar que el archivo observado es el Pareto global cuando B&amp;B no termina. Como continuación se propone ampliar mapas y semillas y comparar con presupuestos de tiempo iguales, además de incorporar NSGA-II.'))
    add(P('7. Conclusiones',HEAD))
    add(P('La solución cumple las restricciones de visita, no-fly y batería, distingue consumo de número de recargas y permite reproducir las 60 ejecuciones con un comando. Los resultados apoyan usar geometría para inicializar, SA para obtener compromisos de calidad con bajo coste y B&amp;B para certificar casos pequeños. Las quince pruebas y la validación integral sustentan la corrección del modelo y de las salidas; la optimalidad solo se declara en ejecuciones completas.'))
    add(P('Fuentes y trazabilidad',SUB))
    add(P('[1] Apuntes, tema 4, <i>Optimización combinatoria</i>, pp. 9-13: árbol de búsqueda, vuelta atrás y poda.'))
    add(P('[2] Apuntes, tema 5, <i>Optimización multiobjetivo</i>, pp. 12-14 y 17: segmentos y polígonos; pp. 19-28: dominancia y limitaciones de las ponderaciones.'))
    add(P('[3] Apuntes, tema 6, <i>Algoritmos para problemas NP</i>, pp. 9-17: modelado de estados y redundancia.'))
    add(P('[4] Apuntes, tema 8, <i>Algoritmos de aleatorización</i>, pp. 15-18: vecindad y SA. [5] Apuntes, tema 9, <i>Búsqueda local y con candidatos</i>, pp. 7-15: multiobjetivo y Pareto.'))
    add(P('[6] Zitzler, E., y Thiele, L. (1999). <i>Multiobjective Evolutionary Algorithms: A Comparative Case Study and the Strength Pareto Approach</i>. IEEE TEC, 3(4), 257-271. <link href="https://doi.org/10.1109/4235.797969" color="#125a9c">doi:10.1109/4235.797969</link>. Referencia primaria complementaria del volumen dominado.'))
    add(P('Parte del contenido de los PDF no coincide con sus títulos. Se citan las páginas que realmente desarrollan cada técnica; docs/FUENTES.md explica la correspondencia y las precisiones sobre orientación, LIFO/FIFO y aceptación SA. El modelo de riesgo y el protocolo experimental son decisiones de este trabajo.'))
    if args.repo_url:
        url=escape(args.repo_url,{'"':'&quot;'})
        add(P(f'<b>Repositorio:</b> <link href="{url}" color="#125a9c">{url}</link>. Incluye README, código, dataset, pruebas y resultados.'))
    else:
        add(P('<b>Repositorio:</b> proyecto preparado para subir por el estudiante. Falta incorporar la URL real antes de la entrega en el aula virtual; no se ha publicado ni se presenta un enlace ficticio.'))
    out=ROOT/'docs/Actividad_2_Drones_Juan_Parrales.pdf'
    out.parent.mkdir(exist_ok=True)
    doc=SimpleDocTemplate(str(out),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=36,bottomMargin=44,title='Actividad 2. Planificación multiobjetivo de rutas de drones',author='Juan Parrales Amuedo',pageCompression=1)
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    print(out)


if __name__=='__main__':
    main()
