from __future__ import annotations

from datetime import datetime

from PyQt5.QtCore import QObject, QTimer, pyqtSignal

from .audio import AudioManager
from .db import ScheduleDatabase


class BellScheduler(QObject):
    """Background bell schedule checker."""

    bell_triggered = pyqtSignal(dict)
    state_changed = pyqtSignal(bool)

    def __init__(self, db: ScheduleDatabase, audio: AudioManager) -> None:
        super().__init__()
        self.db = db
        self.audio = audio
        self.running = True
        self._last_trigger_key: str | None = None

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)

    def start(self) -> None:
        self.timer.start()

    def set_running(self, state: bool) -> None:
        self.running = state
        self.state_changed.emit(state)

    def _tick(self) -> None:
        if not self.running:
            return

        now = datetime.now()
        now_time = now.strftime("%H:%M")
        weekday = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][now.weekday()]

        schedules = self.db.fetch_schedules()
        for schedule in schedules:
            if schedule["time"] != now_time:
                continue

            days = set(filter(None, schedule["days"].split(",")))
            if weekday not in days:
                continue

            trigger_key = f"{schedule['id']}-{now.strftime('%Y%m%d%H%M')}"
            if self._last_trigger_key == trigger_key:
                return

            self._last_trigger_key = trigger_key
            self._trigger(schedule)
            return

    def _trigger(self, schedule: dict) -> None:
        if bool(schedule["fade_enabled"]):
            self.audio.play_sound_with_fade(
                schedule["sound_path"], schedule["volume"], schedule["fade_ms"]
            )
        else:
            self.audio.play_sound(schedule["sound_path"], schedule["volume"])

        self.bell_triggered.emit(schedule)

    def get_next_bell_label(self) -> str:
        schedules = self.db.fetch_schedules()
        if not schedules:
            return "No schedules"

        now = datetime.now()
        weekday = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][now.weekday()]

        today = []
        for sched in schedules:
            days = set(filter(None, sched["days"].split(",")))
            if weekday in days and sched["time"] >= now.strftime("%H:%M"):
                today.append(sched["time"])
        if today:
            return min(today)

        future = []
        day_order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for offset in range(1, 8):
            future_day = day_order[(now.weekday() + offset) % 7]
            for sched in schedules:
                days = set(filter(None, sched["days"].split(",")))
                if future_day in days:
                    future.append((offset, sched["time"], future_day))
        if not future:
            return "No schedules"

        offset, t, day = sorted(future, key=lambda item: (item[0], item[1]))[0]
        if offset == 1:
            return f"Tomorrow {t}"
        return f"{day} {t}"
