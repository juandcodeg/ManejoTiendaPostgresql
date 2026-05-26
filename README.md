# Sistema relacional para la gestion de ventas e inventario usando PostgreSQL

Proyecto academico desarrollado con Python, Streamlit, PostgreSQL, psycopg2 y Pandas.

## Objetivo

Crear un sistema basico que permita registrar clientes, productos y ventas, demostrando el uso de tablas relacionales, llaves primarias, llaves foraneas, restricciones, transacciones, consultas JOIN y reportes basicos.

## Estructura

```text
proyecto_postgresql_ventas
    app.py
    database.sql
    requirements.txt
    README.md
    capturas
```

## Tablas principales

- `clientes`
- `productos`
- `ventas`
- `detalle_venta`

## Instalacion

### Opcion 1: ejecutar con Docker

Esta es la forma mas sencilla para usar el proyecto en otro dispositivo, porque Docker levanta la aplicacion y PostgreSQL juntos.

1. Instalar Docker Desktop.
2. Abrir una terminal en la carpeta del proyecto.
3. Ejecutar:

```bash
docker compose up --build
```

4. Abrir la aplicacion:

```text
http://localhost:8501
```

La conexion ya queda configurada automaticamente con estos datos:

```text
Host: db
Puerto: 5432
Base de datos: ventas_inventario
Usuario: postgres
Password: postgres
```

La clave de administrador para eliminar registros queda configurada por defecto como:

```text
admin123
```

Puedes cambiarla en `docker-compose.yml`, modificando la variable `ADMIN_PASSWORD`.

Para detener el proyecto:

```bash
docker compose down
```

Para borrar tambien los datos guardados y reiniciar la base desde cero:

```bash
docker compose down -v
```

### Opcion 2: ejecutar sin Docker

1. Crear una base de datos en PostgreSQL, por ejemplo:

```sql
CREATE DATABASE ventas_inventario;
```

2. Ejecutar el script de tablas y datos iniciales:

```bash
psql -U postgres -d ventas_inventario -f database.sql
```

3. Instalar dependencias:

```bash
pip install -r requirements.txt
```

4. Configurar la conexion desde variables de entorno o desde la barra lateral de Streamlit:

```bash
set PGHOST=localhost
set PGPORT=5432
set PGDATABASE=ventas_inventario
set PGUSER=postgres
set PGPASSWORD=tu_password
```

5. Ejecutar la aplicacion:

```bash
streamlit run app.py
```

## Funcionalidades

- Registrar clientes.
- Registrar productos.
- Consultar clientes y productos.
- Registrar ventas.
- Calcular subtotal y total.
- Descontar stock automaticamente.
- Consultar ventas mediante JOIN.
- Ver reportes basicos de ventas e inventario.
- Eliminar registros desde la pestaña Admin usando contraseña de administrador.

## Consulta JOIN principal

```sql
SELECT 
    v.id_venta,
    c.nombre AS cliente,
    p.nombre AS producto,
    dv.cantidad,
    p.precio,
    dv.subtotal,
    v.total,
    v.fecha
FROM ventas v
INNER JOIN clientes c ON v.id_cliente = c.id_cliente
INNER JOIN detalle_venta dv ON v.id_venta = dv.id_venta
INNER JOIN productos p ON dv.id_producto = p.id_producto
ORDER BY v.fecha DESC;
```
