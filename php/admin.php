<?php
//Declarar el uso estricto de tipos
declare(strict_types=1);
//Cargar controladorAdmin.php
require_once 'controladorAdmin.php';
//Crear instancia de la clase ControladorAdmin
$controlador = new ControladorAdmin();
//Invocar al metodo para obtener el contenido completo que se incorpora a <main> de Admin
$contenidoMain = $controlador->obtenerContenidoMain();
?>
<!DOCTYPE HTML>
<html lang="es">
<head>
    <!-- Datos que describen el documento -->
    <meta charset="UTF-8" />
    <title>LaVuelta2026: Administración</title>

    <meta name="author" content="Daniel Suárez Sánchez" />
    <meta name="description" content="Documento admin.php del proyecto LaVuelta2026: zona privada de administración de la base de datos" />

    <meta name="viewport" content="width=device-width, initial-scale=1.0" />

    <!--Enlace a las hojas de estilo-->
    <link rel="stylesheet" type="text/css" href="../estilo/estilo.css" />
    <link rel="stylesheet" type="text/css" href="../estilo/layout.css" />
    <link href="../multimedia/favicon.ico" rel="icon" />
    <script src="../js/menu.js" defer></script>
    <script src="../js/buscador.js" defer></script>
</head>

<body>
    <!-- contenido de admin.php  -->
    <header>
        <h1><a href="../index.html">LaVuelta2026</a></h1>
        <button type="button" aria-label="Abrir menú de navegación" aria-expanded="false">☰</button>
        <nav>
            <a title="Inicio de la página" href="../index.html">Inicio</a>
            <a title="Ciclista" href="../ciclista.html">Ciclista</a>
            <a title="Equipo" href="../equipo.html">Equipo</a>
            <a title="Etapa" href="../etapa.html">Etapa</a>
            <a title="Meteorologia" href="../meteorologia.html">Meteorologia</a>
            <a title="Clasificaciones" href="../clasificaciones.php">Clasificaciones</a>
            <a title="Juegos" href="../juegos.html">Juegos</a>
            <a title="Ayuda al usuario" href="../ayuda.html">Ayuda</a>
        </nav>
    </header>

    <!-- Herramientas -->
    <div>
        <search aria-label="Buscador">
            <label for="busqueda"><img src="../multimedia/buscador.png" alt="icono lupa" width="16" height="16" /></label>
            <input type="search" id="busqueda" aria-label="Buscar" placeholder="Buscar…" />
        </search>
        <a href="admin.php" title="Zona de administración" aria-current="page"><img src="../multimedia/admin.png" alt="icono admin" width="16" height="16" /> Admin</a>
    </div>

    <nav aria-label="migas">
        <ol>
            <li><a title="Inicio de la página" href="../index.html">Inicio</a></li>
            <li>>></li>
            <li>Admin</li>
        </ol>
    </nav>

    <main>
        <?= $contenidoMain ?>
    </main>

    <footer>
        <p>Daniel Suárez Sánchez</p>

        <address>
            <a href="mailto:UO301014@uniovi.es">UO301014@uniovi.es</a>
        </address>
    </footer>
</body>
</html>
