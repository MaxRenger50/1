from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PyQt5.QtCore import QDateTime, QTime, Qt, QTimer
from PyQt5.QtGui import QCloseEvent, QIcon, QPixmap
from PyQt5.QtWidgets import (
    QAction,
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QSystemTrayIcon,
    QTableWidget,
    QTableWidgetItem,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from .audio import AudioManager
from .db import ScheduleDatabase
from .scheduler import BellScheduler
from .styles import build_stylesheet
from .utils import WEEKDAYS, ensure_windows_autostart

APP_NAME = "Mahinda Rajapaksha College Bell System"
APP_VERSION = "v1.0.0"


@dataclass
class AppSettings:
    default_volume: int = 70
    default_fade_ms: int = 500
    dark_mode: bool = False
    autostart: bool = False


class ScheduleDialog(QDialog):
    def __init__(self, audio: AudioManager, defaults: AppSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.audio = audio
        self.setWindowTitle("Schedule Entry")
        self.resize(460, 420)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime.currentTime())
        form.addRow("Time", self.time_edit)

        self.sound_input = QLineEdit()
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse_sound)
        sound_row = QHBoxLayout()
        sound_row.addWidget(self.sound_input)
        sound_row.addWidget(browse)
        sound_wrap = QWidget()
        sound_wrap.setLayout(sound_row)
        form.addRow("Sound", sound_wrap)

        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(defaults.default_volume)
        form.addRow("Volume", self.volume)

        self.fade_enabled = QCheckBox("Enable fade")
        form.addRow("Fade", self.fade_enabled)

        self.fade_spin = QSpinBox()
        self.fade_spin.setRange(0, 8000)
        self.fade_spin.setValue(defaults.default_fade_ms)
        form.addRow("Fade (ms)", self.fade_spin)

        self.day_checks: dict[str, QCheckBox] = {}
        day_row = QHBoxLayout()
        for day in WEEKDAYS:
            cb = QCheckBox(day)
            cb.setChecked(day in WEEKDAYS[:5])
            self.day_checks[day] = cb
            day_row.addWidget(cb)
        day_wrap = QWidget()
        day_wrap.setLayout(day_row)
        form.addRow("Days", day_wrap)

        layout.addLayout(form)

        action_row = QHBoxLayout()
        test_btn = QPushButton("Test Sound")
        test_btn.clicked.connect(self._test_sound)
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.accept)
        action_row.addWidget(test_btn)
        action_row.addStretch(1)
        action_row.addWidget(save_btn)
        layout.addLayout(action_row)

    def _browse_sound(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select sound",
            str(Path.cwd()),
            "Audio Files (*.wav *.mp3 *.ogg)",
        )
        if file_path:
            self.sound_input.setText(file_path)

    def _test_sound(self) -> None:
        sound_path = self.sound_input.text().strip()
        if not sound_path:
            QMessageBox.warning(self, "Missing", "Choose a sound file first.")
            return
        if self.fade_enabled.isChecked():
            ok, msg = self.audio.play_sound_with_fade(sound_path, self.volume.value(), self.fade_spin.value())
        else:
            ok, msg = self.audio.play_sound(sound_path, self.volume.value())
        if not ok:
            QMessageBox.warning(self, "Audio", msg)

    def get_payload(self) -> dict[str, Any]:
        selected_days = [day for day, cb in self.day_checks.items() if cb.isChecked()]
        return {
            "time": self.time_edit.time().toString("HH:mm"),
            "sound_path": self.sound_input.text().strip(),
            "volume": self.volume.value(),
            "fade_enabled": self.fade_enabled.isChecked(),
            "fade_ms": self.fade_spin.value(),
            "days": selected_days,
        }

    def fill(self, schedule: dict[str, Any]) -> None:
        self.time_edit.setTime(QTime.fromString(schedule["time"], "HH:mm"))
        self.sound_input.setText(schedule["sound_path"])
        self.volume.setValue(schedule["volume"])
        self.fade_enabled.setChecked(bool(schedule["fade_enabled"]))
        self.fade_spin.setValue(schedule["fade_ms"])
        selected = set(schedule["days"].split(","))
        for day, cb in self.day_checks.items():
            cb.setChecked(day in selected)


class QuickBellDialog(QDialog):
    def __init__(self, defaults: AppSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Quick Bell")
        form = QFormLayout(self)

        self.name = QLineEdit()
        self.sound = QLineEdit()
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse)

        sound_row = QHBoxLayout()
        sound_row.addWidget(self.sound)
        sound_row.addWidget(browse)
        sound_wrap = QWidget()
        sound_wrap.setLayout(sound_row)

        self.volume = QSpinBox()
        self.volume.setRange(0, 100)
        self.volume.setValue(defaults.default_volume)
        self.fade = QCheckBox("Enable fade")
        self.fade_ms = QSpinBox()
        self.fade_ms.setRange(0, 8000)
        self.fade_ms.setValue(defaults.default_fade_ms)

        form.addRow("Name", self.name)
        form.addRow("Sound", sound_wrap)
        form.addRow("Volume", self.volume)
        form.addRow("Fade", self.fade)
        form.addRow("Fade (ms)", self.fade_ms)

        save = QPushButton("Save")
        save.clicked.connect(self.accept)
        form.addRow(save)

    def _browse(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select sound",
            str(Path.cwd()),
            "Audio Files (*.wav *.mp3 *.ogg)",
        )
        if file_path:
            self.sound.setText(file_path)


class MainWindow(QMainWindow):
    def __init__(self, db: ScheduleDatabase, audio: AudioManager, scheduler: BellScheduler) -> None:
        super().__init__()
        self.db = db
        self.audio = audio
        self.scheduler = scheduler
        self.settings = self._load_settings()

        self.setWindowTitle(APP_NAME)
        self.resize(1280, 780)

        self._build_ui()
        self._setup_tray()
        self._wire_events()

        self.scheduler.start()
        self.refresh_all()
        self._apply_theme()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        root_layout = QHBoxLayout(root)

        sidebar = QFrame()
        sidebar.setObjectName("Card")
        sidebar_layout = QVBoxLayout(sidebar)

        logo = QLabel()
        logo_path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
        if not logo_path.exists():
            logo_path = Path(__file__).resolve().parent.parent / "assets" / "logo.svg"
        if logo_path.exists():
            pix = QPixmap(str(logo_path)).scaled(150, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo.setPixmap(pix)
        else:
            logo.setText("🏫")
            logo.setAlignment(Qt.AlignCenter)
            logo.setStyleSheet("font-size: 58px;")
        sidebar_layout.addWidget(logo)

        title = QLabel("Mahinda Rajapaksha\nCollege")
        title.setObjectName("SubHeading")
        title.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(title)

        self.version_sidebar_label = QLabel(f"Version {APP_VERSION}")
        self.version_sidebar_label.setObjectName("VersionTag")
        self.version_sidebar_label.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(self.version_sidebar_label)

        self.nav = QListWidget()
        for item in ["Dashboard", "Schedule", "Shortcuts", "Settings"]:
            QListWidgetItem(item, self.nav)
        self.nav.setCurrentRow(0)
        sidebar_layout.addWidget(self.nav, 1)

        sidebar_layout.addStretch(1)
        root_layout.addWidget(sidebar, 1)

        right_panel = QVBoxLayout()
        topbar = QFrame()
        topbar.setObjectName("HeroCard")
        topbar_layout = QHBoxLayout(topbar)

        self.topbar_title = QLabel(APP_NAME)
        self.topbar_title.setObjectName("Heading")
        self.topbar_version = QLabel(f"Version {APP_VERSION}")
        self.topbar_version.setObjectName("VersionTag")
        title_wrap = QVBoxLayout()
        title_wrap.addWidget(self.topbar_title)
        title_wrap.addWidget(self.topbar_version)

        self.global_clock_label = QLabel("00:00:00")
        self.global_clock_label.setObjectName("DigitalClock")
        self.global_date_label = QLabel("--")
        self.global_date_label.setObjectName("VersionTag")
        clock_wrap = QVBoxLayout()
        clock_wrap.addWidget(self.global_clock_label, alignment=Qt.AlignRight)
        clock_wrap.addWidget(self.global_date_label, alignment=Qt.AlignRight)

        topbar_layout.addLayout(title_wrap)
        topbar_layout.addStretch(1)
        topbar_layout.addLayout(clock_wrap)

        right_panel.addWidget(topbar)

        self.stack = QStackedWidget()
        self.dashboard_page = self._make_dashboard()
        self.schedule_page = self._make_schedule_page()
        self.shortcuts_page = self._make_shortcuts_page()
        self.settings_page = self._make_settings_page()
        self.stack.addWidget(self.dashboard_page)
        self.stack.addWidget(self.schedule_page)
        self.stack.addWidget(self.shortcuts_page)
        self.stack.addWidget(self.settings_page)
        right_panel.addWidget(self.stack, 1)

        root_layout.addLayout(right_panel, 4)

    def _make_dashboard(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        hero = QFrame()
        hero.setObjectName("HeroCard")
        hero_layout = QHBoxLayout(hero)

        hero_text = QLabel(
            "Welcome to the Mahinda Rajapaksha College Bell System\n"
            "Automated schedule control, one-click emergency bells, and tray-safe background operation."
        )
        hero_text.setWordWrap(True)
        test_btn = QPushButton("Test Bell Now")
        test_btn.setObjectName("AccentButton")
        test_btn.clicked.connect(self._test_default_bell)

        hero_layout.addWidget(hero_text, 1)
        hero_layout.addWidget(test_btn)
        layout.addWidget(hero)

        stats = QHBoxLayout()
        self.status_card_value = QLabel("Idle")
        self.status_card_value.setObjectName("StatValue")
        self.next_card_value = QLabel("--")
        self.next_card_value.setObjectName("StatValue")
        self.count_card_value = QLabel("0")
        self.count_card_value.setObjectName("StatValue")

        stats.addWidget(self._stat_card("System Status", self.status_card_value))
        stats.addWidget(self._stat_card("Next Bell", self.next_card_value))
        stats.addWidget(self._stat_card("Total Schedules", self.count_card_value))
        layout.addLayout(stats)

        details = QFrame()
        details.setObjectName("Card")
        details_layout = QVBoxLayout(details)
        self.status_label = QLabel("System: Idle")
        self.current_time_label = QLabel("Current time: --")
        self.next_label = QLabel("Next bell: --")
        details_layout.addWidget(self.status_label)
        details_layout.addWidget(self.current_time_label)
        details_layout.addWidget(self.next_label)
        layout.addWidget(details)

        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(1000)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start()
        return page

    def _stat_card(self, title: str, value_label: QLabel) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        title_label = QLabel(title)
        title_label.setObjectName("StatLabel")
        card_layout.addWidget(title_label)
        card_layout.addWidget(value_label)
        return card

    def _make_schedule_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        top = QHBoxLayout()
        add_btn = QPushButton("Add Schedule")
        edit_btn = QPushButton("Edit")
        del_btn = QPushButton("Delete")
        add_btn.clicked.connect(self._add_schedule)
        edit_btn.clicked.connect(self._edit_schedule)
        del_btn.setObjectName("DangerButton")
        del_btn.clicked.connect(self._delete_schedule)
        top.addWidget(add_btn)
        top.addWidget(edit_btn)
        top.addWidget(del_btn)
        top.addStretch(1)
        layout.addLayout(top)

        self.schedule_table = QTableWidget(0, 6)
        self.schedule_table.setHorizontalHeaderLabels(["ID", "Time", "Days", "Volume", "Fade", "Sound"])
        self.schedule_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.schedule_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.schedule_table.setColumnHidden(0, True)
        layout.addWidget(self.schedule_table)

        return page

    def _make_shortcuts_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        row = QHBoxLayout()
        add_btn = QPushButton("Add Quick Bell")
        remove_btn = QPushButton("Remove Selected")
        remove_btn.setObjectName("DangerButton")
        add_btn.clicked.connect(self._add_quick_bell)
        remove_btn.clicked.connect(self._remove_quick_bell)
        row.addWidget(add_btn)
        row.addWidget(remove_btn)
        row.addStretch(1)
        layout.addLayout(row)

        self.quick_list = QListWidget()
        self.quick_list.itemDoubleClicked.connect(self._trigger_quick_bell)
        layout.addWidget(self.quick_list)

        return page

    def _make_settings_page(self) -> QWidget:
        page = QWidget()
        layout = QFormLayout(page)

        self.default_volume_spin = QSpinBox()
        self.default_volume_spin.setRange(0, 100)
        self.default_volume_spin.setValue(self.settings.default_volume)
        self.default_fade_spin = QSpinBox()
        self.default_fade_spin.setRange(0, 8000)
        self.default_fade_spin.setValue(self.settings.default_fade_ms)
        self.dark_mode_check = QCheckBox("Use dark theme")
        self.dark_mode_check.setChecked(self.settings.dark_mode)
        self.autostart_check = QCheckBox("Auto start with Windows")
        self.autostart_check.setChecked(self.settings.autostart)

        save = QPushButton("Save Settings")
        save.clicked.connect(self._save_settings)

        layout.addRow("Default volume", self.default_volume_spin)
        layout.addRow("Default fade (ms)", self.default_fade_spin)
        layout.addRow("Theme", self.dark_mode_check)
        layout.addRow("Autostart", self.autostart_check)
        layout.addRow(save)
        return page

    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(self)
        icon_path = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
        if not icon_path.exists():
            icon_path = Path(__file__).resolve().parent.parent / "assets" / "logo.svg"
        if icon_path.exists():
            self.tray.setIcon(QIcon(str(icon_path)))
        else:
            self.tray.setIcon(self.style().standardIcon(self.style().SP_ComputerIcon))

        menu = QMenu()
        open_action = QAction("Open", self)
        open_action.triggered.connect(self.showNormal)
        self.pause_action = QAction("Pause Bell System", self)
        self.pause_action.setCheckable(True)
        self.pause_action.toggled.connect(lambda paused: self.scheduler.set_running(not paused))
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self._exit_app)

        menu.addAction(open_action)
        menu.addAction(self.pause_action)
        menu.addSeparator()
        menu.addAction(exit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _wire_events(self) -> None:
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.scheduler.state_changed.connect(self._update_status_from_state)
        self.scheduler.bell_triggered.connect(self._on_bell_triggered)

    def _load_settings(self) -> AppSettings:
        return AppSettings(
            default_volume=int(self.db.get_setting("default_volume", "70")),
            default_fade_ms=int(self.db.get_setting("default_fade_ms", "500")),
            dark_mode=self.db.get_setting("dark_mode", "0") == "1",
            autostart=self.db.get_setting("autostart", "0") == "1",
        )

    def _save_settings(self) -> None:
        self.settings.default_volume = self.default_volume_spin.value()
        self.settings.default_fade_ms = self.default_fade_spin.value()
        self.settings.dark_mode = self.dark_mode_check.isChecked()
        self.settings.autostart = self.autostart_check.isChecked()

        self.db.set_setting("default_volume", str(self.settings.default_volume))
        self.db.set_setting("default_fade_ms", str(self.settings.default_fade_ms))
        self.db.set_setting("dark_mode", "1" if self.settings.dark_mode else "0")
        self.db.set_setting("autostart", "1" if self.settings.autostart else "0")

        launch_script = f'"{Path(QApplication.applicationFilePath()).resolve()}"'
        ok, message = ensure_windows_autostart(self.settings.autostart, "MRCBellSystem", launch_script)
        if not ok and self.settings.autostart:
            QMessageBox.warning(self, "Autostart", message)

        self._apply_theme()
        QMessageBox.information(self, "Settings", "Settings saved.")

    def _apply_theme(self) -> None:
        self.setStyleSheet(build_stylesheet(self.settings.dark_mode))

    def _update_clock(self) -> None:
        now = QDateTime.currentDateTime()
        self.global_clock_label.setText(now.toString("hh:mm:ss AP"))
        self.global_date_label.setText(now.toString("dddd, dd MMMM yyyy"))
        self.current_time_label.setText(f"Current time: {now.toString('hh:mm:ss AP')}")

        next_bell = self.scheduler.get_next_bell_label()
        self.next_label.setText(f"Next bell: {next_bell}")
        self.next_card_value.setText(next_bell)
        self.count_card_value.setText(str(len(self.db.fetch_schedules())))

    def _test_default_bell(self) -> None:
        schedules = self.db.fetch_schedules()
        if schedules:
            item = schedules[0]
            if item["fade_enabled"]:
                ok, msg = self.audio.play_sound_with_fade(item["sound_path"], item["volume"], item["fade_ms"])
            else:
                ok, msg = self.audio.play_sound(item["sound_path"], item["volume"])
        else:
            ok, msg = False, "No schedules available. Add one first."

        if not ok:
            QMessageBox.warning(self, "Test Bell", msg)

    def _selected_schedule_id(self) -> int | None:
        row = self.schedule_table.currentRow()
        if row < 0:
            return None
        item = self.schedule_table.item(row, 0)
        return int(item.text()) if item else None

    def _add_schedule(self) -> None:
        dialog = ScheduleDialog(self.audio, self.settings, self)
        if dialog.exec_() != QDialog.Accepted:
            return
        payload = dialog.get_payload()
        if not payload["sound_path"] or not payload["days"]:
            QMessageBox.warning(self, "Invalid", "Sound and at least one day are required.")
            return
        try:
            self.db.upsert_schedule(None, **payload)
            self.refresh_schedules()
        except Exception as err:
            QMessageBox.warning(self, "Database", f"Could not save schedule: {err}")

    def _edit_schedule(self) -> None:
        schedule_id = self._selected_schedule_id()
        if schedule_id is None:
            return
        match = next((s for s in self.db.fetch_schedules() if s["id"] == schedule_id), None)
        if match is None:
            return

        dialog = ScheduleDialog(self.audio, self.settings, self)
        dialog.fill(match)
        if dialog.exec_() != QDialog.Accepted:
            return
        payload = dialog.get_payload()
        if not payload["sound_path"] or not payload["days"]:
            QMessageBox.warning(self, "Invalid", "Sound and at least one day are required.")
            return

        try:
            self.db.upsert_schedule(schedule_id, **payload)
            self.refresh_schedules()
        except Exception as err:
            QMessageBox.warning(self, "Database", f"Could not update schedule: {err}")

    def _delete_schedule(self) -> None:
        schedule_id = self._selected_schedule_id()
        if schedule_id is None:
            return
        if QMessageBox.question(self, "Confirm", "Delete selected schedule?") != QMessageBox.Yes:
            return
        self.db.delete_schedule(schedule_id)
        self.refresh_schedules()

    def _add_quick_bell(self) -> None:
        dialog = QuickBellDialog(self.settings, self)
        if dialog.exec_() != QDialog.Accepted:
            return

        name = dialog.name.text().strip()
        sound = dialog.sound.text().strip()
        if not name or not sound:
            QMessageBox.warning(self, "Invalid", "Name and sound are required.")
            return

        self.db.create_quick_bell(name, sound, dialog.volume.value(), dialog.fade.isChecked(), dialog.fade_ms.value())
        self.refresh_quick_bells()

    def _remove_quick_bell(self) -> None:
        item = self.quick_list.currentItem()
        if not item:
            return
        quick_id = int(item.data(Qt.UserRole))
        self.db.delete_quick_bell(quick_id)
        self.refresh_quick_bells()

    def _trigger_quick_bell(self, item: QListWidgetItem) -> None:
        payload = item.data(Qt.UserRole + 1)
        if payload["fade_enabled"]:
            ok, msg = self.audio.play_sound_with_fade(payload["sound_path"], payload["volume"], payload["fade_ms"])
        else:
            ok, msg = self.audio.play_sound(payload["sound_path"], payload["volume"])
        if not ok:
            QMessageBox.warning(self, "Quick Bell", msg)

    def _on_bell_triggered(self, schedule: dict[str, Any]) -> None:
        self.status_label.setText(f"System: Running ({schedule['time']})")
        self.status_card_value.setText("Running")

    def _update_status_from_state(self, state: bool) -> None:
        self.status_label.setText("System: Running" if state else "System: Idle")
        self.status_card_value.setText("Running" if state else "Idle")

    def refresh_schedules(self) -> None:
        schedules = self.db.fetch_schedules()
        self.schedule_table.setRowCount(len(schedules))
        for row, sched in enumerate(schedules):
            self.schedule_table.setItem(row, 0, QTableWidgetItem(str(sched["id"])))
            self.schedule_table.setItem(row, 1, QTableWidgetItem(sched["time"]))
            self.schedule_table.setItem(row, 2, QTableWidgetItem(sched["days"]))
            self.schedule_table.setItem(row, 3, QTableWidgetItem(str(sched["volume"])))
            self.schedule_table.setItem(row, 4, QTableWidgetItem("Yes" if sched["fade_enabled"] else "No"))
            self.schedule_table.setItem(row, 5, QTableWidgetItem(Path(sched["sound_path"]).name))
        self.count_card_value.setText(str(len(schedules)))

    def refresh_quick_bells(self) -> None:
        self.quick_list.clear()
        for bell in self.db.fetch_quick_bells():
            item = QListWidgetItem(f"{bell['name']} ({Path(bell['sound_path']).name})")
            item.setData(Qt.UserRole, bell["id"])
            item.setData(Qt.UserRole + 1, bell)
            self.quick_list.addItem(item)

    def refresh_all(self) -> None:
        self.refresh_schedules()
        self.refresh_quick_bells()
        self._update_clock()
        self._update_status_from_state(self.scheduler.running)

    def _tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.DoubleClick:
            self.showNormal()
            self.activateWindow()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.tray.isVisible():
            self.hide()
            self.tray.showMessage(
                APP_NAME,
                "Application is still running in the system tray.",
                QSystemTrayIcon.Information,
                2500,
            )
            event.ignore()
        else:
            super().closeEvent(event)

    def _exit_app(self) -> None:
        self.tray.hide()
        self.audio.shutdown()
        QApplication.quit()
