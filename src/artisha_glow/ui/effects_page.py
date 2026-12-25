"""Страница «Эффекты»: 234 узора гирлянды, классика и микрофон."""

from __future__ import annotations

from collections import Counter

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import catalog, icons, protocol
from ..catalog import EffectInfo
from ..controller import GlowController
from ..theme import ACCENT, ACCENT_HI, MUTED, MUTED_2, SUCCESS, TEXT, WARNING
from .widgets import (
    EffectGlyph,
    MenuSelect,
    SegmentedControl,
    SlimSlider,
    clear_layout,
    make_icon_button,
    make_label,
    repolish_widget,
    set_prop,
    signals_blocked,
)


def plural_ru(n: int, one: str, few: str, many: str) -> str:
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


class EffectCard(QFrame):
    chosen = Signal(str)
    favorite_toggled = Signal(str)

    def __init__(self, info: EffectInfo, favorite: bool, active: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self.info = info
        self.key = info.key
        self._favorite = bool(favorite)
        self.setObjectName("effectCard")
        self.setProperty("active", bool(active))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumHeight(62)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 9, 9, 9)
        row.setSpacing(10)
        self.glyph = EffectGlyph(self.key, 40)
        row.addWidget(self.glyph)
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(1)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(7)
        self.name_label = QLabel(info.name)
        self.name_label.setObjectName("effectName")
        self.name_label.setWordWrap(True)
        self.name_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        top.addWidget(self.name_label, 1)
        self.active_badge = QLabel("ИГРАЕТ")
        self.active_badge.setProperty("role", "badge")
        self.active_badge.setProperty("tone", "accent")
        self.active_badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.active_badge.setVisible(bool(active))
        top.addWidget(self.active_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        col.addLayout(top)
        sub = self._make_sub(info)
        self.sub_label = QLabel(sub)
        self.sub_label.setObjectName("effectSub")
        self.sub_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        col.addWidget(self.sub_label)
        row.addLayout(col, 1)

        self.star = make_icon_button("star", "В избранное", 17, MUTED)
        self.star.setCheckable(True)
        self.star.setChecked(self._favorite)
        self.star.setFixedSize(32, 32)
        self.star.setCursor(Qt.CursorShape.PointingHandCursor)
        self.star.setToolTip("Убрать из избранного" if self._favorite else "В избранное")
        self.star.clicked.connect(self._on_star)
        row.addWidget(self.star, 0, Qt.AlignmentFlag.AlignVCenter)
        self._style_star()
        self.setToolTip(f"{info.name}\n{info.name_en}\nID {info.id} · {catalog.kind_label(info.kind)}")

    @staticmethod
    def _make_sub(info: EffectInfo) -> str:
        if info.kind == "pattern":
            return f"{info.tab_ru} · узор {info.id}"
        if info.kind == "classic":
            return f"Классика · 0x{info.id:02X} · {info.name_en}"
        return f"Микрофон · 0x{info.id:02X} · {info.name_en}"

    def _style_star(self) -> None:
        if self._favorite:
            pm = icons.filled_pixmap("star", ACCENT_HI, 17)
            self.star.setIcon(QIcon(pm))
        else:
            self.star.setIcon(QIcon(icons.pixmap("star", MUTED, 17)))
        self.star.setToolTip("Убрать из избранного" if self._favorite else "В избранное")
        self.star.setAccessibleName(("Убрать " if self._favorite else "Добавить ") + self.info.name + (" из избранного" if self._favorite else " в избранное"))

    def _on_star(self) -> None:
        self.favorite_toggled.emit(self.key)

    def set_favorite(self, favorite: bool) -> None:
        favorite = bool(favorite)
        if favorite == self._favorite:
            return
        self._favorite = favorite
        with signals_blocked(self.star):
            self.star.setChecked(favorite)
        self._style_star()
        self.update()

    def set_active(self, active: bool) -> None:
        active = bool(active)
        if bool(self.property("active")) == active:
            return
        self.setProperty("active", active)
        self.active_badge.setVisible(active)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.chosen.emit(self.key)
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.chosen.emit(self.key)
            event.accept()
            return
        super().keyPressEvent(event)


class EffectsPage(QWidget):
    FAV_FILTER_TIP = "Показать только избранные эффекты"

    def __init__(self, controller: GlowController, parent: QWidget | None = None):
        super().__init__(parent)
        self.controller = controller
        self._role = controller.ui.get("effects_target", protocol.ROLE_GARLAND)
        if self._role not in protocol.ROLES:
            self._role = protocol.ROLE_GARLAND
        self._tab = catalog.effect_tabs(self._role)[0][0]
        self._category = "all"
        self._favorites_only = False
        self._cards: dict[str, EffectCard] = {}
        self._updating = False
        self._last_active: object = object()
        self._last_favs: tuple[str, ...] | None = None
        self._cat_counts = Counter(e.tab for e in catalog.PATTERN_EFFECTS)
        self._filter_timer = QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(110)
        self._filter_timer.timeout.connect(self._apply_filters)
        self._build_ui()
        self._apply_role(self._role, rebuild=True)

    # ------------------------------------------------------------------- header
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 26, 32, 20)
        root.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(16)
        titles = QVBoxLayout()
        titles.setSpacing(3)
        title = QLabel("Эффекты")
        title.setProperty("role", "pageTitle")
        subtitle = QLabel("Узоры, классика и микрофон. Выберите устройство и запустите режим.")
        subtitle.setProperty("role", "pageSub")
        subtitle.setWordWrap(True)
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles, 1)
        self.role_control = SegmentedControl(
            [(protocol.ROLE_GARLAND, "Гирлянда"), (protocol.ROLE_STRIP, "Лента")]
        )
        self.role_control.setFixedWidth(242)
        self.role_control.changed.connect(self._on_role_control)
        header.addWidget(self.role_control, 0, Qt.AlignmentFlag.AlignVCenter)
        self.role_state = QLabel("в сети")
        self.role_state.setProperty("role", "badge")
        self.role_state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.role_state.setFixedWidth(84)
        header.addWidget(self.role_state, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(header)

        # Панель фильтров
        self.toolbar = QFrame()
        self.toolbar.setProperty("card", True)
        tool = QVBoxLayout(self.toolbar)
        tool.setContentsMargins(16, 13, 16, 13)
        tool.setSpacing(11)
        top = QHBoxLayout()
        top.setSpacing(12)
        self.tabs = SegmentedControl()
        self.tabs.changed.connect(self._on_tab_changed)
        top.addWidget(self.tabs)
        top.addStretch(1)
        self.search = QLineEdit()
        self.search.setObjectName("searchField")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(262)
        self.search.setFixedHeight(36)
        self.search.setPlaceholderText("Поиск по эффектам…")
        self.search.setAccessibleName("Поиск по эффектам")
        search_action = QAction(QIcon(icons.pixmap("search", MUTED, 16)), "", self.search)
        self.search.addAction(search_action, QLineEdit.ActionPosition.LeadingPosition)
        self.search.textChanged.connect(lambda _text: self._filter_timer.start())
        top.addWidget(self.search)
        tool.addLayout(top)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        self.category_select = MenuSelect([("all", "Все категории")])
        self.category_select.setFixedHeight(34)
        self.category_select.valueChanged.connect(self._on_category_changed)
        bottom.addWidget(self.category_select)
        self.fav_btn = make_icon_button("star", self.FAV_FILTER_TIP, 17, MUTED)
        self.fav_btn.setCheckable(True)
        self.fav_btn.setFixedSize(34, 34)
        self.fav_btn.toggled.connect(self._on_favorites_filter)
        bottom.addWidget(self.fav_btn)
        self.count_label = QLabel("")
        self.count_label.setProperty("role", "caption")
        bottom.addWidget(self.count_label)
        bottom.addStretch(1)
        self.slider_caption = QLabel("Скорость")
        self.slider_caption.setProperty("role", "caption")
        bottom.addWidget(self.slider_caption)
        self.speed_slider = SlimSlider()
        self.speed_slider.setRange(0, 100)
        self.speed_slider.setFixedWidth(158)
        self.speed_slider.valueChanged.connect(self._on_slider_value)
        bottom.addWidget(self.speed_slider)
        self.speed_value = QLabel("50")
        self.speed_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.speed_value.setStyleSheet('font-family: "Bahnschrift"; font-size: 16px; color: #F2F8FC;')
        self.speed_value.setFixedWidth(32)
        bottom.addWidget(self.speed_value)
        tool.addLayout(bottom)
        root.addWidget(self.toolbar)

        # Прокручиваемая сетка карточек
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; } "
            "QScrollArea > QWidget { background: transparent; }"
        )
        self.scroll_content = QWidget()
        self.grid = QGridLayout(self.scroll_content)
        self.grid.setContentsMargins(0, 0, 6, 16)
        self.grid.setHorizontalSpacing(10)
        self.grid.setVerticalSpacing(10)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.scroll_content)
        root.addWidget(self.scroll, 1)

    # ---------------------------------------------------------------- role / tabs
    def _apply_role(self, role: str, *, rebuild: bool = False) -> None:
        if role not in protocol.ROLES:
            role = protocol.ROLE_GARLAND
        self._role = role
        self._tab = catalog.effect_tabs(role)[0][0]
        self._category = "all"
        self._favorites_only = False
        self._last_active = object()
        self._last_favs = None
        self._populate_tabs()
        with signals_blocked(self.search):
            self.search.clear()
        with signals_blocked(self.fav_btn):
            self.fav_btn.setChecked(False)
        self._style_fav_filter()
        self.role_control.set_value(role, emit=False)
        self._update_toolbar_for_tab()
        if rebuild:
            self._apply_filters()
        else:
            self._filter_timer.start()

    def _on_role_control(self, role: str) -> None:
        if role == self._role:
            return
        # Немедленно перестроим UI, а контроллер сохранит выбор и разошлёт state_changed.
        self._apply_role(role, rebuild=True)
        self.controller.set_effects_target(role)

    def _populate_tabs(self) -> None:
        opts = [(kind, f"{label} · {count}") for kind, label, count in catalog.effect_tabs(self._role)]
        self.tabs.set_options(opts, current=self._tab)

    def _update_toolbar_for_tab(self) -> None:
        is_pattern = self._tab == "pattern"
        self.category_select.setVisible(is_pattern)
        if is_pattern:
            opts = [("all", "Все категории")]
            for tab in catalog.PATTERN_CATEGORY_ORDER:
                if self._cat_counts.get(tab):
                    opts.append((tab, f"{catalog.PATTERN_CATEGORY_RU.get(tab, tab)} · {self._cat_counts[tab]}"))
            self.category_select.set_options(opts, current=self._category if self._category in {o[0] for o in opts} else "all")
        if self._tab == "pattern":
            self.search.setPlaceholderText("Поиск по 234 узорам…")
            self.slider_caption.setText("Скорость")
        elif self._tab == "classic":
            self.search.setPlaceholderText("Поиск по классике…")
            self.slider_caption.setText("Скорость")
        else:
            self.search.setPlaceholderText("Поиск по микрофону…")
            self.slider_caption.setText("Чувствительность")

    def _on_tab_changed(self, kind: str) -> None:
        if kind == self._tab:
            return
        self._tab = kind
        self._category = "all"
        self._favorites_only = False
        with signals_blocked(self.search):
            self.search.clear()
        with signals_blocked(self.fav_btn):
            self.fav_btn.setChecked(False)
        self._style_fav_filter()
        self._update_toolbar_for_tab()
        self._apply_filters()

    def open_tab(self, kind: str) -> None:
        """Публичный переход на вкладку (используется кнопкой со страницы «Датчики»)."""
        if self._role != protocol.ROLE_GARLAND:
            self._apply_role(protocol.ROLE_GARLAND, rebuild=True)
        if kind == self._tab:
            return
        self._tab = kind
        self._category = "all"
        self._favorites_only = False
        with signals_blocked(self.search):
            self.search.clear()
        with signals_blocked(self.fav_btn):
            self.fav_btn.setChecked(False)
        self._style_fav_filter()
        self._populate_tabs()
        self._update_toolbar_for_tab()
        self._apply_filters()

    def _on_category_changed(self, value: str) -> None:
        self._category = value or "all"
        self._apply_filters()

    def _style_fav_filter(self) -> None:
        checked = self._favorites_only
        self.fav_btn.setProperty("checked", bool(checked))
        repolish_widget(self.fav_btn)
        if checked:
            self.fav_btn.setIcon(QIcon(icons.filled_pixmap("star", ACCENT_HI, 17)))
        else:
            self.fav_btn.setIcon(QIcon(icons.pixmap("star", MUTED, 17)))
        self.fav_btn.setToolTip("Показать все эффекты" if checked else self.FAV_FILTER_TIP)
        self.fav_btn.setAccessibleName("Фильтр избранного")

    def _on_favorites_filter(self, checked: bool) -> None:
        self._favorites_only = bool(checked)
        self._style_fav_filter()
        self._apply_filters()

    # ---------------------------------------------------------------- filter / build
    def _apply_filters(self) -> None:
        self._filter_timer.stop()
        role, tab = self._role, self._tab
        all_items = catalog.effects_for(role, tab)
        query = self.search.text().strip().lower()
        favs = set(self.controller.data["favorites"].get(role, []))
        items: list[EffectInfo] = []
        for info in all_items:
            if tab == "pattern" and self._category != "all" and info.tab != self._category:
                continue
            if self._favorites_only and info.key not in favs:
                continue
            if query and query not in info.name.lower() and query not in info.name_en.lower() and query not in info.tab_ru.lower():
                continue
            items.append(info)
        self._rebuild_grid(items, all_items)
        self._update_count(len(items), len(all_items), bool(query) or self._category != "all" or self._favorites_only)
        self.scroll.verticalScrollBar().setValue(0)

    def _rebuild_grid(self, items: list[EffectInfo], all_items: list[EffectInfo]) -> None:
        clear_layout(self.grid)
        self._cards = {}
        active = self.controller.data["controls"][self._role].get("active_effect")
        favs = set(self.controller.data["favorites"].get(self._role, []))
        if not items:
            self._add_empty_state(all_items)
        else:
            for index, info in enumerate(items):
                card = EffectCard(info, info.key in favs, info.key == active)
                card.chosen.connect(self._on_card_chosen)
                card.favorite_toggled.connect(self._on_favorite)
                self.grid.addWidget(card, index // 2, index % 2)
                self._cards[info.key] = card
        self._last_active = active
        self._last_favs = tuple(self.controller.data["favorites"].get(self._role, []))

    def _add_empty_state(self, all_items: list[EffectInfo]) -> None:
        box = QFrame()
        box.setObjectName("emptyState")
        box.setMinimumHeight(210)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(24, 25, 24, 25)
        lay.setSpacing(6)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl = QLabel()
        icon_lbl.setPixmap(icons.pixmap("star" if self._favorites_only else "search", MUTED_2, 30))
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(icon_lbl)
        if self._favorites_only and not self.controller.data["favorites"].get(self._role):
            title, text = "В избранном пока пусто", "Нажмите ☆ у любого эффекта — он появится здесь и будет под рукой."
        else:
            title, text = "Ничего не найдено", "Попробуйте изменить запрос или выбрать другую категорию."
        t = QLabel(title)
        t.setObjectName("emptyTitle")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s = QLabel(text)
        s.setObjectName("emptyText")
        s.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s.setWordWrap(True)
        lay.addWidget(t)
        lay.addWidget(s)
        self.grid.addWidget(box, 0, 0, 1, 2, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

    def _update_count(self, shown: int, total: int, filtered: bool) -> None:
        if filtered:
            self.count_label.setText(f"Показано {shown} из {total}")
        else:
            word = plural_ru(total, "эффект", "эффекта", "эффектов")
            self.count_label.setText(f"{total} {word}")

    def _update_card_states(self, active: str | None, favs: tuple[str, ...]) -> None:
        fav_set = set(favs)
        for key, card in self._cards.items():
            card.set_active(key == active)
            card.set_favorite(key in fav_set)

    # ---------------------------------------------------------------- handlers
    def _on_card_chosen(self, key: str) -> None:
        info = catalog.effect_by_key(key)
        if info is None:
            return
        self.controller.choose_effect(self._role, info.kind, info.id)

    def _on_favorite(self, key: str) -> None:
        self.controller.toggle_favorite(self._role, key)

    def _on_slider_value(self, value: int) -> None:
        if self._updating:
            return
        if self._tab == "mic":
            self.controller.set_mic_sensitivity(self._role, int(value))
        else:
            self.controller.set_speed(self._role, int(value))

    # ------------------------------------------------------------------ refresh
    def refresh(self) -> None:
        c = self.controller
        target = c.ui.get("effects_target", protocol.ROLE_GARLAND)
        if target not in protocol.ROLES:
            target = protocol.ROLE_GARLAND
        if target != self._role:
            self._apply_role(target, rebuild=True)
        self._updating = True
        try:
            role = self._role
            online = bool(c.connected.get(role))
            tone = "good" if online else "warn"
            text = "в сети" if online else "не в сети"
            if self.role_state.text() != text:
                self.role_state.setText(text)
            if self.role_state.property("tone") != tone:
                self.role_state.setProperty("tone", tone)
                repolish_widget(self.role_state)
            self.role_state.setToolTip(f"{protocol.ROLE_NAMES[role]}: " + ("подключена" if online else "не в сети — команды не отправляются"))
            if self.role_control.value() != role:
                self.role_control.set_value(role, emit=False)

            ctrl = c.data["controls"][role]
            active = ctrl.get("active_effect")
            favs = tuple(c.data["favorites"].get(role, []))
            active_changed = active != self._last_active
            favs_changed = favs != self._last_favs
            if active_changed or favs_changed:
                self._update_card_states(active, favs)
                self._last_active = active
                self._last_favs = favs
            if favs_changed and self._favorites_only:
                self._apply_filters()
                return

            if self._tab == "mic":
                value = int(ctrl.get("mic_sensitivity", 60))
                accent = WARNING
            else:
                value = int(ctrl.get("speed", 50))
                accent = ACCENT
            with signals_blocked(self.speed_slider):
                self.speed_slider.setRange(0, 100)
                self.speed_slider.setValue(max(0, min(100, value)))
                self.speed_slider.set_accent(accent)
                self.speed_slider.setEnabled(online)
            self.speed_value.setText(str(max(0, min(100, value))))
            self.speed_value.setEnabled(online)
            self.slider_caption.setEnabled(online)
        finally:
            self._updating = False
