"""Диалоги Artisha Glow: поиск BLE-устройств и подтверждение опасных действий."""

from __future__ import annotations

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import icons, protocol
from ..controller import GlowController
from ..theme import ACCENT, ACCENT_HI, MUTED, MUTED_2, SUCCESS, TEXT, WARNING
from .widgets import (
    DeviceGlyph,
    Spinner,
    clear_layout,
    make_label,
)


class ConfirmDialog(QDialog):
    def __init__(
        self,
        parent: QWidget | None,
        title: str,
        message: str,
        confirm_text: str = "Удалить",
        *,
        danger: bool = True,
    ):
        super().__init__(parent)
        self.setWindowTitle("Artisha Glow")
        self.setModal(True)
        self.setFixedWidth(430)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(12)
        t = QLabel(title)
        t.setObjectName("dialogTitle")
        lay.addWidget(t)
        m = QLabel(message)
        m.setObjectName("dialogSub")
        m.setWordWrap(True)
        lay.addWidget(m)
        lay.addSpacing(6)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        btns.addStretch(1)
        cancel = QPushButton("Отмена")
        cancel.setProperty("kind", "ghost")
        cancel.clicked.connect(self.reject)
        ok = QPushButton(confirm_text)
        ok.setProperty("kind", "danger" if danger else "primary")
        ok.clicked.connect(self.accept)
        btns.addWidget(cancel)
        btns.addWidget(ok)
        lay.addLayout(btns)
        ok.setDefault(True)


class ScanDialog(QDialog):
    """Небольшой мастер поиска. Сканирует BLE и показывает только совместимые устройства."""

    def __init__(self, controller: GlowController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self.setWindowTitle("Artisha Glow — поиск устройств")
        self.setModal(True)
        self.setMinimumWidth(620)
        self.resize(640, 560)
        self._build_ui()
        self.controller.scan_changed.connect(self.refresh)
        self.controller.state_changed.connect(self.refresh)
        self.finished.connect(self._cleanup)
        self.refresh()
        QTimer.singleShot(80, self._begin_scan)

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(12)
        title = QLabel("Поиск устройств")
        title.setObjectName("dialogTitle")
        lay.addWidget(title)
        sub = QLabel("Включите ленту и гирлянду. Если они подключены к телефону — закройте приложение-компаньон.")
        sub.setObjectName("dialogSub")
        sub.setWordWrap(True)
        lay.addWidget(sub)

        status_row = QHBoxLayout()
        status_row.setSpacing(9)
        self.spinner = Spinner(20, ACCENT)
        status_row.addWidget(self.spinner)
        self.status_label = QLabel("")
        self.status_label.setProperty("role", "caption")
        self.status_label.setWordWrap(True)
        status_row.addWidget(self.status_label, 1)
        self.count_label = QLabel("")
        self.count_label.setProperty("role", "caption")
        status_row.addWidget(self.count_label)
        lay.addLayout(status_row)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setMinimumHeight(240)
        self.scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; } "
            "QScrollArea > QWidget { background: transparent; }"
        )
        self.host = QWidget()
        self.rows = QVBoxLayout(self.host)
        self.rows.setContentsMargins(0, 0, 4, 0)
        self.rows.setSpacing(8)
        self.rows.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.host)
        lay.addWidget(self.scroll, 1)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.scan_again = QPushButton("Искать снова")
        self.scan_again.setProperty("kind", "secondary")
        self.scan_again.setCursor(Qt.CursorShape.PointingHandCursor)
        self.scan_again.clicked.connect(self.controller.start_scan)
        btns.addWidget(self.scan_again)
        btns.addStretch(1)
        self.close_btn = QPushButton("Закрыть")
        self.close_btn.setProperty("kind", "ghost")
        self.close_btn.clicked.connect(self.accept)
        btns.addWidget(self.close_btn)
        self.connect_btn = QPushButton("Подключить найденные")
        self.connect_btn.setProperty("kind", "primary")
        self.connect_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.connect_btn.clicked.connect(self._connect_all)
        btns.addWidget(self.connect_btn)
        lay.addLayout(btns)

    def _begin_scan(self) -> None:
        if not self.controller.scanning:
            self.controller.start_scan()

    def _cleanup(self, *_args) -> None:
        try:
            self.controller.scan_changed.disconnect(self.refresh)
        except Exception:
            pass
        try:
            self.controller.state_changed.disconnect(self.refresh)
        except Exception:
            pass
        self.spinner.stop()

    def _connect_all(self) -> None:
        results = self.controller.scan_results
        chosen: dict[str, dict] = {}
        for role in protocol.ROLES:
            if self.controller.connected.get(role):
                continue
            cands = [d for d in results if d.get("role") == role]
            if not cands:
                continue
            saved = self.controller.data["devices"][role].get("address") or ""
            chosen_role = next((d for d in cands if d.get("address") == saved), None)
            if chosen_role is None:
                chosen_role = max(cands, key=lambda d: d.get("rssi") if d.get("rssi") is not None else -999)
            chosen[role] = chosen_role
        for role, d in chosen.items():
            self.controller.connect_role(role, d["address"], d.get("name") or "")
        if chosen:
            self.accept()

    def _connect_one(self, device: dict) -> None:
        self.controller.connect_role(device.get("role", ""), device.get("address", ""), device.get("name", ""))
        self.accept()

    def _clear_rows(self) -> None:
        clear_layout(self.rows)

    def refresh(self) -> None:
        c = self.controller
        scanning = bool(c.scanning)
        results = list(c.scan_results)
        self.spinner.setVisible(scanning)
        if scanning:
            self.status_label.setText("Ищу Bluetooth-устройства рядом… Обычно это занимает несколько секунд.")
            self.count_label.setText("")
            self.connect_btn.setEnabled(False)
            self.scan_again.setEnabled(False)
        else:
            self.scan_again.setEnabled(True)
            self.connect_btn.setEnabled(bool(results))
            if c.scan_error:
                self.status_label.setText(c.scan_error)
            elif results:
                self.status_label.setText("Поиск завершён. Подключите нужное устройство или найденные сразу.")
            else:
                self.status_label.setText("Поиск завершён. Совместимых устройств поблизости не найдено.")
        self._clear_rows()

        if not results and not scanning:
            box = QFrame()
            box.setObjectName("emptyState")
            box.setMinimumHeight(220)
            lay = QVBoxLayout(box)
            lay.setContentsMargins(24, 26, 24, 26)
            lay.setSpacing(6)
            lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ic = QLabel()
            ic.setPixmap(icons.pixmap("radar", MUTED_2, 34))
            ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(ic)
            t = QLabel("Устройства не найдены")
            t.setObjectName("emptyTitle")
            t.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s = QLabel("Проверьте, что лента и гирлянда включены и не подключены к телефону. Затем нажмите «Искать снова».")
            s.setObjectName("emptyText")
            s.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s.setWordWrap(True)
            lay.addWidget(t)
            lay.addWidget(s)
            self.rows.addWidget(box)
            return

        if not results and scanning:
            wait = QLabel("Сканирую эфир…")
            wait.setProperty("role", "caption")
            wait.setAlignment(Qt.AlignmentFlag.AlignCenter)
            wait.setMinimumHeight(200)
            self.rows.addWidget(wait)
            return

        for device in results:
            self.rows.addWidget(self._make_row(device))

    def _make_row(self, device: dict) -> QFrame:
        role = device.get("role", "")
        frame = QFrame()
        frame.setObjectName("scanRow")
        row = QHBoxLayout(frame)
        row.setContentsMargins(12, 10, 10, 10)
        row.setSpacing(10)
        glyph = DeviceGlyph(role, ACCENT, 40)
        row.addWidget(glyph)
        col = QVBoxLayout()
        col.setSpacing(0)
        alias = QLabel(protocol.ROLE_NAMES.get(role, "Устройство"))
        alias.setStyleSheet("font-size: 13px; font-weight: 600; color: #F2F8FC;")
        name_lbl = QLabel(" ".join((device.get("name") or "").split()) + "  ·  " + (device.get("address") or ""))
        name_lbl.setProperty("role", "caption")
        col.addWidget(alias)
        col.addWidget(name_lbl)
        row.addLayout(col, 1)
        rssi = device.get("rssi")
        rssi_label = QLabel(("−" + str(abs(rssi)) + " дБм") if rssi is not None else "")
        rssi_label.setProperty("role", "caption")
        row.addWidget(rssi_label)
        state = "Подключить"
        if self.controller.connected.get(role):
            state = "В сети"
        elif self.controller.connecting.get(role):
            state = "Подключение…"
        btn = QPushButton(state)
        btn.setProperty("kind", "primary" if state == "Подключить" else "secondary")
        btn.setEnabled(state == "Подключить")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumWidth(130)
        btn.clicked.connect(lambda checked=False, d=device: self._connect_one(d))
        row.addWidget(btn)
        return frame
