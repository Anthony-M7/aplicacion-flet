import flet as ft
import datetime

def main(page: ft.Page):
    date_picker = ft.DatePicker()
    page.overlay.append(date_picker)

    page.add(
        ft.ElevatedButton(
            "Abrir Calendario",
             on_click=lambda e: page.open(
                ft.DatePicker(
                    first_date=datetime.datetime(year=2000, month=10, day=1),
                    last_date=datetime.datetime(year=2100, month=10, day=1),
                    
                )
            ),
        )
    )

ft.app(target=main)