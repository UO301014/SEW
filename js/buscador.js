class Buscador {
    // Atributos públicos
    lupa;
    campo;
    aviso;

    constructor() {
        this.lupa = document.querySelector("search label img");
        this.campo = document.querySelector("search input");
        this.aviso = null;

        if (this.lupa) {
            this.lupa.addEventListener("click", this.buscar.bind(this));
        }
        if (this.campo) {
            this.campo.addEventListener("keypress", (evento) => {
                if (evento.key === "Enter") {
                    this.buscar();
                }
            });
        }
    }

    buscar() {
        this.limpiar_busqueda();

        const resultados = [];
        const texto = this.campo.value.trim();
        if (texto === "") {
            return;
        }

        // 1) Expresión regular global e insensible a mayúsculas/minúsculas
        const regexp = new RegExp(texto, "gi");

        // 2) Nodos de texto del body
        const recorrido = document.createTreeWalker(document.querySelector("body"), NodeFilter.SHOW_TEXT);

        // 3) Primer nodo
        let nodo = recorrido.nextNode();

        // 4) Se guardan los nodos cuyo texto contiene la búsqueda
        while (nodo) {
            regexp.lastIndex = 0; // test() con 'g' recuerda la última posición
            if (regexp.test(nodo.textContent)) {
                resultados.push(nodo);
            }
            nodo = recorrido.nextNode();
        }

        // 5) Se resalta cada aparición con <mark>
        resultados.forEach(node => {
            const partes = node.textContent.split(new RegExp(`(${texto})`, "gi"));
            node.replaceWith(...partes.map((parte, indice) => {
                if (indice % 2 === 0) return document.createTextNode(parte);
                const marca = document.createElement("mark");
                marca.textContent = parte;
                return marca;
            }));
        });

        // 6) Se informa del resultado y se baja hasta la primera aparición
        this.avisar(texto);
        this.mostrar_primero();
    }

    // Escribe junto al buscador cuántas veces aparece el texto en la página
    avisar(texto) {
        if (!this.aviso) {
            // <output> se anuncia en los lectores de pantalla al cambiar
            this.aviso = document.createElement("output");
            document.querySelector("search").after(this.aviso);
        }
        const total = document.querySelectorAll("mark").length;
        if (total === 0) {
            this.aviso.textContent = `«${texto}» no aparece en esta página`;
        } else {
            this.aviso.textContent = total === 1 ? "1 resultado" : `${total} resultados`;
        }
    }

    // Desplaza la página hasta el primer resultado, con preferencia por el contenido
    // principal (el texto también puede estar en el menú o en las migas)
    mostrar_primero() {
        let primero = document.querySelector("main mark");
        if (!primero) {
            primero = document.querySelector("mark");
        }
        if (primero) {
            primero.scrollIntoView({ block: "center" });
        }
    }

    limpiar_busqueda() {
        if (this.aviso) {
            this.aviso.textContent = "";
        }
        document.querySelectorAll("mark").forEach(marca => {
            marca.replaceWith(document.createTextNode(marca.textContent));
        });
        document.body.normalize();
    }
}

const buscador = new Buscador();
