-- ============================================================
--  SISTEMA INTEGRAL: MADERERIA + CLINICA VETERINARIA
--  Base de datos para MySQL / MariaDB (XAMPP)
--  Importar desde phpMyAdmin o consola:
--     mysql -u root < schema.sql
-- ============================================================

DROP DATABASE IF EXISTS sistema_integral;
CREATE DATABASE sistema_integral CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sistema_integral;

-- ------------------------------------------------------------
--  USUARIOS Y ROLES
--  Roles: admin, madereria, veterinario, cajero
-- ------------------------------------------------------------
CREATE TABLE usuarios (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    nombre        VARCHAR(120) NOT NULL,
    usuario       VARCHAR(60)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol           ENUM('admin','madereria','veterinario','cajero') NOT NULL,
    telefono      VARCHAR(30),
    activo        TINYINT(1) NOT NULL DEFAULT 1,
    creado        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
--  DEPARTAMENTOS / CATEGORIAS
-- ------------------------------------------------------------
CREATE TABLE departamentos (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(120) NOT NULL,
    tipo        ENUM('madereria','veterinaria','general') NOT NULL DEFAULT 'general',
    descripcion VARCHAR(255)
);

-- ------------------------------------------------------------
--  PRODUCTOS (INVENTARIO DE MADERERIA + INSUMOS)
--  Volumen fisico de madera = largo * ancho * grueso (m3) por pieza
-- ------------------------------------------------------------
CREATE TABLE productos (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    codigo_barras  VARCHAR(60) UNIQUE,
    nombre         VARCHAR(150) NOT NULL,
    tipo_madera    VARCHAR(80),
    departamento_id INT,
    largo          DECIMAL(10,3) DEFAULT 0,   -- metros
    ancho          DECIMAL(10,3) DEFAULT 0,   -- metros
    grueso         DECIMAL(10,3) DEFAULT 0,   -- metros
    unidad         VARCHAR(20) DEFAULT 'pza', -- pza, m3, pieza
    precio_compra  DECIMAL(12,2) NOT NULL DEFAULT 0,
    precio_venta   DECIMAL(12,2) NOT NULL DEFAULT 0,
    stock          DECIMAL(12,3) NOT NULL DEFAULT 0,
    stock_minimo   DECIMAL(12,3) NOT NULL DEFAULT 0,
    activo         TINYINT(1) NOT NULL DEFAULT 1,
    creado         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (departamento_id) REFERENCES departamentos(id) ON DELETE SET NULL
);

-- ------------------------------------------------------------
--  ENTRADAS DE INVENTARIO
-- ------------------------------------------------------------
CREATE TABLE entradas (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    producto_id    INT NOT NULL,
    cantidad       DECIMAL(12,3) NOT NULL,
    volumen        DECIMAL(12,4) NOT NULL DEFAULT 0,  -- m3 totales de la entrada
    costo_unitario DECIMAL(12,2) NOT NULL DEFAULT 0,
    total          DECIMAL(12,2) NOT NULL DEFAULT 0,
    proveedor      VARCHAR(150),
    usuario_id     INT,
    nota           VARCHAR(255),
    fecha          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

-- ------------------------------------------------------------
--  SALIDAS DE INVENTARIO (mermas, traspasos, ajustes)
-- ------------------------------------------------------------
CREATE TABLE salidas (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    producto_id INT NOT NULL,
    cantidad    DECIMAL(12,3) NOT NULL,
    volumen     DECIMAL(12,4) NOT NULL DEFAULT 0,
    motivo      VARCHAR(150),
    usuario_id  INT,
    nota        VARCHAR(255),
    fecha       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

-- ------------------------------------------------------------
--  CLINICA VETERINARIA: CLIENTES Y MASCOTAS
-- ------------------------------------------------------------
CREATE TABLE clientes (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    nombre    VARCHAR(150) NOT NULL,
    telefono  VARCHAR(30),
    email     VARCHAR(120),
    direccion VARCHAR(255),
    creado    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE mascotas (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    cliente_id INT NOT NULL,
    nombre     VARCHAR(120) NOT NULL,
    especie    VARCHAR(60),
    raza       VARCHAR(80),
    sexo       ENUM('M','H','ND') DEFAULT 'ND',
    edad       VARCHAR(40),
    color      VARCHAR(60),
    FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  CONSULTAS Y RECETAS
-- ------------------------------------------------------------
CREATE TABLE consultas (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    mascota_id     INT NOT NULL,
    veterinario_id INT,
    fecha          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    motivo         VARCHAR(255),
    diagnostico    TEXT,
    tratamiento    TEXT,
    peso           DECIMAL(6,2),
    temperatura    DECIMAL(5,2),
    costo          DECIMAL(12,2) NOT NULL DEFAULT 0,
    FOREIGN KEY (mascota_id) REFERENCES mascotas(id) ON DELETE CASCADE,
    FOREIGN KEY (veterinario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

CREATE TABLE recetas (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    consulta_id INT NOT NULL,
    medicamento VARCHAR(150) NOT NULL,
    dosis       VARCHAR(120),
    frecuencia  VARCHAR(120),
    indicaciones VARCHAR(255),
    FOREIGN KEY (consulta_id) REFERENCES consultas(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
--  CITAS
-- ------------------------------------------------------------
CREATE TABLE citas (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    cliente_id INT,
    mascota_id INT,
    fecha      DATE NOT NULL,
    hora       TIME NOT NULL,
    motivo     VARCHAR(255),
    estado     ENUM('pendiente','confirmada','atendida','cancelada') NOT NULL DEFAULT 'pendiente',
    creado     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE SET NULL,
    FOREIGN KEY (mascota_id) REFERENCES mascotas(id) ON DELETE SET NULL
);

-- ------------------------------------------------------------
--  PUNTO DE VENTA
-- ------------------------------------------------------------
CREATE TABLE ventas (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    folio         VARCHAR(30) UNIQUE,
    tipo          ENUM('madereria','veterinaria','general') NOT NULL DEFAULT 'general',
    cliente_nombre VARCHAR(150) DEFAULT 'Publico general',
    subtotal      DECIMAL(12,2) NOT NULL DEFAULT 0,
    descuento     DECIMAL(12,2) NOT NULL DEFAULT 0,
    total         DECIMAL(12,2) NOT NULL DEFAULT 0,
    costo_total   DECIMAL(12,2) NOT NULL DEFAULT 0,  -- para calcular ganancia
    metodo_pago   ENUM('efectivo','tarjeta','transferencia') NOT NULL DEFAULT 'efectivo',
    usuario_id    INT,
    fecha         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

CREATE TABLE venta_detalle (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    venta_id       INT NOT NULL,
    producto_id    INT,
    descripcion    VARCHAR(200) NOT NULL,
    cantidad       DECIMAL(12,3) NOT NULL DEFAULT 1,
    precio_unitario DECIMAL(12,2) NOT NULL DEFAULT 0,
    costo_unitario  DECIMAL(12,2) NOT NULL DEFAULT 0,
    importe        DECIMAL(12,2) NOT NULL DEFAULT 0,
    FOREIGN KEY (venta_id) REFERENCES ventas(id) ON DELETE CASCADE,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE SET NULL
);

-- ============================================================
--  DATOS DE EJEMPLO
--  NOTA: los USUARIOS se crean automaticamente al iniciar app.py
--        con contraseñas cifradas. Usuarios/contraseña por defecto:
--          admin  / 123456   (Administrador General)
--          madera / 123456   (Encargado de Madereria)
--          vet    / 123456   (Medico Veterinario)
--          caja   / 123456   (Cajero / Recepcionista)
-- ============================================================

INSERT INTO departamentos (nombre, tipo, descripcion) VALUES
('Madera de Pino', 'madereria', 'Tablas y polines de pino'),
('Madera de Cedro', 'madereria', 'Cedro rojo y blanco'),
('Triplay y Aglomerados', 'madereria', 'Hojas de triplay'),
('Alimentos', 'veterinaria', 'Croquetas y alimento balanceado'),
('Medicamentos', 'veterinaria', 'Farmacia veterinaria'),
('Accesorios', 'general', 'Correas, juguetes, herrajes');

INSERT INTO productos (codigo_barras, nombre, tipo_madera, departamento_id, largo, ancho, grueso, unidad, precio_compra, precio_venta, stock, stock_minimo) VALUES
('7501000000011', 'Tabla de Pino 2.5m', 'Pino', 1, 2.500, 0.200, 0.025, 'pza', 80.00, 145.00, 120, 20),
('7501000000028', 'Polin de Pino 3m',  'Pino', 1, 3.000, 0.100, 0.100, 'pza', 130.00, 220.00, 60, 15),
('7501000000035', 'Tabla de Cedro 2m', 'Cedro', 2, 2.000, 0.250, 0.030, 'pza', 210.00, 360.00, 40, 10),
('7501000000042', 'Triplay 4x8 12mm',  NULL, 3, 2.440, 1.220, 0.012, 'pza', 340.00, 520.00, 35, 8),
('7501000000059', 'Croqueta Adulto 20kg', NULL, 4, 0, 0, 0, 'pza', 480.00, 720.00, 25, 5),
('7501000000066', 'Antipulgas Pipeta', NULL, 5, 0, 0, 0, 'pza', 95.00, 180.00, 50, 10),
('7501000000073', 'Correa Nylon',      NULL, 6, 0, 0, 0, 'pza', 40.00, 95.00, 70, 15);

INSERT INTO clientes (nombre, telefono, email, direccion) VALUES
('Maria Lopez', '555-1010', 'maria@mail.com', 'Av. Reforma 100'),
('Carlos Ruiz', '555-2020', 'carlos@mail.com', 'Calle Norte 45');

INSERT INTO mascotas (cliente_id, nombre, especie, raza, sexo, edad, color) VALUES
(1, 'Firulais', 'Perro', 'Labrador', 'M', '3 años', 'Dorado'),
(1, 'Michi', 'Gato', 'Siames', 'H', '2 años', 'Cafe'),
(2, 'Rocky', 'Perro', 'Pastor Aleman', 'M', '5 años', 'Negro');
