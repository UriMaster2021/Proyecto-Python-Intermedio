"""
run_gui.py
----------
Launcher de la aplicación de escritorio. Según la consigna, SOLO instancia
la MainWindow y arranca el bucle de eventos de Tkinter.

Uso (con el servidor ya corriendo en otra terminal):
    python run_gui.py
"""

from frontend.app import MainWindow

if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
