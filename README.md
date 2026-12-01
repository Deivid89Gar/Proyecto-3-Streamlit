# Proyecto 4 – Red de transporte con SQLite

**Programación III · Unidad 4** · David García Magallón

## ¿Qué es este programa?

Es una pequeña aplicación web para guardar una red de transporte: cada
"nodo" es una estación (A, B, C…) y cada "conexión" es un tramo entre dos
estaciones con una distancia (peso). Con esa red, el programa encuentra el
camino más corto entre dos estaciones usando el algoritmo de **Dijkstra**.

En el Proyecto 3 los datos se guardaban en un archivo `nodos.csv`. En este
proyecto se cambiaron a una base de datos **SQLite** (`nodos.db`), que es
más segura: no deja guardar datos repetidos, vacíos o con distancias
negativas, y los nombres de las estaciones se guardan una sola vez.

## ¿Cómo funciona?

1. Al abrir la app se lee la base de datos **una sola vez** y la red se
   guarda en la memoria de la sesión (`st.session_state`).
2. En **Registrar conexión** se elige (o se escribe) el origen, el destino y
   el peso. Se limpian los espacios, se revisa que no haya campos vacíos y
   que el peso sea mayor que cero, y se guarda en la base.
3. En **Ver red** aparece el mapa del grafo y la tabla con los registros,
   que se obtienen con una consulta `JOIN` entre las dos tablas.
4. En **Editar / eliminar** se puede cambiar el peso de un tramo o borrarlo.
5. En **Ruta más corta** se eligen dos estaciones de una lista (ya no se
   escriben a mano) y se muestra el camino, su costo total y cada tramo.

Cada vez que algo cambia en la base, la memoria se actualiza para que la
pantalla siempre muestre lo mismo que hay guardado.

### Base de datos

| Tabla        | Columnas                                          | Reglas                                                                 |
|--------------|---------------------------------------------------|------------------------------------------------------------------------|
| `nodos`      | `id_nodo`, `nombre`                               | `PRIMARY KEY`, `NOT NULL`, `UNIQUE` (un nombre no se repite)           |
| `conexiones` | `id_conexion`, `id_origen`, `id_destino`, `peso`  | `PRIMARY KEY`, `FOREIGN KEY` a `nodos`, `NOT NULL`, `CHECK(peso > 0)`, origen ≠ destino, tramo A‑B único |

Todas las consultas usan marcadores `?` (nunca se pega texto del usuario en
el SQL). La primera vez que se crea `nodos.db`, las filas válidas del
`nodos.csv` del Proyecto 3 se pasan automáticamente a la base.

### Organización del código

El Proyecto 4 está en la misma carpeta y repositorio del Proyecto 3. Se
eliminó el código de consola (`main.py`) y la lectura del CSV
(`io_handler.py`); la versión anterior sigue en el historial de git.

```
Proyecto-3-Streamlit/
├── app.py                # Interfaz en Streamlit (sin sqlite3 ni pandas)
├── db_handler.py         # sqlite3 y pandas: esquema, JOIN y CRUD
├── grafos.py             # Clases Nodo, Grafo y Dijkstra + validaciones
├── nodos.db              # Base de datos SQLite con datos de prueba
├── nodos.csv             # Datos del Proyecto 3 (origen de la migración)
├── consultas_dbeaver.sql # Consultas para revisar la base en DBeaver
├── test_proyecto4.py     # Pruebas automáticas
├── requirements.txt      # Librerías y versiones
└── README.md
```

## Herramientas utilizadas

- **Python 3.13.7** (incluye el módulo `sqlite3`, SQLite 3.50.4)
- **Streamlit 1.67.0** – interfaz web
- **pandas 3.0.6** – leer la consulta `JOIN` y migrar el CSV
- **flake8 7.5.0** – revisar el estilo PEP 8
- **DBeaver** – revisar las tablas, llaves y registros de `nodos.db`
- **Git y GitHub** – control de versiones

## ¿Cómo ejecutarlo?

Desde la carpeta del repositorio:

```powershell
py -m pip install -r requirements.txt
streamlit run app.py
```

Si Windows dice que no reconoce `streamlit`, usar:

```powershell
py -m streamlit run app.py
```

Pruebas y revisión de estilo:

```powershell
py -m unittest -v
py -m flake8
```

## Revisión con DBeaver

1. **Base de datos → Nueva conexión → SQLite → Siguiente**.
2. En *Path* elegir el archivo `nodos.db` de esta carpeta (la ruta exacta
   aparece en la barra lateral de la app) y dar **Finalizar**. Si lo pide,
   descargar el driver de SQLite.
3. Abrir **nodos.db → Tables** para ver `nodos` y `conexiones`; en la
   pestaña *Properties → Columns / Foreign Keys / Constraints* se ven las
   llaves y restricciones, y en *Data* los registros.
4. Clic derecho en la conexión → **Ver diagrama** para ver la relación entre
   las dos tablas.
5. Abrir `consultas_dbeaver.sql` en un editor SQL y ejecutar las consultas
   (estructura, llaves foráneas y el `JOIN`).

> Si se edita algo en DBeaver hay que guardar (commit) los cambios y luego
> usar **Recargar desde nodos.db** en la app.

## Conclusión de la materia

**¿Qué aprendí en Programación III?**
Aprendí a organizar un programa en clases y en varios archivos, cada uno
con su propia tarea. Empezamos con un grafo y el algoritmo de Dijkstra en
consola, luego lo guardamos en un archivo CSV, después le hicimos una
página web con Streamlit y al final lo pasamos a una base de datos SQLite.
También aprendí a manejar errores con `try-except` para que el programa no
se cierre, a usar Git y GitHub para guardar mis avances y a revisar mi
código con flake8.

**¿Qué temas o dinámicas me gustaron más?**
Lo que más me gustó fue que todo el semestre trabajamos sobre el mismo
proyecto, porque así vi cómo un programa sencillo de consola se convirtió
en una aplicación web con base de datos. También me gustó Streamlit,
porque con poco código se ve una página bonita, y ver mis tablas en DBeaver.

**¿Qué no me gustó?**
Al principio me costó entender cómo funciona Dijkstra paso a paso, y
algunas reglas de estilo de flake8 se me hacían muy estrictas, como el
largo de las líneas.

**¿En qué puedo mejorar?**
Puedo mejorar en escribir pruebas desde el inicio y no al final, en hacer
commits más seguido con mensajes claros y en practicar más SQL, sobre todo
las consultas con `JOIN`.
