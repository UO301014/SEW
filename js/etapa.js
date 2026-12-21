class Etapa {
    // Atributos públicos
    xml;
    documento;
    estado;

    constructor() {
        this.xml = null;
        this.documento = null;
        // Párrafo para avisar al usuario de lo que pasa con el archivo (mejora de la tanda 2)
        this.estado = $("<p>").attr("role", "status");
        $("#archivoXML").after(this.estado);
        $("#archivoXML").on("change", this.cargarArchivo.bind(this));
        this.avisarSinArchivo();
    }

    avisarSinArchivo() {
        this.estado.text("Todavía no se ha cargado ningún archivo. Elige etapaEsquema.xml para ver la etapa.");
    }

    // Lee con el API File el archivo XML elegido por el usuario
    cargarArchivo(evento) {
        const archivo = evento.target.files[0];
        if (!archivo) {
            this.avisarSinArchivo();
            return;
        }
        const lector = new FileReader();
        lector.onload = () => {
            this.xml = lector.result;
            if (this.esEtapa()) {
                this.procesarXML();
                this.estado.text(`Archivo ${archivo.name} cargado correctamente.`);
            } else {
                this.rechazarArchivo(archivo.name);
            }
        };
        lector.readAsText(archivo);
    }

    // Comprueba que el archivo es un XML correcto y que tiene el número de la etapa
    esEtapa() {
        try {
            this.documento = $($.parseXML(this.xml));
        } catch (error) {
            return false;
        }
        return this.documento.find("numero").length > 0;
    }

    rechazarArchivo(nombre) {
        this.estado.text(`No se ha podido cargar ${nombre}: no es un archivo de etapa válido. Elige etapaEsquema.xml.`);
        $("#archivoXML").val("");   // permite volver a elegir el mismo archivo
    }

    procesarXML() {
        this.actualizarTitulo();
        this.generarInformacionGeneral();
        this.generarClasificaciones();
        this.generarMultimedia();
        this.generarAltimetria();

        const cargador = new CargadorKML();
        cargador.leerArchivoKML();

        this.limpiarSelector();
    }

    // Devuelve el texto del primer elemento que cumple el selector
    texto(selector, nodo) {
        if (!nodo) {
            nodo = this.documento;
        }
        return nodo.find(selector).first().text().trim();
    }

    // Convierte una fecha AAAA-MM-DD en DD/MM/AAAA
    formatearFecha(fecha) {
        const partes = fecha.split("-");
        return `${partes[2]}/${partes[1]}/${partes[0]}`;
    }

    // Convierte una duración del XML (PT10M57S) en texto legible (10 min 57 s)
    formatearDuracion(duracion) {
        return duracion.replace("PT", "").replace("H", " h ").replace("M", " min ").replace("S", " s").trim();
    }

    // Texto con las coordenadas de un punto (salida o meta)
    coordenadas(nodo) {
        const longitud = this.texto("longitud_coord", nodo);
        const latitud = this.texto("latitud_coord", nodo);
        const altitud = this.texto("altitud_coord", nodo);
        return `latitud ${latitud}, longitud ${longitud}, altitud ${altitud} m`;
    }

    actualizarTitulo() {
        const numero = this.texto("numero");
        const salida = this.texto("salida");
        const llegada = this.texto("llegada");
        const fecha = this.formatearFecha(this.texto("fecha"));
        $("main > h2").text(`Etapa ${numero}: ${salida} a ${llegada} (${fecha})`);
    }

    generarInformacionGeneral() {
        const seccion = $("<section>");
        seccion.append($("<h3>").text("Datos"));

        const datos = $("<ul>");
        datos.append($("<li>").text(`Longitud: ${this.texto("longitud")} km`));
        datos.append($("<li>").text(`Desnivel: ${this.texto("desnivel")} m`));
        datos.append($("<li>").text(`Coordenadas de la salida: ${this.coordenadas(this.documento.find("salida_coord"))}`));
        datos.append($("<li>").text(`Coordenadas de la meta: ${this.coordenadas(this.documento.find("llegada_coord"))}`));
        datos.append($("<li>").text(`Tiempo del ganador: ${this.formatearDuracion(this.texto("tiempo_ganador"))}`));
        seccion.append(datos);

        seccion.append($("<h4>").text("Referencias"));
        const referencias = $("<ul>");
        this.documento.find("referencia").each((indice, nodo) => {
            const url = $(nodo).text().trim();
            const enlace = $("<a>").attr("href", url).attr("target", "_blank").text(url);
            referencias.append($("<li>").append(enlace));
        });
        seccion.append(referencias);

        $("main").append(seccion);
    }

    generarClasificaciones() {
        const seccion = $("<section>");
        seccion.append($("<h3>").text("Clasificaciones"));

        this.generarLista(seccion, "Clasificación de la etapa", "corredor_etapa", "nombre_corredor", "equipo");
        this.generarLista(seccion, "Clasificación general", "corredor_general", "nombre_corredor", "equipo");
        this.generarLista(seccion, "Clasificación general por equipos", "equipo_c", "nombre_equipo", null);

        $("main").append(seccion);
    }

    // Añade a la sección un <h4> y una lista ordenada con una clasificación
    generarLista(seccion, titulo, selector, nombre, detalle) {
        seccion.append($("<h4>").text(titulo));
        const lista = $("<ol>");
        this.documento.find(selector).each((indice, nodo) => {
            const elemento = $(nodo);
            let texto = this.texto(nombre, elemento);
            if (detalle) {
                texto += ` (${this.texto(detalle, elemento)})`;
            }
            const diferencia = this.texto("diferencia_tiempo", elemento);
            if (diferencia) {
                texto += ` +${this.formatearDuracion(diferencia)}`;
            }
            lista.append($("<li>").text(texto));
        });
        seccion.append(lista);
    }

    generarMultimedia() {
        const seccion = $("<section>").addClass("galeria");
        seccion.append($("<h3>").text("Multimedia"));

        this.documento.find("fotografia").each((indice, nodo) => {
            const ruta = $(nodo).text().trim();
            // multimedia/salida_monaco.jpg -> salida monaco
            const nombre = ruta.split("/")[1].split(".")[0].split("_").join(" ");
            seccion.append($("<img>").attr("src", ruta).attr("alt", `Fotografía de la etapa: ${nombre}`));
        });

        this.documento.find("video").each((indice, nodo) => {
            const video = $("<video>").attr("controls", "");
            video.append($("<source>").attr("src", $(nodo).text().trim()).attr("type", "video/mp4"));
            seccion.append(video);
        });

        this.documento.find("sonido").each((indice, nodo) => {
            const audio = $("<audio>").attr("controls", "");
            audio.append($("<source>").attr("src", $(nodo).text().trim()).attr("type", "audio/mpeg"));
            seccion.append(audio);
        });

        $("main").append(seccion);
    }

    generarAltimetria() {
        const seccion = $("<section>");
        seccion.append($("<h3>").text("Altimetría"));
        // En móviles la figura se desliza en horizontal (layout.css);
        // tabindex permite desplazarla también con el teclado
        const figura = $("<figure>").attr("tabindex", "0");
        figura.append($("<img>")
            .attr("src", "xml/altimetria.svg")
            .attr("alt", "Gráfico de altimetría de la etapa"));
        seccion.append(figura);
        $("main").append(seccion);
    }

    limpiarSelector() {
        $("label[for='archivoXML']").remove();
        $("#archivoXML").remove();
    }
}

class CargadorKML {
    // Atributos públicos
    ruta_kml;
    xml;
    puntos_kml;
    salida;
    seccion;

    constructor() {
        this.ruta_kml = "xml/etapa.kml";
        this.xml = null;
        this.puntos_kml = [];
        this.salida = null;
    }

    // Lee el archivo KML del proyecto con fetch()
    leerArchivoKML() {
        // La sección del mapa se crea ya para que quede debajo de la altimetría
        this.seccion = $("<section>");
        $("main").append(this.seccion);

        fetch(this.ruta_kml)
            .then(respuesta => respuesta.text())
            .then(texto => {
                this.xml = texto;
                this.procesarArchivoKML();
                this.insertarCapaKML();
            })
            .catch(() => {
                this.seccion.append($("<p>").text("No se ha podido cargar el archivo KML de la etapa."));
            });
    }

    // Guarda todos los puntos [latitud, longitud] del KML y el punto de salida
    procesarArchivoKML() {
        const documento = new DOMParser().parseFromString(this.xml, "application/xml");

        // Cada <Point> tiene un <coordinates> con "longitud,latitud,altitud"
        documento.querySelectorAll("Point coordinates").forEach(nodo => {
            const valores = nodo.textContent.trim().split(",");
            const longitud = Number(valores[0]);
            const latitud = Number(valores[1]);
            this.puntos_kml.push([latitud, longitud]);
        });

        // El primer punto del KML es la salida de la etapa
        this.salida = this.puntos_kml[0];
    }

    // Mapa dinámico de Leaflet con la ruta y un marcador en la salida
    insertarCapaKML() {
        this.seccion.append($("<h3>").text("Mapa dinámico"));
        const contenedor = $("<div>");
        this.seccion.append(contenedor);

        const mapa = L.map(contenedor[0]).setView(this.salida, 14);
        L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
            maxZoom: 19,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        }).addTo(mapa);

        L.marker(this.salida).addTo(mapa).bindPopup("Salida de la etapa");
        L.polyline(this.puntos_kml, { color: "#9e0000", weight: 4 }).addTo(mapa);
    }
}

const etapa = new Etapa();
