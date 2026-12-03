class Noticias {
    // Atributos públicos
    busqueda;
    url;

    constructor(busqueda) {
        this.busqueda = busqueda;
        this.url = "https://api.thenewsapi.com/v1/news/all";
    }

    // Llamada con fetch(); devuelve una promesa con el JSON de la respuesta
    buscar() {
        const parametros = new URLSearchParams({
            api_token: Claves.THENEWSAPI,
            search: this.busqueda,
            language: "es,en"
        });
        return fetch(`${this.url}?${parametros}`)
            .then(respuesta => {
                if (!respuesta.ok) {
                    throw new Error(`Error ${respuesta.status} al consultar TheNewsApi`);
                }
                return respuesta.json();
            });
    }

    // Extrae las noticias del JSON y las añade a index.html en una sección
    procesarInformacion(json) {
        const seccion = $("<section>");
        seccion.append($("<h3>").text("Noticias"));

        const noticias = json.data ?? [];
        if (noticias.length === 0) {
            seccion.append($("<p>").text("No se han encontrado noticias."));
        }

        noticias.forEach(noticia => {
            const articulo = $("<article>");
            articulo.append($("<h4>").text(noticia.title));
            articulo.append($("<p>").text(noticia.description || noticia.snippet || ""));
            const enlace = $("<a>")
                .attr("href", noticia.url)
                .attr("target", "_blank")
                .text(`Leer en ${noticia.source}`);
            articulo.append($("<p>").append(enlace));
            seccion.append(articulo);
        });

        $("main").append(seccion);
    }

    mostrarError() {
        const seccion = $("<section>");
        seccion.append($("<h3>").text("Noticias"));
        seccion.append($("<p>").text("No se han podido cargar las noticias."));
        $("main").append(seccion);
    }
}

const noticias = new Noticias('"La Vuelta" | "Vuelta a España" | "Picnic PostNL"');
noticias.buscar()
    .then(json => noticias.procesarInformacion(json))
    .catch(() => noticias.mostrarError());
