class Carrusel {
    // Atributos públicos
    busqueda;
    actual;
    maximo;
    fotografias;

    constructor(busqueda) {
        this.busqueda = busqueda;
        this.actual = 0;
        this.maximo = 4;
        this.fotografias = [];
    }

    // Llamada AJAX con jQuery al feed público de Flickr (JSON)
    getFotografias() {
        const url = "https://api.flickr.com/services/feeds/photos_public.gne?jsoncallback=?";
        $.getJSON(url, {
            tags: this.busqueda,
            tagmode: "all",
            format: "json"
        })
            .done((datos) => {
                this.procesarJSONFotografias(datos);
                this.mostrarFotografias();
            })
            .fail(() => {
                $("main").append($("<p>").text("No se han podido cargar las fotografías de Flickr."));
            });
    }

    // Se guardan 5 fotografías distintas con el sufijo _z (640 px en el lado mayor)
    procesarJSONFotografias(datos) {
        this.fotografias = [];
        $.each(datos.items, (indice, foto) => {
            if (this.fotografias.length > this.maximo) {
                return false; // ya hay 5 fotografías
            }
            const url = foto.media.m.replace("_m.", "_z.");
            const repetida = this.fotografias.some(f => f.url === url);
            if (!repetida) {
                this.fotografias.push({
                    url: url,
                    titulo: foto.title.trim() !== "" ? foto.title : "Fotografía de La Vuelta 2026"
                });
            }
        });
    }

    // Muestra la primera fotografía y programa el cambio cada 3 segundos
    mostrarFotografias() {
        if (this.fotografias.length === 0) {
            return;
        }
        const primera = this.fotografias[0];
        const articulo = $("<article>");
        articulo.append($("<h2>").text("Instantáneas de LaVuelta"));
        articulo.append($("<img>").attr("src", primera.url).attr("alt", primera.titulo));
        // Justo debajo del encabezado de la página, para que quede encima de las noticias
        $("main > h2").after(articulo);

        setInterval(this.cambiarFotografia.bind(this), 3000);
    }

    cambiarFotografia() {
        this.actual = this.actual < this.maximo ? this.actual + 1 : 0;
        const foto = this.fotografias[this.actual % this.fotografias.length];
        $("article h2 + img").attr("src", foto.url).attr("alt", foto.titulo);
    }
}

const carrusel = new Carrusel("lavuelta2026");
carrusel.getFotografias();
