import flet as ft
from views import task_view # Asegúrate de que tu archivo se llama 'views.py'

def main(page: ft.Page):
    """
    Función principal que configura la página y la vista de la aplicación.
    """
    # Configuración de la página
    page.title = "Lista de Tareas Avanzada"
    page.vertical_alignment = ft.MainAxisAlignment.START
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = "light" # Puedes cambiar a "dark" si lo prefieres

    # Instanciamos la clase principal de la vista y la agregamos a la página
    main_view = task_view.MainView(page)
    page.views.append(main_view)
    
    # Actualizamos la página para mostrar los cambios
    page.update()

if __name__ == "__main__":
    ft.app(target=main)