-- Proyecto 2: PostgreSQL
-- Sistema relacional para la gestion de ventas e inventario

DROP TABLE IF EXISTS detalle_venta;
DROP TABLE IF EXISTS ventas;
DROP TABLE IF EXISTS productos;
DROP TABLE IF EXISTS clientes;

CREATE TABLE clientes (
    id_cliente SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    correo VARCHAR(100),
    telefono VARCHAR(20)
);

CREATE TABLE productos (
    id_producto SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    precio NUMERIC(10,2) NOT NULL CHECK (precio > 0),
    stock INT NOT NULL CHECK (stock >= 0)
);

CREATE TABLE ventas (
    id_venta SERIAL PRIMARY KEY,
    id_cliente INT NOT NULL,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total NUMERIC(10,2) NOT NULL CHECK (total >= 0),
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente)
);

CREATE TABLE detalle_venta (
    id_detalle SERIAL PRIMARY KEY,
    id_venta INT NOT NULL,
    id_producto INT NOT NULL,
    cantidad INT NOT NULL CHECK (cantidad > 0),
    subtotal NUMERIC(10,2) NOT NULL CHECK (subtotal >= 0),
    FOREIGN KEY (id_venta) REFERENCES ventas(id_venta) ON DELETE CASCADE,
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
);

INSERT INTO clientes (nombre, correo, telefono) VALUES
('Laura Martinez', 'laura.martinez@email.com', '3001234567'),
('Carlos Ramirez', 'carlos.ramirez@email.com', '3019876543'),
('Ana Gomez', 'ana.gomez@email.com', '3025551122');

INSERT INTO productos (nombre, precio, stock) VALUES
('Teclado mecanico', 180000.00, 12),
('Mouse inalambrico', 85000.00, 20),
('Monitor 24 pulgadas', 650000.00, 8),
('Memoria USB 64GB', 45000.00, 30);

INSERT INTO ventas (id_cliente, total) VALUES
(1, 265000.00),
(2, 650000.00);

INSERT INTO detalle_venta (id_venta, id_producto, cantidad, subtotal) VALUES
(1, 1, 1, 180000.00),
(1, 2, 1, 85000.00),
(2, 3, 1, 650000.00);

UPDATE productos SET stock = stock - 1 WHERE id_producto IN (1, 2, 3);

-- Consulta JOIN principal para sustentar el proyecto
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
