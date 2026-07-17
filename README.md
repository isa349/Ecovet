# Sistema Integral: Maderería + Clínica Veterinaria

Aplicación web en **Flask + MySQL (XAMPP)** con HTML/CSS/JS, modo claro/oscuro y
paleta café/verde/azul. Incluye login con 4 roles y permisos, e integra dos
negocios en un mismo sistema (maderería y veterinaria) más un punto de venta común.

## Usuarios y qué hace cada quién

| Usuario | Contraseña | Rol | Responsabilidades |
|---------|-----------|-----|-------------------|
| `admin`  | `123456` | Administrador General | Supervisa el estado financiero consolidado, audita el inventario y administra usuarios. Acceso a **todos** los módulos. |
| `madera` | `123456` | Encargado de Maderería | Opera entradas, salidas y cálculo de volumen físico de maderas. Inventario, departamentos y reportes. |
| `vet`    | `123456` | Médico Veterinario | Consulta médica, registro de diagnósticos y emisión de recetas. Clientes, mascotas, consultas y citas. |
| `caja`   | `123456` | Cajero / Recepcionista | Punto de venta global, cobros y agenda de citas. POS, ventas, clientes, mascotas y citas. |

## Módulos incluidos

- **Panel principal** con KPIs, alertas de stock bajo, últimas ventas y próximas citas.
- **Usuarios** (alta, edición, eliminación) — solo administrador.
- **Departamentos** (CRUD).
- **Inventario / Productos** (CRUD, stock, precios, código de barras, volumen).
- **Entradas** y **Salidas** de maderería con cálculo de volumen (m³).
- **Punto de Venta (POS)** con lector/escáner de código de barras, ticket imprimible.
- **Ventas / Cortes** con filtros por fecha y tipo, totales y ganancias.
- **Clientes**, **Mascotas**, **Consultas** (con recetas) y **Citas**.
- **Códigos de barras** imprimibles por producto.
- **Reportes** de ventas, ganancias, top de productos, movimientos de inventario y consultas.
- **Gráficas** de ganancias por día / semana / mes / año (Chart.js).

Todas las operaciones son **CRUD** (registrar, modificar, eliminar, ver) según el rol.

## Requisitos

- [XAMPP](https://www.apachefriends.org/) (para MySQL/MariaDB) **o** cualquier servidor MySQL.
- Python 3.9 o superior.

## Instalación paso a paso

1. **Inicia MySQL** desde el panel de control de XAMPP (botón *Start* en MySQL).

2. **Crea la base de datos**: abre phpMyAdmin (http://localhost/phpmyadmin) →
   pestaña *Importar* → selecciona el archivo `schema.sql` → *Continuar*.
   Esto crea la base `sistema_integral` con sus tablas y datos de ejemplo.

   > Alternativa por consola:
   > ```bash
   > mysql -u root < schema.sql
   > ```

3. **Instala las dependencias de Python**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configura la conexión** (opcional): si tu MySQL tiene contraseña o usa otro
   puerto, edita `config.py` o define variables de entorno:
   `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`.
   Por defecto usa `root` sin contraseña (configuración típica de XAMPP).

5. **Ejecuta la aplicación**:
   ```bash
   python app.py
   ```
   La primera ejecución crea automáticamente los 4 usuarios por defecto.

6. **Abre el navegador** en http://127.0.0.1:5000 e inicia sesión con
   cualquiera de los usuarios de la tabla de arriba.

## Estructura del proyecto

```
.
├── app.py              # Aplicación Flask: rutas, roles, permisos, CRUD
├── config.py           # Configuración (conexión MySQL, secreto)
├── db.py               # Helper de conexión y consultas a MySQL
├── schema.sql          # Estructura de la base de datos + datos de ejemplo
├── requirements.txt    # Dependencias de Python
├── static/
│   ├── css/style.css   # Estilos, tema claro/oscuro, paleta café/verde/azul
│   └── js/             # main.js, pos.js, graficas.js
└── templates/          # Plantillas HTML (Jinja2)
```

## Notas

- El modo oscuro/claro se cambia con el botón de la barra superior y se guarda en el navegador.
- El escáner de código de barras por cámara requiere HTTPS o `localhost` (el navegador
  bloquea la cámara en otros orígenes). El lector físico USB funciona escribiendo en el
  campo de búsqueda y enviando *Enter*.
