"""Ponto de entrada da aplicação Raposa Virtual."""

from ui.app_window import FoxAppWindow


def main() -> None:
    app = FoxAppWindow()
    app.run()


if __name__ == "__main__":
    main()
