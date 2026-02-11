from pathlib import Path
import sys

from PyQt5.QtWidgets import QApplication

from src.app_window import MainWindow
from src.audio import AudioManager
from src.db import ScheduleDatabase
from src.scheduler import BellScheduler


def main() -> int:
    app = QApplication(sys.argv)

    db_path = Path(__file__).resolve().parent / "data" / "schedule.db"
    db = ScheduleDatabase(db_path)
    audio = AudioManager()
    audio.init_audio()
    scheduler = BellScheduler(db, audio)

    window = MainWindow(db, audio, scheduler)
    window.show()
    exit_code = app.exec_()

    audio.shutdown()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
