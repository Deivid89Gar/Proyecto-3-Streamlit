-- Consultas para revisar nodos.db desde DBeaver (Proyecto 4)
-- Abre este archivo en un editor SQL de DBeaver conectado a nodos.db
-- y ejecuta cada consulta con Ctrl+Enter (o todas con Alt+X).

-- 1) Estructura de las tablas (llaves, NOT NULL y CHECK)
SELECT name, sql FROM sqlite_master WHERE type IN ('table', 'index');

-- 2) Llaves foraneas de la tabla conexiones
PRAGMA foreign_key_list(conexiones);

-- 3) Catalogo de nodos (cada nombre aparece una sola vez)
SELECT id_nodo, nombre FROM nodos ORDER BY nombre;

-- 4) Conexiones con nombres usando JOIN (la misma consulta que usa la app)
SELECT c.id_conexion,
       o.nombre AS origen,
       d.nombre AS destino,
       c.peso
FROM conexiones AS c
JOIN nodos AS o ON o.id_nodo = c.id_origen
JOIN nodos AS d ON d.id_nodo = c.id_destino
ORDER BY c.id_conexion;

-- 5) Cuantas conexiones tiene cada nodo
SELECT n.nombre, COUNT(c.id_conexion) AS conexiones
FROM nodos AS n
JOIN conexiones AS c ON n.id_nodo IN (c.id_origen, c.id_destino)
GROUP BY n.nombre
ORDER BY conexiones DESC;

-- 6) Prueba de restricciones (deben FALLAR, asi se demuestra la integridad)
-- CHECK(peso > 0):
-- INSERT INTO conexiones (id_origen, id_destino, peso) VALUES (1, 2, -5);
-- FOREIGN KEY (activar antes: PRAGMA foreign_keys = ON;):
-- INSERT INTO conexiones (id_origen, id_destino, peso) VALUES (1, 999, 3);
-- Indice unico (B-A ya existe como A-B):
-- INSERT INTO conexiones (id_origen, id_destino, peso) VALUES (2, 1, 3);
