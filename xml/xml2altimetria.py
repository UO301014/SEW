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
    altimetría de la etapa (distancia en el eje X, altitud en el eje Y),
    al estilo del libro de ruta: perfil relleno, hitos con su nombre en
    vertical, marcas de salida (S) y meta (M) y desnivel positivo acumulado
    """

    # Dimensiones del lienzo y márgenes (en píxeles)
    ANCHO = 1000
    ALTO = 560
    ANCHO_VISIBLE = 640       # ancho con el que se muestra en la web
    MARGEN_IZQ = 70
    MARGEN_DER = 40
    MARGEN_SUP = 290          # espacio para los nombres de los hitos
    MARGEN_INF = 70

    SEPARACION_ETIQUETAS = 16  # px mínimos entre dos nombres verticales

    FUENTE = "Arial"
    COLOR_PERFIL = '#c62828'
    COLOR_BORDE = '#7f0000'
    COLOR_SALIDA = '#1565c0'
    COLOR_META = '#c62828'
    COLOR_REJILLA = '#e0e0e0'

    def __init__(self, archivo_xml):
        self.tree = ET.parse(archivo_xml)
        self.root = self.tree.getroot()
        self.ns = {"v": "http://www.uniovi.es"}
        self.titulo = ""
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
        Extrae del XML título, salida, llegada, longitud total y los puntos
        """
        nombre = self._texto("v:nombre")
        numero = self._texto("v:numero")
        self.titulo = "Altimetría - Etapa {}: {}".format(numero, nombre)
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
                # Sin la aclaración entre paréntesis para que el rótulo no sea demasiado largo
                self.hitos.append((distancia, altitud, nodo_nombre.text.split(" (")[0].strip()))

        # Llegada: distancia = longitud total de la etapa
        alt_llegada = self._numero("v:llegada_coord/v:altitud_coord")
        self.puntos.append((self.longitud, alt_llegada))

    def desnivel_positivo(self):
        """
        Suma de todas las subidas entre puntos consecutivos (en metros)
        """
        return sum(max(0, b[1] - a[1]) for a, b in zip(self.puntos, self.puntos[1:]))

    def _escalas(self):
        """
        Calcula los límites del eje Y (múltiplos de 10 m) y el tamaño útil
        """
        alt_max = max(a for _, a in self.puntos)
        self.y_max = (int(alt_max // 10) + 1) * 10
        self.y_min = 0
        self.ancho_util = self.ANCHO - self.MARGEN_IZQ - self.MARGEN_DER
        self.alto_util = self.ALTO - self.MARGEN_SUP - self.MARGEN_INF

    def _x(self, km):
        """
        Convierte una distancia (km) en coordenada x del SVG
        """
        return self.MARGEN_IZQ + (km / self.longitud) * self.ancho_util

    def _y(self, metros):
        """
        Convierte una altitud (m) en coordenada y del SVG (eje invertido)
        """
        fraccion = (metros - self.y_min) / (self.y_max - self.y_min)
        return self.MARGEN_SUP + self.alto_util - fraccion * self.alto_util

    def _rotular(self, svg, km, metros, texto, color):
        """
        Escribe en vertical el nombre de un punto con una línea discontinua
        que baja hasta el perfil
        """
        x = self._x(km)
        y_perfil = self._y(metros)
        y_texto = self.MARGEN_SUP - 12
        svg.addLine(str(x), str(y_texto + 4), str(x), str(y_perfil), color, '1', '4 3')
        svg.addText("{} / {:g} m".format(texto, metros), str(x + 4), str(y_texto),
                    self.FUENTE, '11', "text-anchor: start;",
                    "rotate(-90 {:.2f} {:.2f})".format(x + 4, y_texto))

    def dibujar(self, svg):
        """
        Dibuja fondo, cuadrícula, perfil relleno, hitos, ejes y textos
        """
        self._escalas()
        base = self.MARGEN_SUP + self.alto_util
        derecha = self.MARGEN_IZQ + self.ancho_util
        f = self.FUENTE

        # Fondo
        svg.addRect('0', '0', str(self.ANCHO), str(self.ALTO), 'white', '0', 'white')

        # Título y desnivel positivo
        svg.addText(self.titulo, str(self.ANCHO / 2), '28', f, '20',
                    "text-anchor: middle; font-weight: bold;")
        svg.addText("Desnivel positivo: {:g} m".format(self.desnivel_positivo()),
                    str(self.ANCHO / 2), '50', f, '14', "text-anchor: middle;")

        # Líneas horizontales de escala (cada 10 m) con su texto
        for m in range(self.y_min, self.y_max + 1, 10):
            y = self._y(m)
            svg.addLine(str(self.MARGEN_IZQ), str(y), str(derecha), str(y), self.COLOR_REJILLA, '1')
            svg.addText(str(m), str(self.MARGEN_IZQ - 8), str(y + 4), f, '12',
                        "text-anchor: end;")

        # Escala horizontal (cada km) con su texto
        for km in range(0, int(math.floor(self.longitud)) + 1):
            x = self._x(km)
            svg.addLine(str(x), str(base), str(x), str(base + 6), 'black', '1')
            svg.addText(str(km), str(x), str(base + 20), f, '12', "text-anchor: middle;")
        if self.longitud != math.floor(self.longitud):
            x = self._x(self.longitud)
            svg.addLine(str(x), str(base), str(x), str(base + 6), 'black', '1')
            svg.addText("{:g}".format(self.longitud), str(x), str(base + 20), f, '12',
                        "text-anchor: middle; font-weight: bold;")

        # Perfil relleno: polilínea cerrada sobre el eje X (efecto suelo)
        contorno = [(self._x(0), base)]
        contorno += [(self._x(d), self._y(a)) for d, a in self.puntos]
        contorno.append((self._x(self.longitud), base))
        svg.addPolyline(" ".join("{:.2f},{:.2f}".format(x, y) for x, y in contorno),
                        self.COLOR_BORDE, '2', self.COLOR_PERFIL)

        # Nombres de los hitos (sin solaparse con la salida ni entre ellos)
        ultima_x = self._x(0)
        for km, metros, nombre in self.hitos:
            x = self._x(km)
            if x - ultima_x >= self.SEPARACION_ETIQUETAS and self._x(self.longitud) - x >= self.SEPARACION_ETIQUETAS:
                self._rotular(svg, km, metros, nombre, '#555555')
                svg.addCircle("{:.2f}".format(x), "{:.2f}".format(self._y(metros)), '4',
                              'white', self.COLOR_BORDE, '2')
                ultima_x = x

        # Salida (S) y meta (M)
        alt_salida = self.puntos[0][1]
        alt_meta = self.puntos[-1][1]
        self._rotular(svg, 0, alt_salida, "Salida - " + self.salida, self.COLOR_SALIDA)
        self._rotular(svg, self.longitud, alt_meta, "Meta - " + self.llegada, self.COLOR_META)
        for km, metros, letra, color in ((0, alt_salida, 'S', self.COLOR_SALIDA),
                                         (self.longitud, alt_meta, 'M', self.COLOR_META)):
            x = self._x(km)
            y = self._y(metros)
            svg.addCircle("{:.2f}".format(x), "{:.2f}".format(y), '11', color, 'white', '2')
            svg.addText(letra, "{:.2f}".format(x), "{:.2f}".format(y + 5), f, '13',
                        "text-anchor: middle; font-weight: bold; fill: white;")

        # Ejes
        svg.addLine(str(self.MARGEN_IZQ), str(self.MARGEN_SUP),
                    str(self.MARGEN_IZQ), str(base), 'black', '2')
        svg.addLine(str(self.MARGEN_IZQ), str(base), str(derecha), str(base), 'black', '2')

        # Títulos de los ejes (texto horizontal y texto vertical)
        svg.addText('Distancia desde la salida (km)',
                    str(self.MARGEN_IZQ + self.ancho_util / 2), str(self.ALTO - 15),
                    f, '14', "text-anchor: middle;")
        svg.addText('Altitud (m)', '22', str(self.MARGEN_SUP + self.alto_util / 2),
                    f, '14', "text-anchor: middle;",
                    "rotate(-90 22 {:.2f})".format(self.MARGEN_SUP + self.alto_util / 2))

    @staticmethod
    def ejecutar(archivo_entrada="etapaEsquema.xml", archivo_salida="altimetria.svg"):
        """
        Punto de entrada del programa (método de clase, sin funciones sueltas)
        """
        print("Iniciando generación de la altimetría a partir de XML...")

        # 1. Leemos los datos del XML
        etapa = EtapaAltimetria(archivo_entrada)
        etapa.leer_datos()

        # 2. Creamos el SVG (con viewBox y ancho visible de 640 px) y dibujamos el perfil
        nuevoSVG = Svg(EtapaAltimetria.ANCHO, EtapaAltimetria.ALTO, EtapaAltimetria.ANCHO_VISIBLE)
        etapa.dibujar(nuevoSVG)

        # 3. Escribimos el archivo final
        nuevoSVG.escribir(archivo_salida)
        print("Creado el archivo: ", archivo_salida)


if __name__ == "__main__":
    EtapaAltimetria.ejecutar()
