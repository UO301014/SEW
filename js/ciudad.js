class Ciudad {
    // Atributos públicos
    nombre;
    pais;
    gentilicio;
    cantidad_poblacion;
    coordenadas_centro; 

    constructor(nombre, pais, gentilicio) {
        this.nombre = nombre; 
        this.pais = pais; 
        this.gentilicio = gentilicio; 
    }

    rellenarAtributos(poblacion, coordenadas) {
        this.cantidad_poblacion = poblacion; 
        this.coordenadas_centro = coordenadas; 
    }   

    getCiudad() {
        return this.nombre; 
    }

    getPais() {
        return this.pais; 
    }

    getInformacionSecundaria() {
        return `<ul>
            <li>Gentilicio: ${this.gentilicio}</li>
            <li>Población: ${this.cantidad_poblacion}</li>
        </ul>`; 
    }

    escribeCoordenadas() {
        const primeraSeccion = document.querySelector("section"); 
        if (primeraSeccion) {
            const parrafo = document.createElement("p"); 
            parrafo.textContent = `Coordenadas: ${this.coordenadas_centro}`; 
            primeraSeccion.appendChild(parrafo);
        }
    }

    // Llamada AJAX con jQuery a OpenWeatherMap pidiendo la respuesta en XML.
    // Se consulta el tiempo actual en el punto de salida de la etapa.
    getMeteorologia() {
        $.ajax({
            dataType: "xml",
            url: "https://api.openweathermap.org/data/2.5/weather",
            method: "GET",
            data: {
                lat: 43.73953629540799,
                lon: 7.427531069277956,
                mode: "xml",
                units: "metric",
                lang: "es",
                appid: Claves.OPENWEATHERMAP
            },
            success: (datos) => {
                this.procesarXML(datos);
            },
            error: () => {
                $("main").append($("<p>").text("No se ha podido obtener la información meteorológica."));
            }
        });
    }

    // Extrae del XML los datos que se muestran y crea la sección
    procesarXML(datos) {
        const xml = $(datos);
        const horaLocal = (utc) => new Date(utc + "Z").toLocaleTimeString("es-ES",
            { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Monaco" });

        const temperatura = xml.find("temperature").attr("value");
        const sensacion = xml.find("feels_like").attr("value");
        const humedad = xml.find("humidity").attr("value");
        const presion = xml.find("pressure").attr("value");
        const velocidadViento = xml.find("wind > speed").attr("value");
        const direccionViento = xml.find("wind > direction").attr("value");
        const nombreDireccion = xml.find("wind > direction").attr("name");
        const salidaSol = horaLocal(xml.find("city > sun").attr("rise"));
        const puestaSol = horaLocal(xml.find("city > sun").attr("set"));
        const icono = xml.find("weather").attr("icon");
        const descripcion = xml.find("weather").attr("value");

        const hoy = new Date().toLocaleDateString("es-ES",
            { day: "2-digit", month: "2-digit", year: "numeric" });

        const seccion = $("<section>");
        seccion.append($("<h3>").text(`El tiempo meteorológico hoy (${hoy})`));
        seccion.append($("<img>")
            .attr("src", `https://openweathermap.org/img/wn/${icono}@2x.png`)
            .attr("alt", `Icono del tiempo: ${descripcion}`));

        const lista = $("<ul>");
        lista.append($("<li>").text(`Temperatura: ${temperatura} °C`));
        lista.append($("<li>").text(`Sensación térmica: ${sensacion} °C`));
        lista.append($("<li>").text(`Humedad: ${humedad} %`));
        lista.append($("<li>").text(`Presión atmosférica: ${presion} hPa`));
        lista.append($("<li>").text(`Viento: ${velocidadViento} m/s`));
        lista.append($("<li>").text(`Dirección del viento: ${direccionViento}° (${nombreDireccion ?? "sin datos"})`));
        lista.append($("<li>").text(`Salida del sol: ${salidaSol}`));
        lista.append($("<li>").text(`Puesta del sol: ${puestaSol}`));
        seccion.append(lista);

        $("main").append(seccion);
    }
}

// Instanciación del objeto
const miCiudad = new Ciudad("Mónaco", "Principado de Mónaco", "Monegasco");
miCiudad.rellenarAtributos(39150, "43.7384° N, 7.4246° E");

// Crear elemento <section> y encabezado <h3>
const nuevaSeccion = document.createElement('section');
const encabezadoH3 = document.createElement('h3'); 
encabezadoH3.textContent = `${miCiudad.getCiudad()} - ${miCiudad.getPais()}`;

// Añadir <h3> e información secundaria a la sección
nuevaSeccion.appendChild(encabezadoH3); 
nuevaSeccion.insertAdjacentHTML("beforeend", miCiudad.getInformacionSecundaria()); 

// Buscar el <h2> de meteorología
const encabezadosH2 = document.querySelectorAll("h2"); 
let h2Meteorologia = null; 

encabezadosH2.forEach(h2 => { 
    const texto = h2.textContent.toLowerCase();
    if (texto.includes("meteorología") || texto.includes("meteorologia")) {
        h2Meteorologia = h2;
    }
});

// Insertar la sección tras el <h2>
if (h2Meteorologia) {
    h2Meteorologia.insertAdjacentElement("afterend", nuevaSeccion); 
}

// Añadir coordenadas como párrafo final
miCiudad.escribeCoordenadas();

// Tiempo meteorológico actual en la salida de la etapa
miCiudad.getMeteorologia();