#-------------------------------------------------------------------------------
# Name:        xml2altimetria
# Purpose:     Genera el perfil de altimetría (altimetria.svg) de una etapa
#              a partir de etapaEsquema.xml
#
# Author:      Usuario
#
# Created:     07/10/2026
# Copyright:   UO301014 - Universidad de Oviedo
#-------------------------------------------------------------------------------
# La clase Svg está basada en 02030-SVG.py (Juan Manuel Cueva Lovelle,
# Universidad de Oviedo), con la misma API (addRect, addCircle, addLine,
# addPolyline, addText, escribir, ver).
#-------------------------------------------------------------------------------

import math
import xml.etree.ElementTree as ET


class Svg(object):
    """
    Genera archivos SVG con rectángulos, círculos, líneas, polilíneas y texto
    """

    def __init__(self, ancho=None, alto=None, anchoVisible=None):
        """
        Crea el elemento raíz, el espacio de nombres y la versión.
        Si se indican las dimensiones del lienzo añade el viewBox y un ancho
        visible (alto proporcional) para que el gráfico se pueda escalar.
        """
        self.raiz = ET.Element('svg', xmlns="http://www.w3.org/2000/svg", version="2.0")
        if ancho is not None and alto is not None:
            self.raiz.set('viewBox', "0 0 {} {}".format(ancho, alto))
            if anchoVisible is not None:
                self.raiz.set('width', str(anchoVisible))
                self.raiz.set('height', str(round(alto / (ancho / anchoVisible))))

    def addRect(self, x, y, width, height, fill, strokeWidth, stroke):
        """
        Añade un elemento rect
        """
        ET.SubElement(self.raiz, 'rect',
                      x=x,
                      y=y,
                      width=width,
                      height=height,
                      fill=fill,
                      stroke=stroke,
                      **{'stroke-width': strokeWidth})

    def addCircle(self, cx, cy, r, fill, stroke='none', strokeWidth='0'):
        """
        Añade un elemento circle
        """
        ET.SubElement(self.raiz, 'circle',
                      cx=cx,
                      cy=cy,
                      r=r,
                      fill=fill,
                      stroke=stroke,
                      **{'stroke-width': strokeWidth})

    def addLine(self, x1, y1, x2, y2, stroke, strokeWidth, dasharray=None):
        """
        Añade un elemento line (discontinua si se indica dasharray)
        """
        linea = ET.SubElement(self.raiz, 'line',
                              x1=x1,
                              y1=y1,
                              x2=x2,
                              y2=y2,
                              stroke=stroke,
                              **{'stroke-width': strokeWidth})
        if dasharray is not None:
            linea.set('stroke-dasharray', dasharray)

    def addPolyline(self, points, stroke, strokeWidth, fill):
        """
        Añade un elemento polyline
        """
        ET.SubElement(self.raiz, 'polyline',
                      points=points,
                      stroke=stroke,
                      fill=fill,
                      **{'stroke-width': strokeWidth})

    def addText(self, texto, x, y, fontFamily, fontSize, style, transform=None):
        """
        Añade un elemento texto (girado si se indica transform)
        """
        elemento = ET.SubElement(self.raiz, 'text',
                                 x=x,
                                 y=y,
                                 style=style,
                                 **{'font-family': fontFamily,
                                    'font-size': fontSize})
        elemento.text = texto
        if transform is not None:
            elemento.set('transform', transform)

    def escribir(self, nombreArchivoSVG):
        """
        Escribe el archivo SVG con declaración y codificación
        """
        arbol = ET.ElementTree(self.raiz)

        """
        Introduce indentación y saltos de línea
        para generar XML en modo texto
        """
        ET.indent(arbol)

        arbol.write(nombreArchivoSVG,
                    encoding='utf-8',
                    xml_declaration=True
                    )

    def ver(self):
        """
        Muestra el archivo SVG. Se utiliza para depurar
        """
        print("\nElemento raiz = ", self.raiz.tag)

        if self.raiz.text is not None:
            print("Contenido = ", self.raiz.text.strip('\n'))
        else:
            print("Contenido = ", self.raiz.text)

        print("Atributos = ", self.raiz.attrib)

        # Recorrido de los elementos del árbol
        for hijo in self.raiz.findall('.//'):  # Expresión XPath
            print("\nElemento = ", hijo.tag)
            if hijo.text is not None:
                print("Contenido = ", hijo.text.strip('\n'))
            else:
                print("Contenido = ", hijo.text)
            print("Atributos = ", hijo.attrib)


class EtapaAltimetria:
    """
    Lee etapaEsquema.xml mediante expresiones XPath y dibuja el perfil de
    altimetría de la etapa con el estilo de las altimetrías oficiales de
    La Vuelta: línea verde fina con relleno claro (naranja/rojo en las rampas),
    cuadrícula discontinua cada 50 m, líneas de salida y meta con sus escudos
    (S y M), nombres de salida y meta en vertical y los hitos rotulados
    """

    # Dimensiones del lienzo y márgenes (en píxeles)
    ANCHO = 1000
    ALTO = 400
    ANCHO_VISIBLE = 1000      # ancho con el que se muestra en la web
    MARGEN_IZQ = 100          # escala de altitud y nombre de la salida
    MARGEN_DER = 45           # nombre de la meta
    MARGEN_SUP = 60           # escudos de salida y meta
    MARGEN_INF = 35           # escala de distancia

    PASO_ESCALA = 50          # metros entre líneas de la cuadrícula
    FACTOR_ESCALA = 8         # la altitud máxima ocupa 1/8 del alto (perfil llano)
    SEPARACION_ETIQUETAS = 14 # px mínimos entre dos nombres verticales

    FUENTE = "Arial"
    FUENTE_ESTRECHA = "'Arial Narrow', Arial"
    COLOR_TEXTO = '#555555'
    COLOR_REJILLA = '#cccccc'
    COLOR_SALIDA = '#4fb8e0'
    COLOR_META = '#e53935'

    # Colores según la pendiente del tramo: (pendiente mínima %, línea, relleno)
    COLORES_PENDIENTE = ((6, '#e53935', '#fad7d4'),
                         (3, '#f39c12', '#fdebd3'),
                         (-100, '#7cb342', '#e5f1d8'))

    def __init__(self, archivo_xml):
        self.tree = ET.parse(archivo_xml)
        self.root = self.tree.getroot()
        self.ns = {"v": "http://www.uniovi.es"}
        self.salida = ""
        self.llegada = ""
        self.longitud = 0.0
        self.puntos = []        # lista de (distancia_km, altitud_m)
        self.hitos = []         # lista de (distancia_km, altitud_m, nombre) con nombre propio

    def _numero(self, ruta, nodo=None):
        """
        Devuelve como float el texto del primer elemento que cumple la ruta XPath
        """
        origen = nodo if nodo is not None else self.root
        return float(origen.find(ruta, self.ns).text)

    def _texto(self, ruta, nodo=None):
        """
        Devuelve el texto del primer elemento que cumple la ruta XPath
        """
        origen = nodo if nodo is not None else self.root
        return origen.find(ruta, self.ns).text.strip()

    def leer_datos(self):
        """
        Extrae del XML salida, llegada, longitud total y los puntos del perfil
        """
        self.salida = self._texto("v:salida")
        self.llegada = self._texto("v:llegada")
        self.longitud = self._numero("v:longitud")

        # Salida: distancia 0
        alt_salida = self._numero("v:salida_coord/v:altitud_coord")
        self.puntos.append((0.0, alt_salida))

        # Hitos (puertos, sprints y puntos anónimos), en el orden del XML
        for hito in self.root.findall("v:hitos/*", self.ns):
            distancia = self._numero("v:distancia", hito)
            altitud = self._numero("v:altitud_coord", hito)
            self.puntos.append((distancia, altitud))

            # Los puntos con nombre propio se rotulan en el gráfico
            nodo_nombre = hito.find("v:nombre_punto", self.ns)
            if nodo_nombre is not None and not nodo_nombre.text.startswith("Punto anónimo"):
                nombre = nodo_nombre.text.strip().split(" (")[0]
                self.hitos.append((distancia, altitud, nombre))

        # Llegada: distancia = longitud total de la etapa
        alt_llegada = self._numero("v:llegada_coord/v:altitud_coord")
        self.puntos.append((self.longitud, alt_llegada))

    def _escalas(self):
        """
        Calcula la altitud máxima del eje Y (múltiplo de 50 m) y el tamaño útil
        """
        alt_max = max(a for _, a in self.puntos)
        paso = self.PASO_ESCALA
        self.y_max = max(2 * paso, math.ceil(alt_max * self.FACTOR_ESCALA / paso) * paso)
        self.ancho_util = self.ANCHO - self.MARGEN_IZQ - self.MARGEN_DER
        self.alto_util = self.ALTO - self.MARGEN_SUP - self.MARGEN_INF
        self.base = self.MARGEN_SUP + self.alto_util
        self.x_salida = self.MARGEN_IZQ
        self.x_meta = self.MARGEN_IZQ + self.ancho_util

    def _x(self, km):
        """
        Convierte una distancia (km) en coordenada x del SVG
        """
        return self.MARGEN_IZQ + (km / self.longitud) * self.ancho_util

    def _y(self, metros):
        """
        Convierte una altitud (m) en coordenada y del SVG (eje invertido)
        """
        return self.base - (metros / self.y_max) * self.alto_util

    @staticmethod
    def _p(*valores):
        """
        Da formato "x,y x,y ..." a una lista de coordenadas
        """
        return " ".join("{:.2f},{:.2f}".format(valores[i], valores[i + 1])
                        for i in range(0, len(valores), 2))

    def _colores_tramo(self, a, b):
        """
        Devuelve (color de línea, color de relleno) según la pendiente del tramo
        """
        metros = (b[0] - a[0]) * 1000
        pendiente = 100 * (b[1] - a[1]) / metros if metros > 0 else 0
        for minimo, linea, relleno in self.COLORES_PENDIENTE:
            if pendiente >= minimo:
                return linea, relleno

    def _escudo(self, svg, x, color, letra, cuadros):
        """
        Dibuja el escudo de salida (S) o meta (M, con cuadros de meta)
        centrado en x, encima del gráfico
        """
        an, al = 22, 26
        iz, de, ar = x - an / 2, x + an / 2, self.MARGEN_SUP - al - 8
        ab = ar + al
        svg.addPolyline(self._p(iz, ar, de, ar, de, ab - 7, x, ab, iz, ab - 7, iz, ar),
                        'white', '1.5', color)
        if cuadros:
            lado = an / 6
            for fila in range(2):
                for col in range(6):
                    if (fila + col) % 2 == 0:
                        svg.addRect("{:.2f}".format(iz + col * lado), "{:.2f}".format(ar + fila * lado),
                                    "{:.2f}".format(lado), "{:.2f}".format(lado), 'white', '0', 'none')
        svg.addText(letra, "{:.2f}".format(x), "{:.2f}".format(ab - 6), self.FUENTE, '13',
                    "text-anchor: middle; font-weight: bold; fill: white;")

    def _nombre_extremo(self, svg, x, texto):
        """
        Escribe en vertical, de abajo arriba, "LUGAR / altitud" junto a la
        línea de salida o de meta
        """
        svg.addText(texto, "{:.2f}".format(x), "{:.2f}".format(self.base), self.FUENTE_ESTRECHA, '17',
                    "text-anchor: start; font-weight: bold; fill: #111111;",
                    "rotate(-90 {:.2f} {:.2f})".format(x, self.base))

    def dibujar(self, svg):
        """
        Dibuja fondo, cuadrícula, perfil coloreado por pendiente, hitos,
        líneas de salida y meta con sus escudos y escalas
        """
        self._escalas()
        f = self.FUENTE

        # Fondo
        svg.addRect('0', '0', str(self.ANCHO), str(self.ALTO), 'white', '0', 'white')

        # Cuadrícula horizontal discontinua cada 50 m con su escala ("50 m")
        for m in range(0, self.y_max + 1, self.PASO_ESCALA):
            y = self._y(m)
            if m > 0:
                svg.addLine(str(self.x_salida), "{:.2f}".format(y), str(self.x_meta), "{:.2f}".format(y),
                            self.COLOR_REJILLA, '1', '5 4')
            svg.addText("{} m".format(m), str(self.x_salida - 12), "{:.2f}".format(y + 4), f, '11',
                        "text-anchor: end; fill: {};".format(self.COLOR_TEXTO))

        # Perfil: cada tramo se rellena y se traza con el color de su pendiente
        for a, b in zip(self.puntos, self.puntos[1:]):
            linea, relleno = self._colores_tramo(a, b)
            x1, y1, x2, y2 = self._x(a[0]), self._y(a[1]), self._x(b[0]), self._y(b[1])
            svg.addPolyline(self._p(x1, self.base, x1, y1, x2, y2, x2, self.base, x1, self.base),
                            relleno, '0.5', relleno)
        for a, b in zip(self.puntos, self.puntos[1:]):
            linea, _ = self._colores_tramo(a, b)
            svg.addLine("{:.2f}".format(self._x(a[0])), "{:.2f}".format(self._y(a[1])),
                        "{:.2f}".format(self._x(b[0])), "{:.2f}".format(self._y(b[1])), linea, '2.5')

        # Hitos con nombre propio: marca sobre el perfil, línea fina y nombre en vertical
        ultima_x = self.x_salida
        for km, metros, nombre in self.hitos:
            x = self._x(km)
            if x - ultima_x < self.SEPARACION_ETIQUETAS or self.x_meta - x < self.SEPARACION_ETIQUETAS:
                continue
            y = self._y(metros)
            svg.addLine("{:.2f}".format(x), "{:.2f}".format(y - 4), "{:.2f}".format(x), "{:.2f}".format(y - 14),
                        self.COLOR_TEXTO, '1')
            svg.addText("{} / {:g} m".format(nombre.upper(), metros), "{:.2f}".format(x + 4),
                        "{:.2f}".format(y - 18), self.FUENTE_ESTRECHA, '11',
                        "text-anchor: start; fill: {};".format(self.COLOR_TEXTO),
                        "rotate(-90 {:.2f} {:.2f})".format(x + 4, y - 18))
            svg.addCircle("{:.2f}".format(x), "{:.2f}".format(y), '3', 'white', '#7cb342', '1.5')
            ultima_x = x

        # Eje horizontal
        svg.addLine(str(self.x_salida), "{:.2f}".format(self.base), str(self.x_meta),
                    "{:.2f}".format(self.base), self.COLOR_REJILLA, '1')

        # Líneas verticales de salida y meta, con escudos y nombres
        for x in (self.x_salida, self.x_meta):
            svg.addLine(str(x), str(self.MARGEN_SUP - 6), str(x), "{:.2f}".format(self.base), '#111111', '1.5')
        self._escudo(svg, self.x_salida, self.COLOR_SALIDA, 'S', False)
        self._escudo(svg, self.x_meta, self.COLOR_META, 'M', True)
        self._nombre_extremo(svg, self.x_salida - 52,
                             "{} / {:g} m".format(self.salida.upper(), self.puntos[0][1]))
        self._nombre_extremo(svg, self.x_meta + 30,
                             "{} / {:g} m".format(self.llegada.upper(), self.puntos[-1][1]))

        # Escala de distancia: solo salida (0) y meta (longitud, con coma decimal)
        for x, texto in ((self.x_salida, '0'),
                         (self.x_meta, "{:g}".format(self.longitud).replace('.', ','))):
            svg.addText(texto, str(x), "{:.2f}".format(self.base + 18), f, '11',
                        "text-anchor: middle; fill: {};".format(self.COLOR_TEXTO))

    @staticmethod
    def ejecutar(archivo_entrada="etapaEsquema.xml", archivo_salida="altimetria.svg"):
        """
        Punto de entrada del programa (método de clase, sin funciones sueltas)
        """
        print("Iniciando generación de la altimetría a partir de XML...")

        # 1. Leemos los datos del XML
        etapa = EtapaAltimetria(archivo_entrada)
        etapa.leer_datos()

        # 2. Creamos el SVG (con viewBox y ancho visible de 1000 px) y dibujamos el perfil
        nuevoSVG = Svg(EtapaAltimetria.ANCHO, EtapaAltimetria.ALTO, EtapaAltimetria.ANCHO_VISIBLE)
        etapa.dibujar(nuevoSVG)

        # 3. Escribimos el archivo final
        nuevoSVG.escribir(archivo_salida)
        print("Creado el archivo: ", archivo_salida)


if __name__ == "__main__":
    EtapaAltimetria.ejecutar()
