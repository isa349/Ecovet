"""
Configuracion del Sistema Integral (Madereria + Veterinaria).
Ajusta estos valores segun tu instalacion de XAMPP / MySQL.
Por defecto usa los valores tipicos de XAMPP (usuario root sin contraseña).
"""
import os

# --- Conexion MySQL (XAMPP) ---
DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")      # XAMPP: normalmente vacio
DB_NAME = os.environ.get("DB_NAME", "sistema_integral")

# --- Seguridad de sesiones ---
SECRET_KEY = os.environ.get("SECRET_KEY", "cambia-esta-clave-secreta-en-produccion")

# --- Datos del negocio (aparecen en tickets y encabezados) ---
EMPRESA_NOMBRE = "Grupo Integral: Maderería & Clínica Veterinaria"
EMPRESA_LEMA = "Inventario, punto de venta y clínica en un solo sistema"

DB_SSL_CA = os.environ.get("DB_SSL_CA", "certs/ca.pem")