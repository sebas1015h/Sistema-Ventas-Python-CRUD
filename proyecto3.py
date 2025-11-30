# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib
from datetime import datetime
import os
import sys

# ==============================================================================
# CONFIGURACIÓN DE LIBRERÍAS EXTERNAS
# ==============================================================================
try:
    from fpdf import FPDF
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    LIBRERIAS_OK = True
except ImportError:
    LIBRERIAS_OK = False

# ==============================================================================
# CONSTANTES Y CONFIGURACIÓN GLOBAL
# ==============================================================================
NOMBRE_BASE_DATOS = "sistema_gestion_final_v8_roles.db"

# Configuración de Impuestos para Colombia
TASAS_IMPUESTOS = {
    "General (19%)": 0.19,
    "Bebidas/Licores (10%)": 0.10,
    "Canasta Familiar (0%)": 0.00,
    "Impoconsumo (8%)": 0.08,
    "Exento (0%)": 0.00
}

# ==============================================================================
# CLASE PRINCIPAL DEL SISTEMA
# ==============================================================================
class SistemaVentasApp(tk.Tk):
    """
    Clase principal que hereda de tk.Tk.
    Maneja la navegación, la conexión a BD y todos los módulos.
    """

    # --------------------------------------------------------------------------
    # Nombre de función: __init__
    # Propósito: Constructor principal. Configura la ventana, verifica librerías e inicia la BD.
    # --------------------------------------------------------------------------
    def __init__(self):
        super().__init__()
        self.title("Sistema de Gestión Comercial POS - Versión Completa")
        self.state('zoomed') 
        self.configure(bg="#f0f2f5")
        
        # Iniciar con la ventana principal oculta hasta loguearse
        self.withdraw()
        
        # Variables de sesión y estado
        self.usuario_actual = None
        self.nivel_acceso = 0 
        self.carrito_compras = [] 
        self.total_acumulado_ventas = 0.0

        # Verificación de dependencias
        if not LIBRERIAS_OK:
            messagebox.showwarning("Librerías Faltantes", 
                                   "No se detectaron 'fpdf' ni 'matplotlib'.\n"
                                   "Las funciones de PDF y Gráficas estarán desactivadas.\n"
                                   "Instale: pip install fpdf matplotlib")

        # Inicialización del sistema
        self.inicializar_base_datos()
        self.cargar_datos_por_defecto() 
        self.mostrar_login()

    # ==========================================================================
    # MÓDULO DE GESTIÓN DE BASE DE DATOS
    # ==========================================================================

    # --------------------------------------------------------------------------
    # Nombre de función: ejecutar_consulta
    # Propósito: Ejecuta sentencias SQL de manera segura y maneja errores de BD.
    # --------------------------------------------------------------------------
    def ejecutar_consulta(self, query, parametros=()):
        with sqlite3.connect(NOMBRE_BASE_DATOS) as conexion:
            cursor = conexion.cursor()
            try:
                cursor.execute(query, parametros)
                conexion.commit()
                return cursor
            except sqlite3.IntegrityError:
                # Retornamos None para manejar la duplicidad en la interfaz
                return None
            except Exception as error:
                messagebox.showerror("Error de Base de Datos", f"Ocurrió un error:\n{error}")
                return None

    # --------------------------------------------------------------------------
    # Nombre de función: validar_existencia_registro
    # Propósito: Retorna True si un valor ya existe en una columna específica.
    # --------------------------------------------------------------------------
    def validar_existencia_registro(self, nombre_tabla, nombre_columna, valor_busqueda):
        query = f"SELECT count(*) FROM {nombre_tabla} WHERE {nombre_columna} = ?"
        cursor = self.ejecutar_consulta(query, (valor_busqueda,))
        if cursor:
            resultado = cursor.fetchone()
            return resultado[0] > 0
        return False

    # --------------------------------------------------------------------------
    # Nombre de función: inicializar_base_datos
    # Propósito: Crea las tablas necesarias si no existen (DDL).
    # --------------------------------------------------------------------------
    def inicializar_base_datos(self):
        # Tabla Usuarios
        self.ejecutar_consulta("""
            CREATE TABLE IF NOT EXISTS Usuarios (
                nomusu TEXT PRIMARY KEY, 
                clave TEXT, 
                nivel INTEGER
            )
        """)
        
        # Tabla Clientes
        self.ejecutar_consulta("""
            CREATE TABLE IF NOT EXISTS Clientes (
                codclie TEXT PRIMARY KEY, 
                nomclie TEXT, 
                direc TEXT, 
                telef TEXT, 
                ciudad TEXT
            )
        """)
        
        # Tabla Inventarios (Productos)
        self.ejecutar_consulta("""
            CREATE TABLE IF NOT EXISTS Inventarios (
                codprod TEXT PRIMARY KEY, 
                nomprod TEXT, 
                cantidad INTEGER, 
                stock_min INTEGER, 
                costovta REAL,
                categoria TEXT,
                tasa_iva REAL
            )
        """)
        
        # Tabla Proveedores
        self.ejecutar_consulta("""
            CREATE TABLE IF NOT EXISTS Proveedores (
                idprov INTEGER PRIMARY KEY AUTOINCREMENT, 
                codprod TEXT, 
                desc_prod TEXT, 
                costo REAL, 
                direc TEXT, 
                telef TEXT,
                FOREIGN KEY(codprod) REFERENCES Inventarios(codprod)
            )
        """)
        
        # Tabla Ventas
        self.ejecutar_consulta("""
            CREATE TABLE IF NOT EXISTS Ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT, 
                fecha TEXT, 
                codclie TEXT, 
                codprod TEXT, 
                nomprod TEXT, 
                costovta REAL, 
                canti INTEGER, 
                tasa_iva REAL, 
                vriva REAL, 
                vrtotal REAL
            )
        """)

    # --------------------------------------------------------------------------
    # Nombre de función: cargar_datos_por_defecto
    # Propósito: Inserta 10 registros de prueba en cada tabla si el sistema está vacío.
    # --------------------------------------------------------------------------
    def cargar_datos_por_defecto(self):
        if self.validar_existencia_registro("Usuarios", "nomusu", "admin"):
            return 

        print("Cargando datos iniciales para demostración...")
        
        # 1. Usuarios (10 Registros)
        lista_usuarios = [
            ("admin", "admin123", 1), 
            ("gerente", "ger123", 1),
            ("supervisor", "sup123", 1),
            ("cajero1", "caja1", 2), 
            ("cajero2", "caja2", 2),
            ("vendedor", "ven123", 2),
            ("bodeguero", "bod123", 2),
            ("invitado", "guest", 3), 
            ("auditor", "audit", 3),
            ("pasante", "pas123", 3)
        ]
        for usuario, clave, nivel in lista_usuarios:
            clave_hash = hashlib.sha256(clave.encode()).hexdigest()
            self.ejecutar_consulta("INSERT INTO Usuarios VALUES (?,?,?)", (usuario, clave_hash, nivel))

        # 2. Productos (10 Registros con IVA variado)
        lista_productos = [
            ("P001", "Arroz Roa 1Lb", 50, 10, 2500, "Canasta Familiar (0%)", 0.0),
            ("P002", "Aceite Gourmet 1L", 5, 10, 12000, "General (19%)", 0.19),
            ("P003", "Leche Alquería", 20, 5, 4500, "Canasta Familiar (0%)", 0.0),
            ("P004", "Cerveza Club", 100, 24, 3500, "Bebidas/Licores (10%)", 0.10),
            ("P005", "Aguardiente Nectar", 15, 5, 45000, "Bebidas/Licores (10%)", 0.10),
            ("P006", "Azúcar Manuelita", 40, 10, 3800, "Canasta Familiar (0%)", 0.0),
            ("P007", "Gaseosa CocaCola", 30, 5, 4000, "General (19%)", 0.19),
            ("P008", "Café Sello Rojo", 12, 5, 15000, "Canasta Familiar (0%)", 0.0),
            ("P009", "Hamburguesa Pre", 3, 10, 18000, "Impoconsumo (8%)", 0.08),
            ("P010", "Vino Gato Negro", 25, 10, 32000, "Bebidas/Licores (10%)", 0.10)
        ]
        for prod in lista_productos: 
            self.ejecutar_consulta("INSERT INTO Inventarios VALUES (?,?,?,?,?,?,?)", prod)

        # 3. Clientes (10 Registros)
        for i in range(1, 11):
            self.ejecutar_consulta("INSERT INTO Clientes VALUES (?,?,?,?,?)", 
                           (f"100{i}", f"Cliente Genérico {i}", f"Calle {i} # 10", f"30012345{i}", "Bogotá"))

        # 4. Proveedores (10 Registros)
        lista_proveedores = [
            (None, "P001", "Arroz Diana SAS", 1800, "Zona Industrial", "111222"),
            (None, "P002", "Team Foods", 9000, "Bogota DC", "333444"),
            (None, "P003", "Productos Alqueria", 3000, "Cajica", "555666"),
            (None, "P004", "Bavaria Colombia", 2000, "Tocancipa", "777888"),
            (None, "P005", "Licorera Cundinamarca", 35000, "Cota", "999000"),
            (None, "P006", "Ingenio Manuelita", 2500, "Valle", "121212"),
            (None, "P007", "Postobon SA", 2800, "Medellin", "343434"),
            (None, "P008", "Grupo Nutresa", 11000, "Medellin", "565656"),
            (None, "P009", "Industria El Corral", 12000, "Bogota", "787878"),
            (None, "P010", "Vinos de la Corte", 22000, "Chia", "909090")
        ]
        for prov in lista_proveedores: 
            self.ejecutar_consulta("INSERT INTO Proveedores VALUES (?,?,?,?,?,?)", prov)

    # ==========================================================================
    # MÓDULO DE SEGURIDAD Y ACCESO (LOGIN)
    # ==========================================================================

    # --------------------------------------------------------------------------
    # Nombre de función: mostrar_login
    # Propósito: Despliega la ventana emergente para autenticación de usuarios.
    # --------------------------------------------------------------------------
    def mostrar_login(self):
        self.ventana_login = tk.Toplevel(self)
        self.ventana_login.title("Acceso al Sistema")
        self.ventana_login.geometry("350x300")
        self.ventana_login.configure(bg="white")
        self.ventana_login.resizable(False, False)
        self.ventana_login.grab_set() # Bloquea la ventana principal
        
        # Título
        tk.Label(self.ventana_login, text="INICIAR SESIÓN", font=("Segoe UI", 16, "bold"), bg="white", fg="#333").pack(pady=20)
        
        frame_campos = tk.Frame(self.ventana_login, bg="white")
        frame_campos.pack(pady=10)
        
        # Campo Usuario
        tk.Label(frame_campos, text="Usuario:", bg="white", font=("Segoe UI", 10)).grid(row=0, column=0, sticky="w")
        self.entrada_usuario = ttk.Entry(frame_campos, width=30)
        self.entrada_usuario.grid(row=1, column=0, pady=(0,15))
        self.entrada_usuario.focus()
        
        # Campo Contraseña
        tk.Label(frame_campos, text="Contraseña:", bg="white", font=("Segoe UI", 10)).grid(row=2, column=0, sticky="w")
        self.entrada_clave = ttk.Entry(frame_campos, show="*", width=30)
        self.entrada_clave.grid(row=3, column=0, pady=(0,15))
        
        # Evento Enter
        self.entrada_clave.bind('<Return>', lambda event: self.validar_credenciales())
        
        # Botón Ingresar
        tk.Button(self.ventana_login, text="INGRESAR", command=self.validar_credenciales, 
                  bg="#2196F3", fg="white", relief="flat", font=("Segoe UI", 10, "bold"), width=20).pack(pady=10)
        
        tk.Label(self.ventana_login, text="(Demo Admin: admin / admin123)", bg="white", fg="gray").pack()
        
        # Si cierran el login, se cierra toda la app
        self.ventana_login.protocol("WM_DELETE_WINDOW", self.cerrar_aplicacion_definitiva)

    # --------------------------------------------------------------------------
    # Nombre de función: cerrar_aplicacion_definitiva
    # Propósito: Destruye el proceso de Python completamente.
    # --------------------------------------------------------------------------
    def cerrar_aplicacion_definitiva(self):
        self.destroy()
        sys.exit()

    # --------------------------------------------------------------------------
    # Nombre de función: validar_credenciales
    # Propósito: Verifica hash de contraseña y nivel de acceso en la BD.
    # --------------------------------------------------------------------------
    def validar_credenciales(self):
        usuario = self.entrada_usuario.get()
        clave_plana = self.entrada_clave.get()
        
        # Encriptación SHA256
        clave_hash = hashlib.sha256(clave_plana.encode()).hexdigest()
        
        consulta = "SELECT nivel FROM Usuarios WHERE nomusu = ? AND clave = ?"
        cursor = self.ejecutar_consulta(consulta, (usuario, clave_hash))
        
        if cursor:
            resultado = cursor.fetchone()
            if resultado:
                self.usuario_actual = usuario
                self.nivel_acceso = resultado[0]
                self.ventana_login.destroy()
                
                # IMPORTANTE: Mostrar la ventana principal que estaba oculta
                self.deiconify() 
                self.construir_interfaz_principal()
            else:
                messagebox.showerror("Error de Acceso", "Usuario o contraseña incorrectos.")
        else:
            messagebox.showerror("Error", "Error al conectar con la base de datos.")

    # ==========================================================================
    # INTERFAZ GRÁFICA PRINCIPAL
    # ==========================================================================

    # --------------------------------------------------------------------------
    # Nombre de función: construir_interfaz_principal
    # Propósito: Crea el menú superior y el contenedor principal de la aplicación.
    # --------------------------------------------------------------------------
    def construir_interfaz_principal(self):
        # CORRECCIÓN IMPORTANTE: Limpiar el frame anterior para evitar superposición al cambiar usuario
        if hasattr(self, 'frame_contenido'):
            self.frame_contenido.destroy()

        barra_menu = tk.Menu(self)
        self.config(menu=barra_menu)
        
        # --- Menú Archivo ---
        menu_archivo = tk.Menu(barra_menu, tearoff=0)
        menu_archivo.add_command(label="Cerrar Sesión", command=self.cerrar_sesion_usuario)
        menu_archivo.add_command(label="Salir del Sistema", command=self.cerrar_aplicacion_definitiva)
        barra_menu.add_cascade(label="Archivo", menu=menu_archivo)
        
        # --- Menú Módulos ---
        menu_modulos = tk.Menu(barra_menu, tearoff=0)
        menu_modulos.add_command(label="Dashboard (Inicio)", command=self.mostrar_dashboard)
        
        # Restricción por Nivel (Solo Admin ve Usuarios)
        if self.nivel_acceso == 1:
            menu_modulos.add_separator()
            menu_modulos.add_command(label="Gestión de Usuarios", command=self.modulo_usuarios)
        
        menu_modulos.add_separator()
        menu_modulos.add_command(label="Gestión de Inventarios", command=lambda: self.modulo_crud_generico("Inventarios"))
        menu_modulos.add_command(label="Gestión de Clientes", command=lambda: self.modulo_crud_generico("Clientes"))
        menu_modulos.add_command(label="Gestión de Proveedores", command=lambda: self.modulo_crud_generico("Proveedores"))
        
        # TODOS pueden ver el POS (incluso Rol 3, aunque limitado dentro)
        menu_modulos.add_separator()
        menu_modulos.add_command(label="Punto de Venta (POS)", command=self.modulo_ventas)
        
        barra_menu.add_cascade(label="Módulos Operativos", menu=menu_modulos)

        # --- Menú Reportes ---
        menu_reportes = tk.Menu(barra_menu, tearoff=0)
        menu_reportes.add_command(label="Consultas Avanzadas", command=self.reporte_ventas_avanzado)
        barra_menu.add_cascade(label="Reportes", menu=menu_reportes)

        # Frame principal donde se cargará el contenido dinámico
        self.frame_contenido = tk.Frame(self, bg="#f0f2f5")
        self.frame_contenido.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Cargar Dashboard al inicio
        self.mostrar_dashboard()

    # --------------------------------------------------------------------------
    # Nombre de función: limpiar_frame_contenido
    # Propósito: Elimina todos los widgets del frame principal para cambiar de vista.
    # --------------------------------------------------------------------------
    def limpiar_frame_contenido(self):
        for widget in self.frame_contenido.winfo_children():
            widget.destroy()

    # --------------------------------------------------------------------------
    # Nombre de función: cerrar_sesion_usuario
    # Propósito: Oculta la ventana principal y relanza el login.
    # --------------------------------------------------------------------------
    def cerrar_sesion_usuario(self):
        if messagebox.askyesno("Cerrar Sesión", "¿Está seguro de cerrar la sesión actual?"):
            self.withdraw() # Ocultar ventana principal
            self.limpiar_frame_contenido()
            self.mostrar_login() # Mostrar login nuevamente

    # ==========================================================================
    # MÓDULO DASHBOARD
    # ==========================================================================

    # --------------------------------------------------------------------------
    # Nombre de función: mostrar_dashboard
    # Propósito: Muestra tarjetas KPI y gráfico de stock.
    # --------------------------------------------------------------------------
    def mostrar_dashboard(self):
        self.limpiar_frame_contenido()
        tk.Label(self.frame_contenido, text=f"Bienvenido, {self.usuario_actual.upper()}", 
                 font=("Segoe UI", 22, "bold"), bg="#f0f2f5", fg="#333").pack(pady=10, anchor="w")

        # Contenedor de Tarjetas
        frame_tarjetas = tk.Frame(self.frame_contenido, bg="#f0f2f5")
        frame_tarjetas.pack(fill="x", pady=10)

        # Obtención de métricas
        try:
            total_clientes = self.ejecutar_consulta("SELECT COUNT(*) FROM Clientes").fetchone()[0]
            stock_critico = self.ejecutar_consulta("SELECT COUNT(*) FROM Inventarios WHERE cantidad <= stock_min").fetchone()[0]
            fecha_hoy = datetime.now().strftime('%Y-%m-%d')
            ventas_hoy = self.ejecutar_consulta(f"SELECT COUNT(*) FROM Ventas WHERE fecha LIKE '{fecha_hoy}%'").fetchone()[0]
        except:
            total_clientes, stock_critico, ventas_hoy = 0, 0, 0

        self.crear_tarjeta_kpi(frame_tarjetas, "Clientes Activos", str(total_clientes), "#2196F3", 0)
        self.crear_tarjeta_kpi(frame_tarjetas, "Stock Crítico", str(stock_critico), "#F44336", 1)
        self.crear_tarjeta_kpi(frame_tarjetas, "Ventas del Día", str(ventas_hoy), "#4CAF50", 2)

        # Gráfico de Stock
        if LIBRERIAS_OK:
            frame_grafico = tk.Frame(self.frame_contenido, bg="white", bd=1, relief="flat")
            frame_grafico.pack(fill="both", expand=True, pady=15)
            
            tk.Label(frame_grafico, text="Top 5 Productos con Mayor Stock", font=("Segoe UI", 12, "bold"), bg="white").pack(pady=10)

            datos = self.ejecutar_consulta("SELECT nomprod, cantidad FROM Inventarios ORDER BY cantidad DESC LIMIT 5").fetchall()
            if datos:
                nombres = [d[0] for d in datos]
                cantidades = [d[1] for d in datos]

                figura = Figure(figsize=(6, 4), dpi=100)
                eje = figura.add_subplot(111)
                eje.bar(nombres, cantidades, color="#673AB7")
                eje.set_ylabel("Unidades Disponibles")
                
                canvas = FigureCanvasTkAgg(figura, master=frame_grafico)
                canvas.draw()
                canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

    # --------------------------------------------------------------------------
    # Nombre de función: crear_tarjeta_kpi
    # Propósito: Renderiza una tarjeta visual con información resumida.
    # --------------------------------------------------------------------------
    def crear_tarjeta_kpi(self, padre, titulo, valor, color, columna):
        tarjeta = tk.Frame(padre, bg="white", bd=0, relief="raised")
        tarjeta.grid(row=0, column=columna, padx=10, sticky="ew")
        padre.grid_columnconfigure(columna, weight=1)
        
        # Línea de color superior
        tk.Frame(tarjeta, bg=color, height=5).pack(fill="x")
        
        tk.Label(tarjeta, text=titulo, font=("Segoe UI", 10), fg="gray", bg="white").pack(pady=(15,0))
        tk.Label(tarjeta, text=valor, font=("Segoe UI", 26, "bold"), fg="#333", bg="white").pack(pady=(0,15))

    # ==========================================================================
    # MÓDULO DE GESTIÓN DE USUARIOS (ADMIN)
    # ==========================================================================

    # --------------------------------------------------------------------------
    # Nombre de función: modulo_usuarios
    # Propósito: CRUD completo para administrar usuarios del sistema.
    # --------------------------------------------------------------------------
    def modulo_usuarios(self):
        self.limpiar_frame_contenido()
        tk.Label(self.frame_contenido, text="Administración de Usuarios", font=("Segoe UI", 18, "bold")).pack(pady=10)

        panel_division = tk.PanedWindow(self.frame_contenido, orient=tk.HORIZONTAL)
        panel_division.pack(fill="both", expand=True)
        
        # --- Panel Izquierdo: Formulario ---
        frame_izq = tk.Frame(panel_division, padx=15, pady=15, bg="#f9f9f9")
        panel_division.add(frame_izq, width=350)
        
        tk.Label(frame_izq, text="Datos del Usuario", font=("bold", 10), bg="#f9f9f9").pack(pady=10)
        
        tk.Label(frame_izq, text="Nombre de Usuario:", bg="#f9f9f9").pack(anchor="w")
        entry_user = ttk.Entry(frame_izq)
        entry_user.pack(fill="x", pady=5)
        
        tk.Label(frame_izq, text="Contraseña:", bg="#f9f9f9").pack(anchor="w")
        entry_pass = ttk.Entry(frame_izq, show="*")
        entry_pass.pack(fill="x", pady=5)
        
        tk.Label(frame_izq, text="Nivel de Acceso:", bg="#f9f9f9").pack(anchor="w")
        combo_nivel = ttk.Combobox(frame_izq, values=["1", "2", "3"], state="readonly")
        combo_nivel.current(2)
        combo_nivel.pack(fill="x", pady=5)
        tk.Label(frame_izq, text="1=Admin, 2=Ventas, 3=Consulta", font=("Arial", 8), fg="gray", bg="#f9f9f9").pack()
        
        # Funciones internas del módulo
        def guardar_usuario():
            usu = entry_user.get()
            pwd = entry_pass.get()
            niv = combo_nivel.get()
            
            if not usu or not pwd:
                messagebox.showerror("Error", "Debe ingresar usuario y contraseña.")
                return
            
            pwd_hash = hashlib.sha256(pwd.encode()).hexdigest()
            
            consulta = "INSERT OR REPLACE INTO Usuarios VALUES (?,?,?)"
            if self.ejecutar_consulta(consulta, (usu, pwd_hash, niv)):
                messagebox.showinfo("Éxito", "Usuario guardado correctamente.")
                cargar_tabla_usuarios()
                entry_user.delete(0, tk.END)
                entry_pass.delete(0, tk.END)

        def eliminar_usuario():
            usu = entry_user.get()
            if usu == "admin":
                messagebox.showerror("Error", "No se puede eliminar al administrador principal.")
                return
            
            if messagebox.askyesno("Confirmar", f"¿Desea eliminar al usuario {usu}?"):
                self.ejecutar_consulta("DELETE FROM Usuarios WHERE nomusu=?", (usu,))
                cargar_tabla_usuarios()
                entry_user.delete(0, tk.END)

        tk.Button(frame_izq, text="GUARDAR / ACTUALIZAR", bg="#4CAF50", fg="white", command=guardar_usuario).pack(fill="x", pady=10)
        tk.Button(frame_izq, text="ELIMINAR USUARIO", bg="#F44336", fg="white", command=eliminar_usuario).pack(fill="x", pady=5)

        # --- Panel Derecho: Lista ---
        frame_der = tk.Frame(panel_division)
        panel_division.add(frame_der)
        
        tree_usuarios = ttk.Treeview(frame_der, columns=("u", "n"), show="headings")
        tree_usuarios.heading("u", text="Usuario")
        tree_usuarios.heading("n", text="Nivel")
        tree_usuarios.pack(fill="both", expand=True, padx=10, pady=10)
        
        def cargar_tabla_usuarios():
            for item in tree_usuarios.get_children():
                tree_usuarios.delete(item)
            cursor = self.ejecutar_consulta("SELECT nomusu, nivel FROM Usuarios")
            for row in cursor:
                tree_usuarios.insert("", "end", values=row)
        
        def seleccionar_usuario(event):
            seleccion = tree_usuarios.selection()
            if seleccion:
                valores = tree_usuarios.item(seleccion[0], "values")
                entry_user.delete(0, tk.END)
                entry_user.insert(0, valores[0])
                combo_nivel.set(valores[1])
                entry_pass.delete(0, tk.END)
                messagebox.showinfo("Edición", "Para editar, ingrese la NUEVA contraseña y presione Guardar.")

        tree_usuarios.bind("<<TreeviewSelect>>", seleccionar_usuario)
        cargar_tabla_usuarios()

    # ==========================================================================
    # MÓDULO CRUD GENÉRICO (CLIENTES, PROVEEDORES, INVENTARIOS)
    # ==========================================================================

    # --------------------------------------------------------------------------
    # Nombre de función: modulo_crud_generico
    # Propósito: Genera dinámicamente la interfaz de gestión según la tabla.
    # --------------------------------------------------------------------------
    def modulo_crud_generico(self, nombre_tabla):
        self.limpiar_frame_contenido()
        
        # --- NUEVA LÓGICA DE PERMISOS SOLICITADA ---
        # Rol 1 (Admin): Puede hacer todo.
        # Rol 2 (Ventas): Puede crear/editar/eliminar SOLO en "Clientes". En los demás es solo lectura.
        # Rol 3 (Invitado): Solo lectura en todo.
        
        es_admin = (self.nivel_acceso == 1)
        es_rol_2 = (self.nivel_acceso == 2)
        
        # Permiso de escritura (Guardar/Editar/Eliminar)
        tiene_permiso_escritura = False
        
        if es_admin:
            tiene_permiso_escritura = True
        elif es_rol_2 and nombre_tabla == "Clientes":
            tiene_permiso_escritura = True
        else:
            # Rol 3, o Rol 2 en tablas que no sean Clientes
            tiene_permiso_escritura = False
            
        msg_modo = "" if tiene_permiso_escritura else " (Solo Lectura)"
        
        tk.Label(self.frame_contenido, text=f"Gestión de {nombre_tabla}{msg_modo}", font=("Segoe UI", 18, "bold"), bg="#f0f2f5").pack(pady=10)

        # Definición de campos según tabla
        columnas_db = []
        etiquetas = []
        
        if nombre_tabla == "Inventarios":
            etiquetas = ["Código Producto", "Descripción", "Cantidad", "Stock Mínimo", "Precio Base"]
            columnas_db = ["codprod", "nomprod", "cantidad", "stock_min", "costovta"]
        elif nombre_tabla == "Clientes":
            etiquetas = ["ID Cliente", "Nombre Completo", "Dirección", "Teléfono", "Ciudad"]
            columnas_db = ["codclie", "nomclie", "direc", "telef", "ciudad"]
        elif nombre_tabla == "Proveedores":
            etiquetas = ["ID (Auto)", "Cód. Producto", "Descripción Prod", "Costo", "Dirección", "Teléfono"]
            columnas_db = ["idprov", "codprod", "desc_prod", "costo", "direc", "telef"]

        # Formulario Dinámico
        frame_formulario = tk.LabelFrame(self.frame_contenido, text="Detalles del Registro", bg="#f0f2f5", padx=10, pady=10)
        frame_formulario.pack(pady=5)

        entradas_dict = {}
        
        for i, col in enumerate(columnas_db):
            tk.Label(frame_formulario, text=etiquetas[i], bg="#f0f2f5").grid(row=i, column=0, sticky="e", padx=5)
            entrada = ttk.Entry(frame_formulario, width=40)
            
            # Bloquear campos si NO tiene permiso de escritura
            if not tiene_permiso_escritura:
                entrada.state(["readonly"])
            # Bloquear ID autoincremental de proveedores siempre
            elif nombre_tabla == "Proveedores" and i == 0:
                entrada.state(["readonly"])
            
            entrada.grid(row=i, column=1, pady=2, padx=5)
            entradas_dict[col] = entrada

        # Selector de IVA (Solo para Inventarios)
        combo_iva = None
        if nombre_tabla == "Inventarios":
            tk.Label(frame_formulario, text="Categoría / Impuesto:", bg="#f0f2f5", fg="blue", font=("bold")).grid(row=5, column=0, sticky="e")
            combo_iva = ttk.Combobox(frame_formulario, values=list(TASAS_IMPUESTOS.keys()), state="readonly", width=38)
            combo_iva.current(0)
            
            # Bloquear combo si no tiene permiso
            if not tiene_permiso_escritura:
                combo_iva.config(state="disabled")
                
            combo_iva.grid(row=5, column=1, pady=5)

        # Botones de Acción
        frame_botones = tk.Frame(self.frame_contenido, bg="#f0f2f5")
        frame_botones.pack(pady=10)

        def limpiar_formulario():
            for col in columnas_db:
                # Desbloquear temporalmente para limpiar solo si tenemos permiso
                if tiene_permiso_escritura:
                    if not (nombre_tabla == "Proveedores" and col == "idprov"):
                        entradas_dict[col].state(["!readonly"])
                
                entradas_dict[col].state(["!readonly"]) # Forzar desbloqueo para borrar texto visual
                entradas_dict[col].delete(0, tk.END)

                # Volver a bloquear si corresponde
                if not tiene_permiso_escritura or (nombre_tabla == "Proveedores" and col == "idprov"):
                    entradas_dict[col].state(["readonly"])
            
            if nombre_tabla == "Inventarios": combo_iva.current(0)
            
            try: tree_crud.selection_remove(tree_crud.selection())
            except: pass

        def guardar_registro():
            pk_valor = entradas_dict[columnas_db[0]].get()
            
            # Validar duplicados (Excepto para ID autoincremental)
            if nombre_tabla != "Proveedores":
                if self.validar_existencia_registro(nombre_tabla, columnas_db[0], pk_valor):
                    messagebox.showerror("Error de Duplicado", f"El código '{pk_valor}' YA EXISTE.\nUtilice el botón 'Actualizar' para modificarlo.")
                    return

            valores = [entradas_dict[c].get() for c in (columnas_db[1:] if nombre_tabla == "Proveedores" else columnas_db)]
            
            if any(v == "" for v in valores):
                messagebox.showerror("Error", "Por favor complete todos los campos.")
                return

            # Insertar con campos extra si es Inventario
            if nombre_tabla == "Inventarios":
                categoria = combo_iva.get()
                tasa = TASAS_IMPUESTOS[categoria]
                valores.extend([categoria, tasa])
                cols_str = ",".join(columnas_db + ["categoria", "tasa_iva"])
                vals_str = ",".join(["?"] * len(valores))
            else:
                cols_str = ",".join(columnas_db[1:] if nombre_tabla == "Proveedores" else columnas_db)
                vals_str = ",".join(["?"] * len(valores))

            query = f"INSERT INTO {nombre_tabla} ({cols_str}) VALUES ({vals_str})"
            if self.ejecutar_consulta(query, valores):
                messagebox.showinfo("Guardado", "Registro creado exitosamente.")
                cargar_datos_tabla()

        def actualizar_registro():
            pk_valor = entradas_dict[columnas_db[0]].get()
            
            # Validar existencia
            if nombre_tabla != "Proveedores" and not self.validar_existencia_registro(nombre_tabla, columnas_db[0], pk_valor):
                messagebox.showerror("Error", "El registro no existe. No se puede actualizar.")
                return

            valores = [entradas_dict[c].get() for c in columnas_db[1:]]
            extra_sql = ""
            
            if nombre_tabla == "Inventarios":
                categoria = combo_iva.get()
                tasa = TASAS_IMPUESTOS[categoria]
                valores.extend([categoria, tasa])
                extra_sql = ", categoria=?, tasa_iva=?"
            
            valores.append(pk_valor) # PK va al final para el WHERE
            
            set_clause = ",".join([f"{c}=?" for c in columnas_db[1:]]) + extra_sql
            query = f"UPDATE {nombre_tabla} SET {set_clause} WHERE {columnas_db[0]}=?"
            
            if self.ejecutar_consulta(query, valores):
                messagebox.showinfo("Actualizado", "Registro modificado correctamente.")
                cargar_datos_tabla()

        def eliminar_registro():
            pk_valor = entradas_dict[columnas_db[0]].get()
            if not pk_valor: return
            
            if messagebox.askyesno("Confirmar Eliminación", "¿Está seguro de borrar permanentemente este registro?"):
                self.ejecutar_consulta(f"DELETE FROM {nombre_tabla} WHERE {columnas_db[0]}=?", (pk_valor,))
                cargar_datos_tabla()
                limpiar_formulario()

        # Renderizado de Botones
        estilo_btn = {"width": 15, "relief": "flat", "fg": "white"}
        tk.Button(frame_botones, text="Limpiar Campos", bg="#607D8B", command=limpiar_formulario, **estilo_btn).pack(side="left", padx=5)
        
        # Solo mostrar botones de acción si tiene permiso
        if tiene_permiso_escritura:
            tk.Button(frame_botones, text="Guardar Nuevo", bg="#4CAF50", command=guardar_registro, **estilo_btn).pack(side="left", padx=5)
            tk.Button(frame_botones, text="Actualizar", bg="#2196F3", command=actualizar_registro, **estilo_btn).pack(side="left", padx=5)
            tk.Button(frame_botones, text="Eliminar", bg="#F44336", command=eliminar_registro, **estilo_btn).pack(side="left", padx=5)

        # Tabla de Visualización (Treeview)
        columnas_vista = columnas_db + (["categoria", "tasa"] if nombre_tabla == "Inventarios" else [])
        tree_crud = ttk.Treeview(self.frame_contenido, columns=columnas_vista, show="headings", height=8)
        
        for col in columnas_vista:
            tree_crud.heading(col, text=col.upper())
            tree_crud.column(col, width=100)
            
        scroll = ttk.Scrollbar(self.frame_contenido, command=tree_crud.yview)
        tree_crud.configure(yscroll=scroll.set)
        tree_crud.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        def cargar_datos_tabla():
            for item in tree_crud.get_children():
                tree_crud.delete(item)
            for row in self.ejecutar_consulta(f"SELECT * FROM {nombre_tabla}"):
                tree_crud.insert("", "end", values=row)

        def seleccionar_registro(event):
            try:
                item = tree_crud.selection()[0]
                valores = tree_crud.item(item, "values")
                
                for i, col in enumerate(columnas_db):
                    entradas_dict[col].state(["!readonly"]) # Desbloquear temporalmente para escribir
                    entradas_dict[col].delete(0, tk.END)
                    entradas_dict[col].insert(0, valores[i])
                    
                    # BLOQUEO SI NO HAY PERMISO O ES PK
                    if not tiene_permiso_escritura:
                         entradas_dict[col].state(["readonly"])
                    elif i == 0: 
                        entradas_dict[col].state(["readonly"])
                
                if nombre_tabla == "Inventarios":
                    try: 
                        if not tiene_permiso_escritura: combo_iva.config(state="enabled")
                        combo_iva.set(valores[5])
                        if not tiene_permiso_escritura: combo_iva.config(state="disabled")
                    except: pass
            except: pass

        tree_crud.bind("<<TreeviewSelect>>", seleccionar_registro)
        cargar_datos_tabla()

    # ==========================================================================
    # MÓDULO PUNTO DE VENTA (POS) CON BUSCADOR MODAL
    # ==========================================================================

    # --------------------------------------------------------------------------
    # Nombre de función: modulo_ventas
    # Propósito: Interfaz de facturación con buscadores y cálculo de impuestos.
    # --------------------------------------------------------------------------
    def modulo_ventas(self):
        self.limpiar_frame_contenido()
        self.carrito_compras = []
        self.total_acumulado_ventas = 0.0

        tk.Label(self.frame_contenido, text="Punto de Venta (POS)", font=("Segoe UI", 18, "bold"), bg="#f0f2f5").pack(pady=10)

        panel_dividido = tk.PanedWindow(self.frame_contenido, orient=tk.HORIZONTAL, bg="#f0f2f5")
        panel_dividido.pack(fill="both", expand=True)

        # --- Panel Izquierdo: Controles ---
        frame_izq = tk.Frame(panel_dividido, width=400, bg="white", padx=15, pady=15)
        panel_dividido.add(frame_izq)

        # Sección Cliente (Con Lupa)
        tk.Label(frame_izq, text="Cliente:", bg="white", font=("bold", 10)).pack(anchor="w")
        frame_cli = tk.Frame(frame_izq, bg="white")
        frame_cli.pack(fill="x", pady=5)
        self.entry_cliente_pos = ttk.Entry(frame_cli)
        self.entry_cliente_pos.pack(side="left", fill="x", expand=True)
        tk.Button(frame_cli, text="🔍 Buscar", command=self.abrir_buscador_clientes, bg="#E0E0E0").pack(side="left", padx=2)

        # Sección Producto (Con Lupa)
        tk.Label(frame_izq, text="Producto:", bg="white", font=("bold", 10)).pack(anchor="w")
        frame_prod = tk.Frame(frame_izq, bg="white")
        frame_prod.pack(fill="x", pady=5)
        self.entry_prod_pos = ttk.Entry(frame_prod)
        self.entry_prod_pos.pack(side="left", fill="x", expand=True)
        tk.Button(frame_prod, text="🔍 Buscar", command=self.abrir_buscador_productos, bg="#E0E0E0").pack(side="left", padx=2)

        # Cantidad
        tk.Label(frame_izq, text="Cantidad:", bg="white").pack(anchor="w")
        self.entry_cant_pos = ttk.Entry(frame_izq)
        self.entry_cant_pos.insert(0, "1")
        self.entry_cant_pos.pack(fill="x", pady=5)

        # Label Informativo
        self.label_info_producto = tk.Label(frame_izq, text="Esperando producto...", fg="blue", bg="white")
        self.label_info_producto.pack(pady=10)

        # --- Panel Derecho: Ticket ---
        frame_der = tk.Frame(panel_dividido, bg="white", padx=10)
        panel_dividido.add(frame_der)

        cols_pos = ("prod", "base", "cant", "iva", "total")
        headers_pos = ["Producto", "Precio Base", "Cant", "IVA Total", "Subtotal"]
        self.tree_pos = ttk.Treeview(frame_der, columns=cols_pos, show="headings")
        
        for i, col in enumerate(cols_pos):
            self.tree_pos.heading(col, text=headers_pos[i])
            self.tree_pos.column(col, width=90)
        self.tree_pos.pack(fill="both", expand=True)

        self.label_total_pagar = tk.Label(frame_der, text="TOTAL A PAGAR: $0", font=("Arial", 22, "bold"), bg="#333", fg="#00FF00")
        self.label_total_pagar.pack(fill="x")

        # Eventos
        self.entry_prod_pos.bind("<KeyRelease>", self.buscar_info_producto_pos)
        self.entry_prod_pos.bind("<Return>", lambda e: self.agregar_item_pos())
        self.entry_cant_pos.bind("<Return>", lambda e: self.agregar_item_pos())

        # Botones POS
        tk.Button(frame_izq, text="AGREGAR PRODUCTO", bg="#2196F3", fg="white", command=self.agregar_item_pos, height=2).pack(fill="x", pady=10)
        
        # --- MODIFICACIÓN ROL 3: Botón de facturar deshabilitado ---
        estado_boton_facturar = "disabled" if self.nivel_acceso == 3 else "normal"
        
        tk.Button(frame_izq, text="FACTURAR VENTA", bg="#4CAF50", fg="white", state=estado_boton_facturar, command=self.facturar_venta, height=2).pack(fill="x", pady=5)

    # --------------------------------------------------------------------------
    # Nombre de función: abrir_ventana_modal
    # Propósito: Crea un popup genérico para buscar registros por nombre.
    # --------------------------------------------------------------------------
    def abrir_ventana_modal(self, titulo, tabla, columnas_head, columnas_db, entry_destino=None, callback_personalizado=None):
        top = tk.Toplevel(self)
        top.title(titulo)
        top.geometry("600x400")
        top.grab_set() # Modalidad exclusiva
        
        tk.Label(top, text="Escriba para filtrar por nombre:").pack(pady=5)
        entry_filtro = ttk.Entry(top)
        entry_filtro.pack(fill="x", padx=10)
        entry_filtro.focus()
        
        tree_modal = ttk.Treeview(top, columns=columnas_db, show="headings")
        for i, col in enumerate(columnas_db):
            tree_modal.heading(col, text=columnas_head[i])
            tree_modal.column(col, width=100)
        tree_modal.pack(fill="both", expand=True, padx=10, pady=10)
        
        def cargar_modal(filtro=""):
            for item in tree_modal.get_children(): tree_modal.delete(item)
            # Buscamos por la segunda columna (usualmente el nombre)
            col_nombre = columnas_db[1]
            query = f"SELECT {','.join(columnas_db)} FROM {tabla} WHERE {col_nombre} LIKE ?"
            for row in self.ejecutar_consulta(query, (f"%{filtro}%",)):
                tree_modal.insert("", "end", values=row)
        
        cargar_modal()
        entry_filtro.bind("<KeyRelease>", lambda e: cargar_modal(entry_filtro.get()))
        
        def seleccionar_item(event):
            try:
                valores = tree_modal.item(tree_modal.selection()[0], "values")
                pk = valores[0]
                top.destroy()
                
                if callback_personalizado:
                    callback_personalizado(pk)
                elif entry_destino:
                    entry_destino.delete(0, tk.END)
                    entry_destino.insert(0, pk)
            except: pass

        tree_modal.bind("<Double-1>", seleccionar_item)

    def abrir_buscador_clientes(self):
        self.abrir_ventana_modal("Buscar Cliente", "Clientes", ["ID", "Nombre", "Teléfono"], ["codclie", "nomclie", "telef"], entry_destino=self.entry_cliente_pos)

    def abrir_buscador_productos(self):
        def al_seleccionar_prod(pk):
            self.entry_prod_pos.delete(0, tk.END)
            self.entry_prod_pos.insert(0, pk)
            self.buscar_info_producto_pos()
            
        self.abrir_ventana_modal("Buscar Producto", "Inventarios", ["Código", "Nombre", "Precio"], ["codprod", "nomprod", "costovta"], callback_personalizado=al_seleccionar_prod)

    # --------------------------------------------------------------------------
    # Nombre de función: buscar_info_producto_pos
    # Propósito: Muestra en tiempo real el precio y stock del producto digitado.
    # --------------------------------------------------------------------------
    def buscar_info_producto_pos(self, event=None):
        cod = self.entry_prod_pos.get()
        res = self.ejecutar_consulta("SELECT nomprod, costovta, tasa_iva, cantidad FROM Inventarios WHERE codprod=?", (cod,)).fetchone()
        if res:
            nombre, precio, tasa, stock = res
            self.label_info_producto.config(text=f"{nombre} | Base: ${precio:,.0f} | Stock: {stock}")
        else:
            self.label_info_producto.config(text="Producto no encontrado")

    # --------------------------------------------------------------------------
    # Nombre de función: agregar_item_pos
    # Propósito: Añade un producto al carrito de compras y recalcula totales.
    # --------------------------------------------------------------------------
    def agregar_item_pos(self):
        codigo = self.entry_prod_pos.get()
        try: 
            cantidad = int(self.entry_cant_pos.get())
        except: 
            messagebox.showerror("Error", "Cantidad inválida"); return

        datos = self.ejecutar_consulta("SELECT nomprod, costovta, tasa_iva, cantidad FROM Inventarios WHERE codprod=?", (codigo,)).fetchone()
        
        if not datos:
            messagebox.showerror("Error", "El producto no existe."); return
            
        nombre, precio_base, tasa_iva, stock_real = datos
        
        # Verificar Stock disponible considerando lo que ya está en el carrito
        cantidad_en_carrito = sum(item['cantidad'] for item in self.carrito_compras if item['codigo'] == codigo)
        
        if (cantidad_en_carrito + cantidad) > stock_real:
            messagebox.showwarning("Stock Insuficiente", f"Solo hay {stock_real} unidades disponibles.")
            return

        iva_unitario = precio_base * tasa_iva
        total_unitario = precio_base + iva_unitario
        
        self.carrito_compras.append({
            "codigo": codigo,
            "nombre": nombre,
            "base": precio_base,
            "tasa": tasa_iva,
            "cantidad": cantidad,
            "iva_total": iva_unitario * cantidad,
            "total_linea": total_unitario * cantidad
        })
        
        self.actualizar_vista_carrito()
        
        # Limpiar campos para siguiente item
        self.entry_prod_pos.delete(0, tk.END)
        self.entry_cant_pos.delete(0, tk.END)
        self.entry_cant_pos.insert(0, "1")
        self.entry_prod_pos.focus()
        self.label_info_producto.config(text="...")

    def actualizar_vista_carrito(self):
        for item in self.tree_pos.get_children():
            self.tree_pos.delete(item)
            
        self.total_acumulado_ventas = sum(i['total_linea'] for i in self.carrito_compras)
        
        for item in self.carrito_compras:
            self.tree_pos.insert("", "end", values=(
                item['nombre'],
                f"${item['base']:,.0f}",
                item['cantidad'],
                f"${item['iva_total']:,.0f}",
                f"${item['total_linea']:,.0f}"
            ))
        
        self.label_total_pagar.config(text=f"TOTAL A PAGAR: ${self.total_acumulado_ventas:,.0f}")

    # --------------------------------------------------------------------------
    # Nombre de función: facturar_venta
    # Propósito: Guarda la venta en BD, descuenta inventario y genera PDF.
    # --------------------------------------------------------------------------
    def facturar_venta(self):
        cliente = self.entry_cliente_pos.get()
        
        if not self.carrito_compras:
            messagebox.showwarning("Alerta", "El carrito está vacío.")
            return
            
        if not self.validar_existencia_registro("Clientes", "codclie", cliente):
            messagebox.showerror("Error", "El cliente indicado no existe.")
            return

        conexion = sqlite3.connect(NOMBRE_BASE_DATOS)
        cursor = conexion.cursor()
        
        try:
            fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            for item in self.carrito_compras:
                # 1. Insertar registro de venta
                cursor.execute("""
                    INSERT INTO Ventas (fecha, codclie, codprod, nomprod, costovta, canti, tasa_iva, vriva, vrtotal) 
                    VALUES (?,?,?,?,?,?,?,?,?)
                """, (fecha_hora, cliente, item['codigo'], item['nombre'], item['base'], item['cantidad'], item['tasa'], item['iva_total'], item['total_linea']))
                
                # 2. Descontar del inventario
                cursor.execute("UPDATE Inventarios SET cantidad = cantidad - ? WHERE codprod = ?", (item['cantidad'], item['codigo']))
            
            conexion.commit()
            
            if LIBRERIAS_OK:
                self.generar_pdf_factura(cliente, fecha_hora)
            
            messagebox.showinfo("Venta Exitosa", "La venta ha sido registrada y el inventario actualizado.")
            self.modulo_ventas() # Reiniciar módulo
            
        except Exception as error:
            conexion.rollback()
            messagebox.showerror("Error Crítico", f"No se pudo procesar la venta: {error}")
        finally:
            conexion.close()

    # ==========================================================================
    # MÓDULO DE REPORTES Y PDF
    # ==========================================================================

    # --------------------------------------------------------------------------
    # Nombre de función: generar_pdf_factura
    # Propósito: Crea un archivo PDF físico con el detalle de la venta.
    # --------------------------------------------------------------------------
    def generar_pdf_factura(self, id_cliente, fecha):
        try:
            pdf = FPDF()
            pdf.add_page()
            
            # Encabezado
            pdf.set_font("Arial", "B", 16)
            pdf.cell(190, 10, "FACTURA DE VENTA POS", 0, 1, "C")
            
            pdf.set_font("Arial", "", 11)
            pdf.cell(190, 10, f"Fecha Emision: {fecha}  |  Cliente: {id_cliente}", 0, 1)
            pdf.ln(5)
            
            # Tabla Header
            pdf.set_fill_color(200, 220, 255)
            pdf.set_font("Arial", "B", 10)
            anchos = [80, 25, 30, 25, 30]
            headers = ["Producto", "Cant", "Base", "IVA", "Total"]
            
            for i, h in enumerate(headers):
                pdf.cell(anchos[i], 8, h, 1, 0, 'C', 1)
            pdf.ln()
            
            # Filas
            pdf.set_font("Arial", "", 10)
            for item in self.carrito_compras:
                pdf.cell(anchos[0], 8, str(item['nombre']), 1)
                pdf.cell(anchos[1], 8, str(item['cantidad']), 1, 0, 'C')
                pdf.cell(anchos[2], 8, f"${item['base']:,.0f}", 1, 0, 'R')
                pdf.cell(anchos[3], 8, f"${item['iva_total']:,.0f}", 1, 0, 'R')
                pdf.cell(anchos[4], 8, f"${item['total_linea']:,.0f}", 1, 1, 'R')
            
            # Total
            pdf.ln(5)
            pdf.set_font("Arial", "B", 12)
            pdf.cell(160, 10, "TOTAL PAGADO:", 0, 0, 'R')
            pdf.cell(30, 10, f"${self.total_acumulado_ventas:,.0f}", 1, 1, 'R')
            
            nombre_archivo = f"Factura_{id_cliente}_{datetime.now().strftime('%H%M%S')}.pdf"
            pdf.output(nombre_archivo)
            
            # Intentar abrir automáticamente en Windows
            if os.name == 'nt':
                os.startfile(nombre_archivo)
                
        except Exception as e:
            print(f"Error generando PDF: {e}")

    # --------------------------------------------------------------------------
    # Nombre de función: reporte_ventas_avanzado
    # Propósito: Permite filtrar el historial de ventas por criterios.
    # --------------------------------------------------------------------------
    def reporte_ventas_avanzado(self):
        ventana_rep = tk.Toplevel(self)
        ventana_rep.title("Consulta Avanzada de Ventas")
        ventana_rep.geometry("900x500")
        
        frame_filtros = tk.LabelFrame(ventana_rep, text="Filtros de Búsqueda", padx=10, pady=5)
        frame_filtros.pack(fill="x", padx=10, pady=5)
        
        var_criterio = tk.StringVar(value="TODO")
        frame_dinamico = tk.Frame(frame_filtros)
        frame_dinamico.pack(side="left", padx=20)
        
        def actualizar_input_filtro():
            for w in frame_dinamico.winfo_children(): w.destroy()
            
            # --- MODIFICACIÓN: BUSQUEDA POR RANGO DE FECHAS ---
            if var_criterio.get() == "FECHA":
                tk.Label(frame_dinamico, text="Fecha Inicio (YYYY-MM-DD):").pack(side="left")
                tk.Entry(frame_dinamico, name="fecha_ini").pack(side="left", padx=5)
                
                tk.Label(frame_dinamico, text="Fecha Fin (Opcional):").pack(side="left")
                tk.Entry(frame_dinamico, name="fecha_fin").pack(side="left", padx=5)
                
            elif var_criterio.get() == "PROD":
                tk.Label(frame_dinamico, text="Nombre Producto:").pack(side="left")
                tk.Entry(frame_dinamico, name="prod_nombre").pack(side="left")

        tk.Radiobutton(frame_filtros, text="Ver Todo", variable=var_criterio, value="TODO", command=actualizar_input_filtro).pack(side="left")
        tk.Radiobutton(frame_filtros, text="Por Fecha", variable=var_criterio, value="FECHA", command=actualizar_input_filtro).pack(side="left")
        tk.Radiobutton(frame_filtros, text="Por Producto", variable=var_criterio, value="PROD", command=actualizar_input_filtro).pack(side="left")

        tree_reporte = ttk.Treeview(ventana_rep, columns=("fecha","cli","prod","cant","iva","tot"), show="headings")
        headers = ["Fecha Venta", "Cliente", "Producto", "Cant", "IVA", "Total"]
        for i, h in enumerate(headers):
            tree_reporte.heading(tree_reporte["columns"][i], text=h)
        tree_reporte.pack(fill="both", expand=True, padx=10, pady=10)

        def ejecutar_busqueda():
            for item in tree_reporte.get_children(): tree_reporte.delete(item)
            
            query = "SELECT fecha, codclie, nomprod, canti, vriva, vrtotal FROM Ventas"
            params = ()
            
            if var_criterio.get() != "TODO":
                try:
                    if var_criterio.get() == "FECHA":
                        # Recuperar widgets por nombre asignado en name=...
                        f_ini = frame_dinamico.children['fecha_ini'].get()
                        f_fin = frame_dinamico.children['fecha_fin'].get()
                        
                        if f_ini and f_fin:
                            # Busqueda por RANGO
                            query += " WHERE fecha >= ? AND fecha <= ?"
                            # Ajustar formato fecha completa inicio del dia y fin del dia
                            params = (f"{f_ini} 00:00:00", f"{f_fin} 23:59:59")
                        elif f_ini:
                             # Busqueda EXACTA (por día)
                            query += " WHERE fecha LIKE ?"
                            params = (f"{f_ini}%",)
                            
                    elif var_criterio.get() == "PROD":
                        val = frame_dinamico.children['prod_nombre'].get()
                        query += " WHERE nomprod LIKE ?"
                        params = (f"%{val}%",)
                except: pass
            
            for row in self.ejecutar_consulta(query, params):
                tree_reporte.insert("", "end", values=row)

        tk.Button(frame_filtros, text="GENERAR REPORTE", command=ejecutar_busqueda, bg="#2196F3", fg="white").pack(side="right")
        ejecutar_busqueda()

# ==============================================================================
# PUNTO DE ENTRADA DE LA APLICACIÓN
# ==============================================================================
if __name__ == "__main__":
    app = SistemaVentasApp()
    app.mainloop()