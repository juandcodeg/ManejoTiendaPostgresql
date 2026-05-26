import os
from decimal import Decimal

import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st

st.set_page_config(
    page_title="Ventas e inventario PostgreSQL",
    page_icon="",
    layout="wide",
)


def get_default_config():
    return {
        "host": os.getenv("PGHOST", "localhost"),
        "port": os.getenv("PGPORT", "5432"),
        "database": os.getenv("PGDATABASE", "ventas_inventario"),
        "user": os.getenv("PGUSER", "postgres"),
        "password": os.getenv("PGPASSWORD", ""),
    }


def get_connection():
    cfg = st.session_state.get("db_config", get_default_config())
    return psycopg2.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["database"],
        user=cfg["user"],
        password=cfg["password"],
    )


def run_query(query, params=None):
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()
    return pd.DataFrame(rows)


def run_command(query, params=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
        conn.commit()


def money(value):
    return f"${float(value):,.2f}"


def sidebar_config():
    st.sidebar.header("Conexion PostgreSQL")
    default = get_default_config()

    with st.sidebar.form("db_config_form"):
        host = st.text_input("Host", value=default["host"])
        port = st.text_input("Puerto", value=default["port"])
        database = st.text_input("Base de datos", value=default["database"])
        user = st.text_input("Usuario", value=default["user"])
        password = st.text_input("Password", value=default["password"], type="password")
        saved = st.form_submit_button("Guardar conexion")

    if saved or "db_config" not in st.session_state:
        st.session_state["db_config"] = {
            "host": host,
            "port": port,
            "database": database,
            "user": user,
            "password": password,
        }

    st.sidebar.caption("Ingrese las credenciales de acceso.")


def check_connection():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return True
    except Exception as exc:
        st.error(
            "No se pudo conectar a PostgreSQL. Revisa los datos de conexion y ejecuta database.sql."
        )
        st.code(str(exc))
        return False


def get_clientes():
    return run_query(
        "SELECT id_cliente, nombre, correo, telefono FROM clientes ORDER BY id_cliente"
    )


def get_productos():
    return run_query(
        "SELECT id_producto, nombre, precio, stock FROM productos ORDER BY id_producto"
    )


def get_admin_password():
    return os.getenv("ADMIN_PASSWORD", "admin123")


def get_ventas_resumen():
    return run_query("""
        SELECT
            v.id_venta,
            c.nombre AS cliente,
            v.total,
            v.fecha
        FROM ventas v
        INNER JOIN clientes c ON v.id_cliente = c.id_cliente
        ORDER BY v.fecha DESC
    """)


def eliminar_cliente(id_cliente):
    ventas = run_query(
        "SELECT COUNT(*) AS total FROM ventas WHERE id_cliente = %s",
        (id_cliente,),
    )
    if int(ventas.loc[0, "total"]) > 0:
        raise ValueError(
            "No se puede eliminar este cliente porque tiene ventas registradas. "
            "Elimina primero sus ventas asociadas."
        )

    run_command("DELETE FROM clientes WHERE id_cliente = %s", (id_cliente,))


def eliminar_producto(id_producto):
    detalles = run_query(
        "SELECT COUNT(*) AS total FROM detalle_venta WHERE id_producto = %s",
        (id_producto,),
    )
    if int(detalles.loc[0, "total"]) > 0:
        raise ValueError(
            "No se puede eliminar este producto porque aparece en ventas registradas. "
            "Elimina primero las ventas asociadas."
        )

    run_command("DELETE FROM productos WHERE id_producto = %s", (id_producto,))


def eliminar_venta(id_venta):
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id_producto, cantidad
                FROM detalle_venta
                WHERE id_venta = %s
                """,
                (id_venta,),
            )
            detalles = cur.fetchall()

            cur.execute("DELETE FROM detalle_venta WHERE id_venta = %s", (id_venta,))
            cur.execute(
                "DELETE FROM ventas WHERE id_venta = %s RETURNING id_venta",
                (id_venta,),
            )
            deleted = cur.fetchone()

            if not deleted:
                raise ValueError("La venta seleccionada no existe.")

            for detalle in detalles:
                cur.execute(
                    "UPDATE productos SET stock = stock + %s WHERE id_producto = %s",
                    (detalle["cantidad"], detalle["id_producto"]),
                )

        conn.commit()


def show_clientes():
    st.subheader("Registro de clientes")

    with st.form("form_cliente", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        nombre = col1.text_input("Nombre completo")
        correo = col2.text_input("Correo")
        telefono = col3.text_input("Telefono")
        submitted = st.form_submit_button("Registrar cliente")

    if submitted:
        if not nombre.strip():
            st.warning("El nombre del cliente es obligatorio.")
        else:
            run_command(
                "INSERT INTO clientes (nombre, correo, telefono) VALUES (%s, %s, %s)",
                (nombre.strip(), correo.strip() or None, telefono.strip() or None),
            )
            st.success("Cliente registrado correctamente.")

    st.dataframe(get_clientes(), use_container_width=True, hide_index=True)


def show_productos():
    st.subheader("Registro de productos")

    with st.form("form_producto", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        nombre = col1.text_input("Nombre del producto")
        precio = col2.number_input(
            "Precio unitario", min_value=0.01, step=1000.0, format="%.2f"
        )
        stock = col3.number_input("Stock inicial", min_value=0, step=1)
        submitted = st.form_submit_button("Registrar producto")

    if submitted:
        if not nombre.strip():
            st.warning("El nombre del producto es obligatorio.")
        else:
            run_command(
                "INSERT INTO productos (nombre, precio, stock) VALUES (%s, %s, %s)",
                (nombre.strip(), Decimal(str(precio)), int(stock)),
            )
            st.success("Producto registrado correctamente.")

    productos = get_productos()
    if not productos.empty:
        productos["precio"] = productos["precio"].apply(money)
    st.dataframe(productos, use_container_width=True, hide_index=True)


def registrar_venta(id_cliente, id_producto, cantidad):
    id_cliente = int(id_cliente)
    id_producto = int(id_producto)
    cantidad = int(cantidad)

    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id_producto, nombre, precio, stock
                FROM productos
                WHERE id_producto = %s
                FOR UPDATE
                """,
                (id_producto,),
            )
            producto = cur.fetchone()

            if not producto:
                raise ValueError("El producto seleccionado no existe.")

            if producto["stock"] < cantidad:
                raise ValueError(
                    f"Stock insuficiente para {producto['nombre']}. Disponible: {producto['stock']}."
                )

            subtotal = producto["precio"] * cantidad

            cur.execute(
                "INSERT INTO ventas (id_cliente, total) VALUES (%s, %s) RETURNING id_venta",
                (id_cliente, subtotal),
            )
            id_venta = cur.fetchone()["id_venta"]

            cur.execute(
                """
                INSERT INTO detalle_venta (id_venta, id_producto, cantidad, subtotal)
                VALUES (%s, %s, %s, %s)
                """,
                (id_venta, id_producto, cantidad, subtotal),
            )

            cur.execute(
                """
                UPDATE productos
                SET stock = stock - %s
                WHERE id_producto = %s
                RETURNING stock
                """,
                (cantidad, id_producto),
            )
            stock_actual = cur.fetchone()
            if not stock_actual:
                raise ValueError("No se pudo actualizar el stock del producto seleccionado.")

        conn.commit()
    return id_venta, producto["nombre"], subtotal, stock_actual["stock"]


def show_ventas():
    st.subheader("Registro de ventas")

    clientes = get_clientes()
    productos = get_productos()

    if clientes.empty or productos.empty:
        st.info(
            "Para registrar ventas primero debes tener al menos un cliente y un producto."
        )
        return

    productos_disponibles = productos[productos["stock"] > 0]
    if productos_disponibles.empty:
        st.warning("No hay productos con stock disponible.")
        return

    clientes_por_id = {row.id_cliente: row for row in clientes.itertuples()}
    productos_por_id = {
        row.id_producto: row for row in productos_disponibles.itertuples()
    }

    col1, col2 = st.columns([1.1, 1.6])
    id_cliente = col1.selectbox(
        "Cliente",
        options=list(clientes_por_id.keys()),
        format_func=lambda value: (
            f"{clientes_por_id[value].nombre} (ID {clientes_por_id[value].id_cliente})"
        ),
        key="venta_id_cliente",
    )
    id_producto = col2.selectbox(
        "Producto",
        options=list(productos_por_id.keys()),
        format_func=lambda value: (
            f"{productos_por_id[value].nombre} - "
            f"{money(productos_por_id[value].precio)} - "
            f"stock {productos_por_id[value].stock}"
        ),
        key="venta_id_producto",
    )

    producto = productos_por_id[id_producto]

    cantidad = st.number_input(
        "Cantidad",
        min_value=1,
        max_value=int(producto.stock),
        step=1,
        key=f"cantidad_producto_{id_producto}",
    )
    subtotal = Decimal(str(producto.precio)) * int(cantidad)

    st.info(
        f"Producto seleccionado: {producto.nombre} "
        f"(ID {int(id_producto)}). Subtotal calculado: {money(subtotal)}"
    )

    if st.button("Registrar venta", type="primary"):
        try:
            id_venta, producto_vendido, total, stock_actual = registrar_venta(
                id_cliente,
                id_producto,
                int(cantidad),
            )
            st.success(
                f"Venta #{id_venta} registrada correctamente. "
                f"Producto: {producto_vendido}. Total: {money(total)}. "
                f"Stock actual: {stock_actual}."
            )
        except Exception as exc:
            st.error(str(exc))


def show_consultas():
    st.subheader("Ventas realizadas con JOIN")

    query = """
        SELECT 
            v.id_venta,
            c.nombre AS cliente,
            p.nombre AS producto,
            dv.cantidad,
            p.precio AS precio_unitario,
            dv.subtotal,
            v.total,
            v.fecha
        FROM ventas v
        INNER JOIN clientes c ON v.id_cliente = c.id_cliente
        INNER JOIN detalle_venta dv ON v.id_venta = dv.id_venta
        INNER JOIN productos p ON dv.id_producto = p.id_producto
        ORDER BY v.fecha DESC;
    """
    ventas = run_query(query)

    if ventas.empty:
        st.info("Aun no hay ventas registradas.")
        return

    for col in ["precio_unitario", "subtotal", "total"]:
        ventas[col] = ventas[col].apply(money)
    st.dataframe(ventas, use_container_width=True, hide_index=True)

    with st.expander("Ver consulta SQL usada"):
        st.code(query, language="sql")


def show_reportes():
    st.subheader("Reportes basicos")

    total_ventas = run_query("SELECT COUNT(*) AS total_ventas FROM ventas")
    ingresos = run_query(
        "SELECT COALESCE(SUM(total), 0) AS ingresos_totales FROM ventas"
    )
    producto_mas_vendido = run_query("""
        SELECT p.nombre AS producto, COALESCE(SUM(dv.cantidad), 0) AS unidades_vendidas
        FROM productos p
        LEFT JOIN detalle_venta dv ON p.id_producto = dv.id_producto
        GROUP BY p.nombre
        ORDER BY unidades_vendidas DESC, p.nombre
        LIMIT 1
        """)
    stock = get_productos()

    col1, col2, col3 = st.columns(3)
    col1.metric("Ventas registradas", int(total_ventas.loc[0, "total_ventas"]))
    col2.metric("Ingresos totales", money(ingresos.loc[0, "ingresos_totales"]))
    if not producto_mas_vendido.empty:
        col3.metric(
            "Producto mas vendido",
            producto_mas_vendido.loc[0, "producto"],
            f"{int(producto_mas_vendido.loc[0, 'unidades_vendidas'])} unidades",
        )

    ventas_por_cliente = run_query("""
        SELECT c.nombre AS cliente, COUNT(v.id_venta) AS ventas, COALESCE(SUM(v.total), 0) AS total_comprado
        FROM clientes c
        LEFT JOIN ventas v ON c.id_cliente = v.id_cliente
        GROUP BY c.nombre
        ORDER BY total_comprado DESC, c.nombre
        """)

    st.markdown("#### Ventas por cliente")
    if not ventas_por_cliente.empty:
        ventas_por_cliente["total_comprado"] = ventas_por_cliente[
            "total_comprado"
        ].apply(money)
    st.dataframe(ventas_por_cliente, use_container_width=True, hide_index=True)

    st.markdown("#### Stock disponible")
    if not stock.empty:
        stock["precio"] = stock["precio"].apply(money)
    st.dataframe(stock, use_container_width=True, hide_index=True)


def show_admin():
    st.subheader("Administracion de registros")
    st.warning("Esta seccion permite eliminar datos. Se requiere clave de administrador.")

    password = st.text_input("Contraseña de administrador", type="password")
    if not password:
        st.info("Ingresa la contraseña para habilitar las opciones de eliminacion.")
        return

    if password != get_admin_password():
        st.error("Contraseña incorrecta.")
        return

    st.success("Acceso de administrador habilitado.")

    tab_del_cliente, tab_del_producto, tab_del_venta = st.tabs(
        ["Eliminar cliente", "Eliminar producto", "Eliminar venta"]
    )

    with tab_del_cliente:
        clientes = get_clientes()
        if clientes.empty:
            st.info("No hay clientes para eliminar.")
        else:
            cliente_options = {
                f"{row.nombre} (ID {row.id_cliente})": row.id_cliente
                for row in clientes.itertuples()
            }
            with st.form("form_eliminar_cliente"):
                selected = st.selectbox("Cliente", list(cliente_options.keys()))
                confirm = st.checkbox("Confirmo que deseo eliminar este cliente")
                submitted = st.form_submit_button("Eliminar cliente")

            if submitted:
                if not confirm:
                    st.warning("Marca la confirmacion antes de eliminar.")
                else:
                    try:
                        eliminar_cliente(cliente_options[selected])
                        st.success("Cliente eliminado correctamente.")
                    except Exception as exc:
                        st.error(str(exc))

            st.dataframe(clientes, use_container_width=True, hide_index=True)

    with tab_del_producto:
        productos = get_productos()
        if productos.empty:
            st.info("No hay productos para eliminar.")
        else:
            producto_options = {
                f"{row.nombre} (ID {row.id_producto})": row.id_producto
                for row in productos.itertuples()
            }
            with st.form("form_eliminar_producto"):
                selected = st.selectbox("Producto", list(producto_options.keys()))
                confirm = st.checkbox("Confirmo que deseo eliminar este producto")
                submitted = st.form_submit_button("Eliminar producto")

            if submitted:
                if not confirm:
                    st.warning("Marca la confirmacion antes de eliminar.")
                else:
                    try:
                        eliminar_producto(producto_options[selected])
                        st.success("Producto eliminado correctamente.")
                    except Exception as exc:
                        st.error(str(exc))

            productos_view = productos.copy()
            productos_view["precio"] = productos_view["precio"].apply(money)
            st.dataframe(productos_view, use_container_width=True, hide_index=True)

    with tab_del_venta:
        ventas = get_ventas_resumen()
        if ventas.empty:
            st.info("No hay ventas para eliminar.")
        else:
            venta_options = {
                f"Venta #{row.id_venta} - {row.cliente} - {money(row.total)}": row.id_venta
                for row in ventas.itertuples()
            }
            with st.form("form_eliminar_venta"):
                selected = st.selectbox("Venta", list(venta_options.keys()))
                confirm = st.checkbox(
                    "Confirmo que deseo eliminar esta venta y devolver el stock"
                )
                submitted = st.form_submit_button("Eliminar venta")

            if submitted:
                if not confirm:
                    st.warning("Marca la confirmacion antes de eliminar.")
                else:
                    try:
                        eliminar_venta(venta_options[selected])
                        st.success("Venta eliminada correctamente. El stock fue devuelto.")
                    except Exception as exc:
                        st.error(str(exc))

            ventas_view = ventas.copy()
            ventas_view["total"] = ventas_view["total"].apply(money)
            st.dataframe(ventas_view, use_container_width=True, hide_index=True)


def main():
    sidebar_config()

    st.title("Sistema de ventas e inventario con PostgreSQL")
    st.caption("Juan David Gamboa Herrera y Mario Hernán García Perdomo")

    if not check_connection():
        st.stop()

    (
        tab_clientes,
        tab_productos,
        tab_ventas,
        tab_consultas,
        tab_reportes,
        tab_admin,
    ) = st.tabs(
        ["Clientes", "Productos", "Ventas", "Consulta JOIN", "Reportes", "Admin"]
    )

    with tab_clientes:
        show_clientes()

    with tab_productos:
        show_productos()

    with tab_ventas:
        show_ventas()

    with tab_consultas:
        show_consultas()

    with tab_reportes:
        show_reportes()

    with tab_admin:
        show_admin()


if __name__ == "__main__":
    main()
