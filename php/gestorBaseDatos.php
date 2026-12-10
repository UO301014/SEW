<?php
/*
 * Clase GestorBaseDatos - Capa de Modelo y Persistencia (LaVuelta2026)
 * 
 * Gestiona la conexión con el servidor MySQL, la creación y mantenimiento de la
 * base de datos en Tercera Forma Normal (3FN), la importación de datos desde
 * ficheros heterogéneos (SQL, CSV, JSON y XML), la extracción web mediante scraping
 * y las consultas SQL necesarias para generar las clasificaciones oficiales de LaVuelta 2026.
 *
 * v1 - Jaime Solís Martínez 
 * v2 - B. Cristina Pelayo García-Bustelo
 */

declare(strict_types=1);
require_once 'scraper.php';

class GestorBaseDatos
{
    /* URL base que contiene las clasificaciones para usar en el scraper */
    private string $urlBaseEtapa = "https://www.lavuelta.es/es/clasificaciones/etapa-";

    /* Datos de conexión al servidor MySQL y nombre de la base de datos */
    private string $server;
    private string $username;
    private string $password;
    private string $database;

    public function __construct()
    {
        $this->server = "localhost";
        $this->username = "DBUSERSEW";
        $this->password = "DBPSWDSEW";
        $this->database = "lavuelta2026";
    }
    
    /* Establece una conexión con el servidor de bases de datos MySQL */
    private function conectarServidor(): mysqli
    {
        try {
            return new mysqli($this->server, $this->username, $this->password);
        } catch (mysqli_sql_exception $e) {
            throw new Exception("No se pudo conectar con el servidor de base de datos: " . $e->getMessage());
        }
    }   

    /* Establece una conexión con la base de datos */
    private function conectarBaseDatos(): mysqli
    {
        try {
            $conexion = new mysqli($this->server, $this->username, $this->password, $this->database);
            $conexion->set_charset("utf8mb4"); /* Codificación de caracteres para nombres con tildes */
            return $conexion;
        } catch (mysqli_sql_exception $e) {
            throw new Exception("No se pudo conectar con la base de datos '{$this->database}': " . $e->getMessage());
        }
    }

    /* Lee y valida el contenido de un archivo .sql ubicado en la carpeta scripts-SQL */
    private function leerScriptSQL(string $nombreScript): string
    {
        $ruta = __DIR__ . "/scripts-SQL/" . $nombreScript;

        if (!file_exists($ruta)) {
            throw new Exception("No se encuentra el archivo '$ruta'.");
        }

        $contenido = file_get_contents($ruta);
        if ($contenido === false) {
            throw new Exception("No se pudo leer el contenido de '$ruta'.");
        }

        return $contenido;
    }

    /* TODO: Crea la base de datos y todas sus tablas ejecutando el script SQL inicial */
    /* Requiere control de excepciones y finally */
    public function crearBaseDatos(): string
    {
        $conexion = null;
        try {
            $sql = $this->leerScriptSQL("crearBD-Lavuelta2026.sql");
            $conexion = $this->conectarServidor();

            /* El script tiene varias sentencias: se envían todas y se recorren sus resultados */
            $conexion->multi_query($sql);
            do {
                if ($resultado = $conexion->store_result()) {
                    $resultado->free();
                }
            } while ($conexion->more_results() && $conexion->next_result());

            return "Base de datos '{$this->database}' creada correctamente.";
        } catch (Exception $e) {
            return "Error al crear la base de datos: " . $e->getMessage();
        } finally {
            $conexion?->close();
        }
    }

    /* Elimina por completo la base de datos (estructura y datos) ejecutando el script SQL de borrado */
    public function borrarBaseDatos(): string
    {
        $conexion = null;
        try {
            $sql = $this->leerScriptSQL("borrarBD-Lavuelta2026.sql");
            $conexion = $this->conectarServidor();

            $conexion->multi_query($sql);
            do {
                if ($resultado = $conexion->store_result()) {
                    $resultado->free();
                }
            } while ($conexion->more_results() && $conexion->next_result());

            return "Base de datos '{$this->database}' borrada correctamente.";
        } catch (Exception $e) {
            return "Error al borrar la base de datos: " . $e->getMessage();
        } finally {
            $conexion?->close();
        }
    }

    /* Vacía el contenido de todas las tablas ejecutando el script SQL de reinicialización */
    /* Las claves foráneas se reactivan en el finally aunque el script falle a mitad */
    public function inicializarBaseDatos(): string
    {
        $conexion = null;
        try {
            $sql = $this->leerScriptSQL("reinicializarBD-Lavuelta2026.sql");
            $conexion = $this->conectarServidor();

            $conexion->multi_query($sql);
            do {
                if ($resultado = $conexion->store_result()) {
                    $resultado->free();
                }
            } while ($conexion->more_results() && $conexion->next_result());

            return "Base de datos '{$this->database}' reinicializada: todas las tablas están vacías.";
        } catch (Exception $e) {
            return "Error al reinicializar la base de datos: " . $e->getMessage();
        } finally {
            if ($conexion !== null) {
                try {
                    $conexion->query("SET FOREIGN_KEY_CHECKS = 1");
                } catch (Exception $e) {
                    /* La conexión ya no admite consultas: no hay nada que reactivar */
                }
                $conexion->close();
            }
        }
    }

    /* Carga la información de las 21 etapas de la carrera desde el archivo en formato CSV (etapas.csv) */
    public function cargarCSV(): string
    {
        $conexion = null;
        $archivo = null;
        try {
            $sql = $this->leerScriptSQL("insertarEtapa.sql");
            $conexion = $this->conectarBaseDatos();
            $sentencia = $conexion->prepare($sql);

            $archivo = fopen(__DIR__ . "/etapas.csv", "r");
            if ($archivo === false) {
                throw new Exception("No se pudo abrir el archivo etapas.csv.");
            }

            fgetcsv($archivo, 0, ";", "\"", ""); /* Se descarta la cabecera */

            $insertadas = 0;
            while (($fila = fgetcsv($archivo, 0, ";", "\"", "")) !== false) {
                if (count($fila) < 5) {
                    continue; /* Línea vacía o incompleta */
                }
                $numero = (int) $fila[0];
                $fecha = trim($fila[1]);
                $salida = trim($fila[2]);
                $llegada = trim($fila[3]);
                $kilometros = (float) $fila[4]; /* "214.3 km" -> 214.3 */

                $sentencia->bind_param("isssd", $numero, $fecha, $salida, $llegada, $kilometros);
                $sentencia->execute();
                $insertadas++;
            }
            $sentencia->close();

            return "Etapas cargadas desde etapas.csv: $insertadas.";
        } catch (mysqli_sql_exception $e) {
            if ($e->getCode() === 1062) { /* Clave primaria duplicada */
                return "Las etapas ya estaban cargadas. Reinicializa la base de datos antes de volver a cargarlas.";
            }
            return "Error al cargar las etapas (CSV): " . $e->getMessage();
        } catch (Exception $e) {
            return "Error al cargar las etapas (CSV): " . $e->getMessage();
        } finally {
            if (is_resource($archivo)) {
                fclose($archivo);
            }
            $conexion?->close();
        }
    }

    /* Carga los equipos y sus corredores desde el archivo en formato JSON (lavuelta.json) */
    public function cargarJSON(): string
    {
        $conexion = null;
        try {
            $sqlEquipo = $this->leerScriptSQL("insertarEquipo.sql");
            $sqlCorredor = $this->leerScriptSQL("insertarCorredor.sql");

            $contenido = file_get_contents(__DIR__ . "/../js/lavuelta.json");
            if ($contenido === false) {
                throw new Exception("No se pudo leer el archivo lavuelta.json.");
            }
            $datos = json_decode($contenido, true, 512, JSON_THROW_ON_ERROR);

            $conexion = $this->conectarBaseDatos();
            $sentenciaEquipo = $conexion->prepare($sqlEquipo);
            $sentenciaCorredor = $conexion->prepare($sqlCorredor);

            $numEquipos = 0;
            $numCorredores = 0;
            foreach ($datos["equipos"] as $indice => $equipo) {
                /* El JSON no trae identificador numérico: se usa el orden del equipo (1, 2, 3...) */
                $idEquipo = $indice + 1;
                $codigo = $equipo["codigo_uci"];
                $nombreEquipo = $equipo["nombre"];
                $sentenciaEquipo->bind_param("iss", $idEquipo, $codigo, $nombreEquipo);
                $sentenciaEquipo->execute();
                $numEquipos++;

                foreach ($equipo["corredores"] as $corredor) {
                    $dorsal = (int) $corredor["dorsal"];
                    $nombre = trim($corredor["nombre"] . " " . $corredor["apellidos"]);
                    $nacionalidad = $corredor["nacionalidad_codigo"];
                    $sentenciaCorredor->bind_param("issi", $dorsal, $nombre, $nacionalidad, $idEquipo);
                    $sentenciaCorredor->execute();
                    $numCorredores++;
                }
            }
            $sentenciaEquipo->close();
            $sentenciaCorredor->close();

            return "Cargados desde lavuelta.json: $numEquipos equipos y $numCorredores corredores.";
        } catch (mysqli_sql_exception $e) {
            if ($e->getCode() === 1062) { /* Clave primaria duplicada */
                return "Los equipos y corredores ya estaban cargados. Reinicializa la base de datos antes de volver a cargarlos.";
            }
            return "Error al cargar equipos y corredores (JSON): " . $e->getMessage();
        } catch (Exception $e) {
            return "Error al cargar equipos y corredores (JSON): " . $e->getMessage();
        } finally {
            $conexion?->close();
        }
    }

    /* Carga los abandonos de la carrera desde el archivo en formato XML (abandonos.xml) */
    public function cargarXML(): string
    {
        $conexion = null;
        try {
            $sql = $this->leerScriptSQL("insertarAbandono.sql");

            $contenido = file_get_contents(__DIR__ . "/abandonos.xml");
            if ($contenido === false) {
                throw new Exception("No se pudo leer el archivo abandonos.xml.");
            }
            $xml = new SimpleXMLElement($contenido);

            $conexion = $this->conectarBaseDatos();
            $sentencia = $conexion->prepare($sql);

            $insertados = 0;
            foreach ($xml->etapa as $etapa) {
                $numEtapa = (int) $etapa["numero"];
                foreach ($etapa->abandono as $abandono) {
                    $dorsal = (int) $abandono["dorsal"];
                    $motivo = trim((string) $abandono);
                    $sentencia->bind_param("iis", $dorsal, $numEtapa, $motivo);
                    $sentencia->execute();
                    $insertados++;
                }
            }
            $sentencia->close();

            return "Abandonos cargados desde abandonos.xml: $insertados.";
        } catch (mysqli_sql_exception $e) {
            if ($e->getCode() === 1062) { /* Clave primaria duplicada */
                return "Los abandonos ya estaban cargados. Reinicializa la base de datos antes de volver a cargarlos.";
            }
            if ($e->getCode() === 1452) { /* Clave foránea inexistente */
                return "No se pueden cargar los abandonos: carga antes las etapas (CSV) y los equipos y corredores (JSON).";
            }
            return "Error al cargar los abandonos (XML): " . $e->getMessage();
        } catch (Exception $e) {
            return "Error al cargar los abandonos (XML): " . $e->getMessage();
        } finally {
            $conexion?->close();
        }
    }

    /* Llama al scraper para obtener los corredores clasificados en una etapa concreta */
    /* Para la etapa 21 los datos se leen de etapa21.csv */
    private function descargarDatosEtapa(int $numEtapa): array
    {
        if ($numEtapa === 21) {
            /* Lee la información de la etapa 21 desde el fichero etapa21.csv y la devuelve */
            $archivo = null;
            try {
                $archivo = fopen(__DIR__ . "/etapa21.csv", "r");
                if ($archivo === false) {
                    throw new Exception("No se pudo abrir el archivo etapa21.csv.");
                }

                fgetcsv($archivo, 0, ";", "\"", ""); /* Se descarta la cabecera */

                $corredores = [];
                while (($fila = fgetcsv($archivo, 0, ";", "\"", "")) !== false) {
                    if (count($fila) < 8) {
                        continue;
                    }
                    $corredores[] = new Corredor(
                        trim($fila[0]), trim($fila[1]), trim($fila[2]), trim($fila[3]),
                        trim($fila[4]), trim($fila[5]), trim($fila[6]), trim($fila[7])
                    );
                }
                return $corredores;
            } finally {
                if (is_resource($archivo)) {
                    fclose($archivo);
                }
            }
        }

        /* Procesa la información de la etapa desde ScraperVuelta y la devuelve */
        $scraper = new ScraperVuelta($this->urlBaseEtapa . $numEtapa);
        return $scraper->procesar();
    }

    /* Vacía las clasificaciones previas y carga desde la etapa 1 hasta la etapa indicada utilizando el método descargarDatosEtapa */
    public function obtenerClasificacionEtapas(int $etapa): string
    {
        /* Descargar varias etapas de la web puede superar los 30 s por defecto de PHP */
        set_time_limit(600);

        $conexion = null;
        try {
            $sqlVaciar = $this->leerScriptSQL("vaciarClasificacionEtapa.sql");
            $sqlInsertar = $this->leerScriptSQL("insertarClasificacionEtapa.sql");

            $conexion = $this->conectarBaseDatos();
            $conexion->query($sqlVaciar);
            $sentencia = $conexion->prepare($sqlInsertar);

            $insertados = 0;
            $descartados = 0;
            for ($numEtapa = 1; $numEtapa <= $etapa; $numEtapa++) {
                foreach ($this->descargarDatosEtapa($numEtapa) as $corredor) {
                    /* Registro "Sin datos" de una etapa sin clasificación publicada */
                    if (!ctype_digit($corredor->dorsal) || $corredor->dorsal === "0") {
                        $descartados++;
                        continue;
                    }
                    $dorsal = (int) $corredor->dorsal;
                    $posicion = (int) $corredor->puesto;
                    $tiempo = $this->tiempoEnSegundos($corredor->tiempo);
                    $bonificacion = $this->tiempoEnSegundos($corredor->bonificacion);
                    $penalizacion = $this->tiempoEnSegundos($corredor->penalizacion);

                    try {
                        $sentencia->bind_param("iiiiii", $numEtapa, $dorsal, $posicion,
                                               $tiempo, $bonificacion, $penalizacion);
                        $sentencia->execute();
                        $insertados++;
                    } catch (mysqli_sql_exception $e) {
                        /* Dorsal que no está en la tabla corredores: se ignora ese registro */
                        $descartados++;
                    }
                }
            }
            $sentencia->close();

            return "Clasificaciones cargadas de la etapa 1 a la $etapa: $insertados registros"
                 . ($descartados > 0 ? " ($descartados descartados)." : ".");
        } catch (Exception $e) {
            return "Error al obtener las clasificaciones: " . $e->getMessage();
        } finally {
            $conexion?->close();
        }
    }
    
    /* Método que abre una única conexión, detecta cual es la última etapa y devuelve todos los datos de las clasificaciones */
    /* Los errores se relanzan para que el controlador muestre el aviso en la vista */
    public function obtenerDatosClasificaciones(): array
    {
        $datos = [
            'etapaActual' => 0,
            'infoEtapa'   => '',
            'etapa'       => [],
            'general'     => [],
            'equipos'     => []
        ];

        $conexion = null;
        try {
            $conexion = $this->conectarBaseDatos();

            $resultado = $conexion->query($this->leerScriptSQL("consultarUltimaEtapa.sql"));
            $ultima = (int) ($resultado->fetch_assoc()['ultima'] ?? 0);
            $resultado->free();

            if ($ultima === 0) {
                return $datos; /* Todavía no hay clasificaciones cargadas */
            }

            $datos['etapaActual'] = $ultima;
            $datos['infoEtapa'] = $this->obtenerInfoEtapa($conexion, $ultima);
            $datos['etapa'] = $this->obtenerClasificacionEtapaIndividual($conexion, $ultima);
            $datos['general'] = $this->obtenerClasificacionGeneral($conexion, $ultima);
            $datos['equipos'] = $this->obtenerClasificacionEquipos($conexion, $ultima);

            return $datos;
        } catch (mysqli_sql_exception $e) {
            throw new Exception("Error al consultar la base de datos: " . $e->getMessage());
        } finally {
            $conexion?->close();
        }
    }

    /* Devuelve el texto ("Salida > Llegada - dd/mm/aaaa") de una etapa concreta */
    private function obtenerInfoEtapa(mysqli $conexion, int $etapa): string
    {
        $sentencia = $conexion->prepare($this->leerScriptSQL("consultarInfoEtapa.sql"));
        $sentencia->bind_param("i", $etapa);
        $sentencia->execute();
        $fila = $sentencia->get_result()->fetch_assoc();
        $sentencia->close();

        if ($fila === null) {
            return "";
        }

        $fecha = DateTime::createFromFormat("Y-m-d", $fila['fecha'])->format("d/m/Y");
        return "{$fila['salida']} > {$fila['llegada']} - $fecha";
    }

    /* Clasificación individual de una etapa concreta */
    private function obtenerClasificacionEtapaIndividual(mysqli $conexion, int $etapa): array
    {
        $sentencia = $conexion->prepare($this->leerScriptSQL("consultarClasificacionEtapa.sql"));
        $sentencia->bind_param("i", $etapa);
        $sentencia->execute();
        $resultado = $sentencia->get_result();

        $clasificacion = [];
        while ($fila = $resultado->fetch_assoc()) {
            $clasificacion[] = [
                'posicion'     => $fila['posicion'],
                'dorsal'       => $fila['dorsal'],
                'ciclista'     => $fila['ciclista'],
                'nacionalidad' => $fila['nacionalidad'],
                'equipo'       => $fila['equipo'],
                'tiempo'       => $fila['tiempo']
            ];
        }
        $sentencia->close();

        return $clasificacion;
    }

    /* Clasificación general individual acumulada hasta $hastaEtapa */
    /* El tiempo ya descuenta las bonificaciones y suma las penalizaciones (lo hace la consulta) */
    private function obtenerClasificacionGeneral(mysqli $conexion, int $hastaEtapa): array
    {
        $sentencia = $conexion->prepare($this->leerScriptSQL("consultarClasificacionGeneral.sql"));
        $sentencia->bind_param("ii", $hastaEtapa, $hastaEtapa);
        $sentencia->execute();
        $resultado = $sentencia->get_result();

        $clasificacion = [];
        $posicion = 1;
        while ($fila = $resultado->fetch_assoc()) {
            $clasificacion[] = [
                'posicion'     => $posicion++,
                'dorsal'       => $fila['dorsal'],
                'ciclista'     => $fila['ciclista'],
                'nacionalidad' => $fila['nacionalidad'],
                'equipo'       => $fila['equipo'],
                'tiempo'       => $fila['tiempo_total']
            ];
        }
        $sentencia->close();

        return $clasificacion;
    }

    /* Clasificación general por equipos hasta $hastaEtapa (suma de los 3 mejores tiempos por etapa) */
    private function obtenerClasificacionEquipos(mysqli $conexion, int $hastaEtapa): array
    {
        $sentencia = $conexion->prepare($this->leerScriptSQL("consultarClasificacionEquipos.sql"));
        $sentencia->bind_param("i", $hastaEtapa);
        $sentencia->execute();
        $resultado = $sentencia->get_result();

        /* 1. Se agrupan los tiempos por etapa y equipo (la consulta los da ordenados de menor a mayor) */
        $tiemposPorEtapa = [];
        $equipos = [];
        while ($fila = $resultado->fetch_assoc()) {
            $tiemposPorEtapa[$fila['etapa']][$fila['id_equipo']][] = (int) $fila['tiempo_segundos'];
            $equipos[$fila['id_equipo']] = ['codigo_uci' => $fila['codigo_uci'], 'equipo' => $fila['equipo']];
        }
        $sentencia->close();

        /* 2. En cada etapa solo cuentan los 3 mejores tiempos de cada equipo; 3. se suman todas las etapas */
        $totales = [];
        foreach ($tiemposPorEtapa as $tiemposEquipos) {
            foreach ($tiemposEquipos as $idEquipo => $tiempos) {
                $totales[$idEquipo] = ($totales[$idEquipo] ?? 0) + array_sum(array_slice($tiempos, 0, 3));
            }
        }
        asort($totales);

        $clasificacion = [];
        $posicion = 1;
        foreach ($totales as $idEquipo => $segundos) {
            $clasificacion[] = [
                'posicion'   => $posicion++,
                'codigo_uci' => $equipos[$idEquipo]['codigo_uci'],
                'equipo'     => $equipos[$idEquipo]['equipo'],
                'tiempo'     => sprintf("%02d:%02d:%02d", intdiv($segundos, 3600),
                                        intdiv($segundos % 3600, 60), $segundos % 60)
            ];
        }

        return $clasificacion;
    }


    /* Convierte cadenas de tiempo ("04h 58' 01''", "B : 10''") a segundos enteros */
    private function tiempoEnSegundos(string $tiempo): int
    {
        $limpio = trim(str_replace(['B :', 'P :', '+', 'h', "''", "'"], ' ', $tiempo));

        if ($limpio === '' || $limpio === '-') {
            return 0;
        }

        $partes = array_map('intval', preg_split('/\s+/', $limpio));

        if (count($partes) === 3) {
            return ($partes[0] * 3600) + ($partes[1] * 60) + $partes[2];
        }
        if (count($partes) === 2) {
            return ($partes[0] * 60) + $partes[1];
        }

        return $partes[0] ?? 0;
    }

} // Fin de la clase GestorBaseDatos
