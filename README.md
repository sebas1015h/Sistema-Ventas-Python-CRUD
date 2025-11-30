# Sistema de Gestión Comercial POS (Python + SQLite) 🚀

## Descripción
Este sistema es una aplicación de escritorio robusta diseñada para gestionar el ciclo completo de ventas e inventarios de un negocio. Permite administrar productos, clientes, proveedores y realizar facturación en tiempo real con cálculo automático de impuestos colombianos. Fue desarrollado como proyecto académico para poner en práctica la Programación Orientada a Objetos (POO), el manejo de bases de datos relacionales y la creación de interfaces gráficas funcionales.

## Tecnologías Usadas 🛠️
* **Lenguaje:** Python 3.x
* **Base de Datos:** SQLite3 (Integrada y normalizada)
* **Interfaz Gráfica (GUI):** Tkinter (Widgets avanzados: Treeview, Canvas, Toplevel)
* **Librerías Clave:**
    * `hashlib`: Para encriptación SHA-256 de contraseñas.
    * `fpdf`: Generación automática de facturas en PDF.
    * `matplotlib`: Visualización de gráficos estadísticos (Dashboard).

## Funcionalidades Principales ✅

### 🔐 Módulo de Seguridad y Usuarios
* **Login Encriptado:** Autenticación segura con hash SHA-256.
* **Sistema de Roles (RBAC):**
    * **Administrador (Nivel 1):** Acceso total (Gestión de usuarios y configuraciones).
    * **Vendedor (Nivel 2):** Acceso a facturación y gestión de clientes (escritura).
    * **Invitado (Nivel 3):** Acceso de solo lectura a consultas.

### 📦 Gestión de Inventarios y Terceros (CRUD)
* **Inventario:** Control de stock, precios base y categorización de impuestos (IVA 19%, Consumo 8%, Exentos).
* **Alertas de Stock:** Visualización rápida de productos con stock crítico.
* **Clientes y Proveedores:** Base de datos completa con buscador modal integrado.

### 🛒 Punto de Venta (POS)
* **Facturación Rápida:** Buscador de productos y clientes en tiempo real.
* **Cálculo Automático:** Subtotales, impuestos diferenciados por producto y total a pagar.
* **Control de Stock:** Descuento automático del inventario al confirmar la venta.
* **Generación de Factura:** Creación instantánea de archivo PDF con el detalle de la venta.

### 📊 Dashboard y Reportes
* **Indicadores Clave (KPIs):** Tarjetas con resumen de ventas diarias, clientes activos y alertas.
* **Gráficos:** Visualización de los top 5 productos con mayor stock usando Matplotlib.
* **Reportes Avanzados:** Filtrado de historial de ventas por rango de fechas o producto específico.
