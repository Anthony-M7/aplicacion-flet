import flet as ft
from database import Session, Task, Folder, get_or_create_folder
from datetime import datetime
from sqlalchemy.orm import joinedload

# Clase para la barra de la aplicación (AppBar)
class MyAppBar(ft.AppBar):
    def __init__(self, nav_drawer):
        super().__init__(
            title=ft.Text("Lista de Tareas"),
            leading=ft.IconButton(ft.Icons.MENU, on_click=lambda e: e.page.open(nav_drawer))
        )

# Clase para el menú de navegación lateral (NavigationDrawer)
class MyNavigationDrawer(ft.NavigationDrawer):
    def __init__(self, on_filter_select, add_folder_handler, toggle_theme_handler):
        super().__init__()
        self.on_filter_select = on_filter_select
        self.add_folder_handler = add_folder_handler
        
        self.new_folder_input = ft.TextField(label="Crear nueva carpeta", expand=True)
        self.add_folder_button = ft.IconButton(
            icon=ft.Icons.CREATE_NEW_FOLDER,
            tooltip="Crear carpeta",
            on_click=self.add_folder_handler
        )
        
        self.theme_switch = ft.Switch(
            label="Modo oscuro", 
            on_change=toggle_theme_handler,
            value=False
        )

        self.controls = [
            ft.ListTile(
                leading=ft.Icon(ft.Icons.ALL_INBOX),
                title=ft.Text("Todas las Tareas"),
                on_click=lambda e: self.on_filter_select("Todas las Tareas")
            ),
            ft.Divider(),
            ft.Container(
                content=ft.Row(
                    controls=[
                        self.new_folder_input,
                        self.add_folder_button
                    ],
                    alignment=ft.MainAxisAlignment.END,
                ),
                padding=ft.padding.only(left=10)
            ),
            ft.Divider(),
            self.theme_switch
        ]

    def update_folders(self, folders):
        """Actualiza la lista de carpetas en el NavigationDrawer."""
        # Se guarda el estado del Switch y se restaura después de la actualización
        current_switch_value = self.theme_switch.value
        self.controls = [
            self.controls[0],  # Todas las Tareas
            ft.Divider(),
            self.controls[-2], # Contenedor para crear carpeta
            ft.Divider(),
            self.controls[-1]  # Switch
        ]
        
        for folder in folders:
            if folder.name != "Sin Carpeta":
                self.controls.insert(
                    1,
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.FOLDER),
                        title=ft.Text(folder.name),
                        on_click=lambda e, name=folder.name: self.on_filter_select(name)
                    )
                )
        self.theme_switch.value = current_switch_value


# Clase para la sección de entrada de tareas
class TaskInputSection(ft.Column):
    def __init__(self, on_add_task, due_date_picker, folder_dropdown):
        super().__init__()
        self.due_date_picker = due_date_picker
        self.folder_dropdown = folder_dropdown
        self.task_description_input = ft.TextField(
            label="¿Qué necesitas hacer?",
            on_submit=on_add_task
        )
        self.selected_date_text = ft.Text(value="Fecha no seleccionada", size=12, italic=True)
        self.date_picker_button = ft.IconButton(
            icon=ft.Icons.CALENDAR_MONTH,
            tooltip="Seleccionar Fecha",
            on_click=lambda e: self.due_date_picker.open_picker()
        )
        
        self.controls = [
            self.task_description_input,
            ft.Row(
                controls=[
                    self.folder_dropdown,
                    self.date_picker_button,
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
            ),
            self.selected_date_text,
            ft.Divider()
        ]

# Clase para la lista de tareas
class TasksList(ft.Column):
    def __init__(self, on_task_update, on_task_delete):
        super().__init__(
            expand=True,
            scroll=ft.ScrollMode.ADAPTIVE
        )
        self.on_task_update = on_task_update
        self.on_task_delete = on_task_delete
        
    def populate(self, tasks):
        """Llena la columna con las filas de tareas."""
        self.controls.clear()
        for task in tasks:
            self.controls.append(self.create_task_row(task))

    def create_task_row(self, task):
        """Crea una fila de la interfaz para una tarea específica."""
        def toggle_completed(e):
            self.on_task_update(task.id, completed=e.control.value)
        
        def delete_task(e):
            self.on_task_delete(task.id)

        due_date_text = ft.Text(
            f"Vence: {task.due_date.strftime('%Y-%m-%d')}",
            size=12,
            italic=True,
            color=ft.Colors.GREY_600
        )
        
        folder_text = ft.Text(
            f"Carpeta: {task.folder_obj.name}",
            size=12,
            italic=True,
            color=ft.Colors.GREY_600
        )

        style_text = ft.TextStyle(
            color=ft.Colors.GREY_500 if task.completed else None,
            decoration=ft.TextDecoration.LINE_THROUGH if task.completed else None,
            decoration_color=ft.Colors.GREY_500 if task.completed else None
        )

        return ft.Row(
            controls=[
                ft.Checkbox(value=task.completed, on_change=toggle_completed),
                ft.Column(
                    controls=[
                        ft.Text(task.description, style=style_text, expand=True),
                        ft.Row([folder_text, due_date_text], spacing=10)
                    ],
                    spacing=0,
                    expand=True
                ),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=delete_task)
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
        )

# Clase principal que une todas las secciones y gestiona la lógica de la aplicación.
class MainView(ft.View):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.route = "/"
        
        # --- Carga el tema guardado ---
        saved_theme = self.page.client_storage.get("theme_mode")
        if saved_theme:
            self.page.theme_mode = saved_theme
        
        self.current_folder_name = "Todas las Tareas"
        self.current_filter_type = "Todas"

        # Controles y lógica compartida entre clases
        self.folder_dropdown = ft.Dropdown(
            label="Carpeta",
            hint_text="Selecciona o añade una carpeta",
            value="Sin Carpeta"
        )
        self.due_date_picker = ft.DatePicker(
            first_date=datetime(year=2000, month=10, day=1),
            last_date=datetime(year=2100, month=10, day=1),
            on_change=self.handle_date_change
        )
        self.page.overlay.append(self.due_date_picker)

        # Inicialización de las clases de secciones
        self.nav_drawer = MyNavigationDrawer(self.close_and_filter, self.add_folder, self.toggle_theme_mode)
        
        # --- Asegúrate de que el Switch en el drawer tenga el valor correcto ---
        self.nav_drawer.theme_switch.value = (self.page.theme_mode == "dark")
        
        self.appbar = MyAppBar(self.nav_drawer)
        self.drawer = self.nav_drawer
        
        self.task_input_section = TaskInputSection(
            on_add_task=self.add_task,
            due_date_picker=self.due_date_picker,
            folder_dropdown=self.folder_dropdown
        )
        
        self.tasks_list = TasksList(
            on_task_update=self.toggle_completed,
            on_task_delete=self.delete_task
        )
        
        # Filtros de la UI
        self.filters_row = ft.Row(
            controls=[
                ft.ElevatedButton(text="Todas", on_click=self.apply_filter, width=110),
                ft.ElevatedButton(text="Pendientes", on_click=self.apply_filter, width=110),
                ft.ElevatedButton(text="Completadas", on_click=self.apply_filter, width=110),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=10
        )
        
        # Ensamblamos la vista final
        self.controls = [
            ft.Container(
                content=ft.Column(
                    controls=[
                        self.filters_row,
                        self.task_input_section,
                        self.tasks_list,
                    ],
                    expand=True
                ),
                expand=True,
                padding=10
            )
        ]
        
        self.floating_action_button = ft.FloatingActionButton(
            icon=ft.Icons.ADD,
            on_click=self.add_task
        )
        
        # Lógica inicial
        self.load_folders()
        self.show_tasks_by_folder("Todas las Tareas")
    
    # --- Funciones de Lógica de Negocio y UI ---
    
    def toggle_theme_mode(self, e):
        """Alterna entre el modo claro y oscuro de la aplicación y lo guarda."""
        if self.page.theme_mode == "light":
            self.page.theme_mode = "dark"
        else:
            self.page.theme_mode = "light"
        self.page.update()
        
        # Guarda la preferencia del tema en el almacenamiento del cliente
        self.page.client_storage.set("theme_mode", self.page.theme_mode)

    def close_and_filter(self, folder_name):
        """Cierra el menú lateral y filtra las tareas."""
        # self.page.drawer.close()
        self.current_folder_name = folder_name
        self.show_tasks_by_folder(folder_name, self.current_filter_type)

    def handle_date_change(self, e):
        """Actualiza el texto de la fecha seleccionada en la interfaz."""
        if self.due_date_picker.value:
            self.task_input_section.selected_date_text.value = f"Fecha seleccionada: {self.due_date_picker.value.strftime('%Y-%m-%d')}"
        else:
            self.task_input_section.selected_date_text.value = "Fecha no seleccionada"
        self.page.update()

    def add_folder(self, e):
        """Crea una nueva carpeta y actualiza la UI."""
        folder_name = self.nav_drawer.new_folder_input.value
        if folder_name:
            session = Session()
            get_or_create_folder(session, folder_name)
            session.close()

            self.nav_drawer.new_folder_input.value = ""
            self.load_folders()

    def load_folders(self):
        """Carga las carpetas de la base de datos y las actualiza en los controles."""
        session = Session()
        folders = session.query(Folder).order_by(Folder.name).all()
        session.close()
        
        self.nav_drawer.update_folders(folders)
        
        self.folder_dropdown.options = [ft.dropdown.Option("Sin Carpeta")]
        for folder in folders:
            if folder.name != "Sin Carpeta":
                self.folder_dropdown.options.append(ft.dropdown.Option(folder.name))
        self.page.update()

    def apply_filter(self, e):
        """Filtra las tareas según el botón presionado."""
        self.current_filter_type = e.control.text
        self.show_tasks_by_folder(self.current_folder_name, self.current_filter_type)

    def show_tasks_by_folder(self, folder_name, filter_type="Todas"):
        """Obtiene las tareas de la base de datos y actualiza la lista."""
        session = Session()
        if folder_name == "Todas las Tareas":
            query = session.query(Task).options(joinedload(Task.folder_obj))
        else:
            folder_obj = session.query(Folder).filter_by(name=folder_name).first()
            if not folder_obj:
                session.close()
                self.tasks_list.populate([])
                self.page.update()
                return
            query = session.query(Task).filter(Task.folder_id == folder_obj.id).options(joinedload(Task.folder_obj))
            
        if filter_type == "Pendientes":
            query = query.filter_by(completed=False)
        elif filter_type == "Completadas":
            query = query.filter_by(completed=True)
            
        tasks = query.order_by(Task.completed, Task.due_date).all()
        session.close()
        self.tasks_list.populate(tasks)
        self.page.update()
        
    def add_task(self, e):
        """Añade una nueva tarea a la base de datos y actualiza la lista."""
        description = self.task_input_section.task_description_input.value
        if description:
            session = Session()
            folder_obj = get_or_create_folder(session, self.folder_dropdown.value)

            new_task = Task(
                description=description,
                due_date=self.due_date_picker.value if self.due_date_picker.value else datetime.utcnow(),
                folder_id=folder_obj.id
            )
            session.add(new_task)
            session.commit()
            session.close()

            self.task_input_section.task_description_input.value = ""
            self.task_input_section.selected_date_text.value = "Fecha no seleccionada"
            self.show_tasks_by_folder(self.current_folder_name, self.current_filter_type)
            self.page.update()

    def toggle_completed(self, task_id, completed):
        """Cambia el estado de una tarea."""
        session = Session()
        task_to_update = session.query(Task).get(task_id)
        if task_to_update:
            task_to_update.completed = completed
            session.commit()
        session.close()
        self.show_tasks_by_folder(self.current_folder_name, self.current_filter_type)

    def delete_task(self, task_id):
        """Elimina una tarea de la base de datos."""
        session = Session()
        task_to_delete = session.query(Task).get(task_id)
        if task_to_delete:
            session.delete(task_to_delete)
            session.commit()
        session.close()
        self.show_tasks_by_folder(self.current_folder_name, self.current_filter_type)