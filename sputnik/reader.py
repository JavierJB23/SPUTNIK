"""Section-oriented Qt reader for both authorized lessons and isolated demonstrations."""

from html import escape
from urllib.parse import urlsplit
from PySide6.QtCore import Qt, QTimer, QAbstractTableModel, QModelIndex, QRect, QSize
from PySide6.QtGui import QPixmap, QTextCursor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLayout,
    QTreeWidget,
    QTreeWidgetItem,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QSplitter,
    QScrollArea,
    QPushButton,
    QLineEdit,
    QFrame,
    QDialog,
    QTableView,
    QHeaderView,
    QSizePolicy,
    QMenu,
    QMessageBox,
    QTextEdit,
)
from .study_dialogs import btn, text, Note, Records, Export
from .study import preference, remember
from .theory import content, search, study_blocks, mirrors_objectives, resource_caption, resource_credit
from .bibliography import bibliography


class AdaptiveRow(QLayout):
    """Two logical groups, one row when they fit, two otherwise.

    The minimum width is the largest group, not their sum. Height-for-width
    reserves the second row before the parent lays out the reading viewport.
    No fixed button widths, elision, hidden actions or resize-event hysteresis.
    """
    def __init__(self, first, second, *, wide_floor=0, gap=5):
        super().__init__()
        self._items = []
        self.wide_floor = wide_floor
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(gap)
        self.addWidget(first)
        self.addWidget(second)

    def addItem(self, item):
        self._items.append(item)
        self.invalidate()

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < self.count() else None

    def takeAt(self, index):
        if 0 <= index < self.count():
            item = self._items.pop(index)
            self.invalidate()
            return item

    def expandingDirections(self):
        return Qt.Orientation.Horizontal

    def hasHeightForWidth(self):
        return True

    def _wide_width(self):
        return max(self.wide_floor, sum(i.sizeHint().width() for i in self._items)
                   + self.spacing() * max(0, self.count() - 1))

    def minimumSize(self):
        if not self._items:
            return QSize(0, 0)
        return QSize(max(i.minimumSize().width() for i in self._items),
                     max(i.minimumSize().height() for i in self._items))

    def sizeHint(self):
        width = self._wide_width()
        return QSize(width, self.heightForWidth(width))

    @staticmethod
    def _height(item, width):
        h = item.heightForWidth(width) if item.hasHeightForWidth() else -1
        return max(item.minimumSize().height(), item.sizeHint().height() if h < 0 else h)

    def _placements(self, width):
        if self.count() != 2:
            return [(i, QRect(0, 0, width, self._height(i, width))) for i in self._items]
        first, second = self._items
        right = min(width, max(second.minimumSize().width(), second.sizeHint().width()))
        gap = self.spacing()
        if width >= self._wide_width():
            left = width - right - gap
            h = max(self._height(first, left), self._height(second, right))
            return [(first, QRect(0, 0, left, h)),
                    (second, QRect(left + gap, 0, right, h))]
        h = self._height(first, width)
        return [(first, QRect(0, 0, width, h)),
                (second, QRect(width - right, h + gap, right, self._height(second, right)))]

    def heightForWidth(self, width):
        return max((rect.bottom() + 1 for _, rect in self._placements(width)), default=0)

    def minimumHeightForWidth(self, width):
        return self.heightForWidth(width)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        for item, geometry in self._placements(rect.width()):
            item.setGeometry(geometry.translated(rect.topLeft()))


class ControlFlow(QLayout):
    """Keep whole controls visible; wrap within a group if native metrics demand it.

    A group's minimum width is its widest individual control, not the sum
    of a fixed row. The same geometry calculation drives height-for-width
    and placement, so neither the outer toolbar nor the search bar clips
    controls or forces the reader wider than the space assigned by Qt.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self._items = []
        self._stretches = set()
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(5)

    def addWidget(self, widget, stretch=0):
        super().addWidget(widget)
        if stretch:
            self._stretches.add(widget)

    def addItem(self, item):
        self._items.append(item)
        self.invalidate()

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < self.count() else None

    def takeAt(self, index):
        if 0 <= index < self.count():
            item = self._items.pop(index)
            self._stretches.discard(item.widget())
            self.invalidate()
            return item

    def expandingDirections(self):
        return Qt.Orientation.Horizontal

    def hasHeightForWidth(self):
        return True

    @staticmethod
    def _width(item):
        return max(item.minimumSize().width(), item.sizeHint().width())

    def minimumSize(self):
        return QSize(max((self._width(i) for i in self._items), default=0),
                     max((i.minimumSize().height() for i in self._items), default=0))

    def sizeHint(self):
        width = sum(self._width(i) for i in self._items) + self.spacing() * max(0, self.count() - 1)
        return QSize(width, self.heightForWidth(width))

    def _placements(self, width):
        gap = self.spacing()
        rows = []
        row = []
        used = 0
        for item in self._items:
            w = self._width(item)
            if row and used + gap + w > width:
                rows.append(row)
                row, used = [], 0
            used += (gap if row else 0) + w
            row.append((item, w))
        if row:
            rows.append(row)
        # When four controls need two rows, prefer two balanced pairs if they fit.
        if len(rows) == 2 and len(self._items) == 4:
            pairs = [[(i, self._width(i)) for i in self._items[j:j+2]] for j in (0, 2)]
            if all(sum(w for _, w in pair) + gap <= width for pair in pairs):
                rows = pairs
        y = 0
        placements = []
        for row in rows:
            extra = max(0, width - sum(w for _, w in row) - gap * (len(row) - 1))
            stretch = next((i for i, _ in row if i.widget() in self._stretches), None)
            sizes = [(i, w + extra if i is stretch else w) for i, w in row]
            heights = [AdaptiveRow._height(i, w) for i, w in sizes]
            h = max(heights)
            x = 0
            for (item, w), ih in zip(sizes, heights):
                placements.append((item, QRect(x, y + (h - ih) // 2, w, ih)))
                x += w + gap
            y += h + gap
        return placements

    def heightForWidth(self, width):
        return max((rect.bottom() + 1 for _, rect in self._placements(width)), default=0)

    def minimumHeightForWidth(self, width):
        return self.heightForWidth(width)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        for item, geometry in self._placements(rect.width()):
            item.setGeometry(geometry.translated(rect.topLeft()))


def control_group():
    widget = QWidget()
    policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
    policy.setHeightForWidth(True)
    widget.setSizePolicy(policy)
    return widget, ControlFlow(widget)


class Matrix(QAbstractTableModel):
    def __init__(self, data, parent):
        super().__init__(parent)
        self.values = data

    def rowCount(self, parent=QModelIndex()):
        return len(self.values) - 1

    def columnCount(self, parent=QModelIndex()):
        return len(self.values[0])

    def data(self, index, role):
        if index.isValid() and role == Qt.ItemDataRole.DisplayRole:
            return self.values[index.row() + 1][index.column()]

    def headerData(self, i, axis, role):
        if role == Qt.ItemDataRole.DisplayRole:
            return (
                self.values[0][i] if axis == Qt.Orientation.Horizontal else str(i + 1)
            )


class Grid(QTableView):
    def __init__(self, data, size, match):
        super().__init__()
        self.setModel(Matrix(data, self))
        self.setWordWrap(True)
        self.setAlternatingRowColors(True)
        self.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.setStyleSheet(
            f"QTableView{{background:#fffefa;alternate-background-color:#F5F2E9;gridline-color:#dad7cb;font-size:{size}px;selection-background-color:#D5A35B;selection-color:#142D40}} QHeaderView::section{{background:#142D40;color:white;font-size:{size}px;padding:7px}}"
        )
        self.setHorizontalScrollMode(self.ScrollMode.ScrollPerPixel)
        self.setVerticalScrollMode(self.ScrollMode.ScrollPerPixel)
        self.verticalHeader().hide()
        self.verticalHeader().setResizeContentsPrecision(-1)
        self.ensurePolished()
        h = self.horizontalHeader()
        h.setMinimumSectionSize(115)
        h.setStretchLastSection(True)
        for i, val in enumerate(data[0]):
            self.setColumnWidth(
                i,
                max(
                    11 * size,
                    self.fontMetrics()
                    .boundingRect(0, 0, 100000, 100000, 0, val)
                    .width()
                    + 45,
                ),
            )
        h.setMinimumHeight(
            (max(x.count("\n") for x in data[0]) + 1) * self.fontMetrics().lineSpacing()
            + 23
        )
        self.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        # The table viewport, not its columns, participates in the outer layout.
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(0)
        self.setFixedHeight(min(360, 75 + len(data) * (size * 2 + 8)))
        self.setAccessibleName("Tabla académica")
        if match:
            r, c = match.cell
            if r:
                self.setCurrentIndex(self.model().index(r - 1, c))
                QTimer.singleShot(0, self, lambda: self.scrollTo(self.currentIndex()))
            else:
                h.setStyleSheet(
                    "QHeaderView::section{color:white;background:#386D59;padding:7px}"
                )
                QTimer.singleShot(
                    0,
                    self,
                    lambda: self.horizontalScrollBar().setValue(
                        self.horizontalHeader().sectionPosition(c)
                    ),
                )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.model() and self.model().rowCount() < 20:
            self.resizeRowsToContents()


class Illustration(QPushButton):
    def __init__(self, lib, e):
        super().__init__()
        self.pic = QPixmap()
        if not self.pic.loadFromData(lib.blob(e)):
            raise ValueError("Imagen no compatible")
        self.setAccessibleName(e["data"].get("description", e["title"]))
        self.setToolTip("Ampliar imagen")
        self.setStyleSheet(
            "QPushButton{background:#F5F2E9;border:0;padding:0} QPushButton:focus{border:2px solid #D5A35B}"
        )
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(min(290, self.pic.height() + 8))
        self.clicked.connect(self.zoom)

    def paintEvent(self, event):
        super().paintEvent(event)
        from PySide6.QtGui import QPainter

        p = QPainter(self)
        image = self.pic.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        p.drawPixmap(
            (self.width() - image.width()) // 2,
            (self.height() - image.height()) // 2,
            image,
        )
        p.end()

    def zoom(self):
        d = QDialog(self)
        d.setWindowTitle(self.accessibleName())
        v = QVBoxLayout(d)
        s = QScrollArea()
        lab = text("")
        lab.setPixmap(self.pic)
        lab.adjustSize()
        s.setWidget(lab)
        v.addWidget(s)
        d.resize(800, 550)
        d.exec()


BIBLIOGRAPHY = "@bibliography"  # UI-only value; impossible as an RC1 identifier.


class IndexDelegate(QStyledItemDelegate):
    """Wrap index titles at the actual viewport width, including indentation."""
    def sizeHint(self, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        tree = self.parent()
        depth = 1
        parent = index.parent()
        while parent.isValid():
            depth += 1
            parent = parent.parent()
        width = max(30, tree.viewport().width() - depth * tree.indentation() - 13)
        flags = Qt.TextFlag.TextWordWrap | Qt.TextFlag.TextWrapAnywhere
        height = opt.fontMetrics.boundingRect(0, 0, width, 100000, int(flags), opt.text).height()
        return QSize(width, max(super().sizeHint(option, index).height(), height + 12))


class ReadingIndex(QTreeWidget):
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.scheduleDelayedItemsLayout()


class Reader(QWidget):
    def __init__(self, lib, lesson, parent=None, go=None, position=None):
        super().__init__(parent)
        self.lib = lib
        self.lesson = lesson
        self.go = go
        self.position = position
        self.back = []
        self.hits = []
        self.active = None
        self.target = lesson["id"]
        self.section = None
        self.showing_bibliography = False
        self.sections = lib.sub(lesson, "section")
        self.pref = preference(lib.db, "prefs." + lib.scope, {})
        self.size = (
            max(13, min(32, self.pref["size"]))
            if type(self.pref.get("size")) is int
            else 17
        )
        self.setObjectName("reader")
        self.setStyleSheet(
            """QWidget#reader{background:#FFFEFA} QWidget#reader QPushButton{padding:5px 8px;font-size:13px}
    QWidget#reader QPushButton#secondary:checked{background:#DDE7E6;color:#142D40;border:1px solid #386D59}
    QWidget#reader QTreeWidget::item{padding:6px 1px} QWidget#reader QLineEdit{padding:5px}
    QWidget#reader QScrollArea, QWidget#paper{background:#FFFEFA}"""
        )
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 7, 8, 6)
        v.setSpacing(6)
        self.nav_group, bar = control_group()
        self.tools_group, tools = control_group()
        self.toolbar = AdaptiveRow(self.nav_group, self.tools_group, wide_floor=570)
        v.addLayout(self.toolbar)
        self.toggle = btn("Índice", self.toggle_tree)
        self.toggle.setCheckable(True)
        bar.addWidget(self.toggle)
        self.prev = btn("‹", lambda: self.step(-1))
        self.nxt = btn("›", lambda: self.step(1))
        for b, label in [
            (self.prev, "Apartado anterior"),
            (self.nxt, "Apartado siguiente"),
        ]:
            b.setAccessibleName(label)
            b.setToolTip(label)
            bar.addWidget(b)
        self.where = text("", "subtitle")
        self.where.setWordWrap(False)
        bar.addWidget(self.where, 1)
        settings = self.settings_button = btn("Aa", lambda: None)
        settings.setAccessibleName("Preferencias de lectura")
        tools.addWidget(settings)
        menu = QMenu(settings)
        settings.setMenu(menu)
        for name, n in [
            ("Aumentar texto", 2),
            ("Reducir texto", -2),
            ("Tamaño original", 0),
        ]:
            menu.addAction(name, lambda checked=False, n=n: self.font_change(n))
        menu.addSeparator()
        for title, key in [
            ("Mostrar traducciones", "translations"),
            ("Mostrar transcripciones", "transcription"),
        ]:
            a = menu.addAction(title)
            a.setCheckable(True)
            a.setChecked(self.pref.get(key, True))
            a.toggled.connect(lambda on, k=key: self.setting(k, on))
        self.star = btn("☆", self.mark)
        self.star.setAccessibleName("Marcador del apartado")
        tools.addWidget(self.star)
        self.notes_button = btn("Apuntes", self.records)
        self.word_button = btn("Word", lambda: Export(self).exec(), True)
        tools.addWidget(self.notes_button)
        tools.addWidget(self.word_button)
        self.query_group, find = control_group()
        self.results_group, results = control_group()
        self.searchbar = AdaptiveRow(self.query_group, self.results_group)
        v.addLayout(self.searchbar)
        self.query = QLineEdit()
        self.query.setAccessibleName("Buscar en la teoría")
        self.query.setPlaceholderText("Buscar en la teoría…")
        self.query.setClearButtonEnabled(True)
        self.query.setMinimumWidth(128)
        find.addWidget(self.query, 1)
        self.exact = btn("Exacta", self.find)
        self.exact.setCheckable(True)
        self.exact.setToolTip(
            "Desactivada: ignora mayúsculas y acento agudo. Е y Ё se distinguen."
        )
        results.addWidget(self.exact)
        self.counter = text("")
        self.counter.setWordWrap(False)
        self.counter.setAccessibleName("Contador de coincidencias")
        results.addWidget(self.counter)
        self.hit_buttons = []
        for t, n in [("↑", -1), ("↓", 1)]:
            b = btn(t, lambda checked=False, n=n: self.hit(n))
            b.setAccessibleName(
                "Coincidencia anterior" if n < 0 else "Coincidencia siguiente"
            )
            self.hit_buttons.append(b)
            results.addWidget(b)
        self.snippet = text("", "subtitle")
        self.snippet.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.snippet.hide()
        v.addWidget(self.snippet)
        self.delay = QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.find)
        self.query.textChanged.connect(self.schedule)
        self.query.returnPressed.connect(self.enter)
        QShortcut(QKeySequence.StandardKey.Find, self, activated=self.query.setFocus)
        self.split = QSplitter()
        v.addWidget(self.split, 1)
        self.tree = ReadingIndex()
        self.tree.setWordWrap(True)
        self.tree.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.tree.setIndentation(13)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tree.setItemDelegate(IndexDelegate(self.tree))
        self.tree.setHeaderLabel("En esta lección")
        self.tree.setMinimumWidth(118)
        self.tree.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self.tree.setAccessibleName("Índice de la lección")
        self.split.addWidget(self.tree)
        self.items = {}

        def item(e, parent):
            title = e["data"]["text"] if e["kind"] == "block" else e["title"]
            obj = QTreeWidgetItem(parent, [title])
            obj.setToolTip(0, "<qt>" + escape(title) + "</qt>")
            obj.setData(0, 256, e["id"])
            self.items[e["id"]] = obj
            return obj

        top = item(lesson, self.tree)
        top.setText(0, "Ficha y objetivos")
        for s in self.sections:
            branch = item(s, self.tree)
            for b in lib.sub(s, "block"):
                if b["data"]["type"] == "heading":
                    item(b, branch)
        self.bibliography_item = QTreeWidgetItem(self.tree, ["Bibliografía"])
        self.bibliography_item.setData(0, 256, BIBLIOGRAPHY)
        self.bibliography_item.setToolTip(0, "Fuentes y referencias de esta lección")
        self.tree.expandAll()
        self.tree.currentItemChanged.connect(
            lambda x, _: self.open(x.data(0, 256)) if x else None
        )
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setMinimumWidth(235)
        self.split.addWidget(self.area)
        self.split.setStretchFactor(1, 1)
        self.split.setSizes([205, 600])
        self.tree.setVisible(
            self.pref.get("index", not parent or parent.width() >= 900)
        )
        # Only the explicit Índice control hides the tree. Dragging cannot
        # collapse it behind that preference or squeeze the reading pane.
        self.split.setChildrenCollapsible(False)
        self.split.setCollapsible(1, False)
        self.toggle.setChecked(not self.tree.isHidden())
        self.open(self.target)

    def toPlainText(self):
        return "\n".join(self.strings)

    def toggle_tree(self):
        self.tree.setVisible(self.tree.isHidden())
        self.pref["index"] = not self.tree.isHidden()
        self.toggle.setChecked(self.pref["index"])
        remember(self.lib.db, "prefs." + self.lib.scope, self.pref)

    def setting(self, key, value):
        self.pref[key] = value
        remember(self.lib.db, "prefs." + self.lib.scope, self.pref)
        self.find()

    def font_change(self, n):
        self.size = max(13, min(32, self.size + n)) if n else 17
        self.setting("size", self.size)

    def schedule(self):
        self.hits = []
        self.delay.start(280)

    def enter(self):
        if self.delay.isActive():
            self.find()
        else:
            self.hit(1)

    def flags(self):
        return self.pref.get("translations", True), self.pref.get("transcription", True)

    def find(self):
        self.delay.stop()
        q = self.query.text().strip()
        self.hits = search(
            self.lib, self.lesson, q, not self.exact.isChecked(), *self.flags()
        )
        self.num = -1
        self.counter.setText("0" if q else "")
        self.snippet.hide()
        if self.hits:
            self.hit(1)
        elif self.showing_bibliography and not q:
            self.show_bibliography()
        else:
            self.open(self.target)

    def hit(self, n):
        if not self.hits:
            return
        self.num = (self.num + n) % len(self.hits)
        hit = self.hits[self.num]
        self.counter.setText(f"{self.num+1} / {len(self.hits)}")
        self.open(hit.target, hit)
        self.snippet.setText(
            (self.lib.rows[self.section]["title"] if self.section else "Ficha")
            + "  ·  …"
            + hit.snippet
            + "…"
        )
        self.snippet.show()

    def step(self, n):
        if self.showing_bibliography:
            if n < 0:
                self.open(self.target)
            return
        ids = [self.lesson["id"]] + [s["id"] for s in self.sections]
        i = ids.index(self.section or ids[0]) + n
        if 0 <= i < len(ids):
            self.open(ids[i])

    def follow(self, e):
        lesson = next((x for x in self.lib.path(e) if x["kind"] == "lesson"), None)
        if lesson == self.lesson:
            self.open(e["id"], history=True)
        elif self.go and lesson:
            self.go(lesson["id"], e["id"])
        else:
            QMessageBox.information(self, "Referencia", "Destino fuera de esta vista.")

    def mark(self):
        if self.showing_bibliography:
            return
        target = self.section or self.target
        if self.marked:
            self.lib.change(self.marked)
        else:
            self.lib.add(self.lesson["id"], target)
        self.refresh_mark()

    def refresh_mark(self):
        t = self.section or self.target
        self.marked = next(
            (
                r
                for r in self.lib.records(self.lesson["id"])
                if r["target"] == t and r["note"] is None and not self.lib.status(r)
            ),
            None,
        )
        self.star.setText("★" if self.marked else "☆")
        self.star.setToolTip("Retirar marcador" if self.marked else "Marcar apartado")

    def records(self):
        Records(self).exec()
        self.refresh_mark()

    def note(self, key):
        Note(self, self.lib, self.lesson["id"], key).exec()

    def show_bibliography(self):
        self.showing_bibliography = True
        self.section = None
        self.active = None
        self.delay.stop()
        self.query.blockSignals(True)
        self.query.clear()
        self.query.blockSignals(False)
        self.hits = []
        self.counter.clear()
        self.snippet.hide()
        self.prev.setEnabled(True)
        self.nxt.setEnabled(False)
        self.star.setEnabled(False)
        self.where.setText("Bibliografía")
        self.where.setToolTip("Fuentes de esta lección")
        self.tree.blockSignals(True)
        self.tree.setCurrentItem(self.bibliography_item)
        self.tree.blockSignals(False)
        self.strings = ["Bibliografía"]
        paper = QWidget()
        paper.setObjectName("paper")
        self.paper = paper
        layout = QVBoxLayout(paper)
        layout.setContentsMargins(15, 12, 15, 16)
        layout.setSpacing(12)

        def label(value, size, color="#142D40", bold=False):
            lab = text(value)
            lab.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            lab.setStyleSheet(f"font-size:{size}px;color:{color};" + ("font-weight:700;" if bold else ""))
            layout.addWidget(lab)
            self.strings.append(value)
            return lab

        label("Bibliografía", self.size + 9, bold=True)
        self.strings = ["Bibliografía"]
        sources = bibliography(self.lib, [self.lesson])
        label(f"{len(sources)} fuentes registradas" if sources else "No hay fuentes registradas.",
              max(13, self.size - 2), "#49616E")
        for entry in sources:
            heading = label(entry.title, self.size + 1, "#386D59", True)
            heading.setObjectName("bibliographyEntry")
            for line in entry.details:
                label(line, self.size)
            for n, url in enumerate(entry.links, 1):
                lab = text("")
                lab.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
                lab.setTextFormat(Qt.TextFormat.RichText)
                lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
                lab.setOpenExternalLinks(True)
                lab.setText('<a style="color:#275F78" href="' + escape(url, quote=True) +
                            '">Consultar fuente ' + str(n) + ' · ' + escape(urlsplit(url).hostname or "web") + '</a>')
                lab.setToolTip("<qt>" + escape(url) + "</qt>")
                lab.setAccessibleName("Consultar fuente: " + url)
                layout.addWidget(lab)
                self.strings.append(url)
            if entry.contexts:
                label("Utilizada en: " + " · ".join(entry.contexts), max(12, self.size - 3), "#49616E")
            rule = QFrame()
            rule.setFrameShape(QFrame.Shape.HLine)
            rule.setStyleSheet("color:#DAD7CB")
            layout.addWidget(rule)
        layout.addStretch()
        self.area.setWidget(paper)
        self.area.verticalScrollBar().setValue(0)
        # Keep the last academic position and personal records unchanged.

    def open(self, key, hit=None, history=False):
        if key == BIBLIOGRAPHY:
            self.show_bibliography()
            return
        e = self.lib.rows.get(key)
        if (
            not e
            or e["kind"] not in ("lesson", "section", "block")
            or self.lesson not in self.lib.path(e)
        ):
            return
        if not hit:
            self.snippet.hide()
        if history and self.target != key:
            self.back.append(self.target)
        self.showing_bibliography = False
        self.star.setEnabled(True)
        self.target = key
        self.section = (
            e["parent"]
            if e["kind"] == "block"
            else key if e["kind"] == "section" else None
        )
        root = self.lib.rows[self.section] if self.section else self.lesson
        i = self.sections.index(root) + 1 if self.section else 0
        self.prev.setEnabled(i > 0)
        self.nxt.setEnabled(i < len(self.sections))
        self.where.setText(f"{i} / {len(self.sections)}" if i else "Ficha")
        self.where.setToolTip("<qt>" + escape(root["title"]) + "</qt>")
        self.tree.blockSignals(True)
        self.tree.setCurrentItem(self.items.get(key, self.items[root["id"]]))
        self.tree.blockSignals(False)
        self.refresh_mark()
        self.strings = []
        self.active = None
        paper = QWidget()
        paper.setObjectName("paper")
        self.paper = paper
        layout = QVBoxLayout(paper)
        layout.setContentsMargins(17, 12, 17, 18)
        layout.setSpacing(14)
        blocks = study_blocks(self.lib, root) if i else []
        # Existing records/links to a mirrored objective block remain navigable.
        if i and e["kind"] == "block" and mirrors_objectives(self.lib, e):
            blocks = [b for b in self.lib.sub(root, "block") if b in blocks or b == e]
        self.pending = iter([root, *blocks])
        self.layout_body = layout
        layout.addStretch()
        self.area.setWidget(paper)
        self.area.verticalScrollBar().setValue(0)
        if self.position:
            self.position(key)
        self.fill(paper, hit)

    def fill(self, paper, hit):
        if paper is not self.paper:
            return
        for _ in range(12):
            e = next(self.pending, None)
            if not e:
                return
            frame = QFrame()
            v = QVBoxLayout(frame)
            v.setSpacing(6)
            t = e["data"].get("type") if e["kind"] == "block" else None
            accents = {
                "rule": ("#386D59", "#F0F5F1"),
                "warning": ("#A33D32", "#FAF0EA"),
                "exception": ("#A33D32", "#FAF0EA"),
                "note": ("#668895", "#F0F4F4"),
                "example": ("#D5A35B", "#F9F4E9"),
                "summary": ("#386D59", "#F0F5F1"),
            }
            if t in accents:
                color, bg = accents[t]
                frame.setObjectName("fragment")
                frame.setStyleSheet(f"QFrame#fragment{{background:{bg};border-left:3px solid {color};border-radius:4px}}")
                v.setContentsMargins(12, 9, 12, 10)
            else:
                v.setContentsMargins(1, 3, 1, 5)
            note_button = btn("+ Apunte", lambda checked=False, k=e["id"]: self.note(k))
            note_button.setAccessibleName("Añadir apunte: " + e["title"])
            note_button.setToolTip("Añadir apunte personal")
            if mirrors_objectives(self.lib, e):
                v.addWidget(note_button, 0, Qt.AlignmentFlag.AlignRight)
            objective_heading = False
            target = frame
            for idx, (style, val) in enumerate(content(self.lib, e, *self.flags())):
                match = (
                    hit if hit and e["id"] == hit.target and hit.field == idx else None
                )
                if style == "table":
                    w = Grid(val, self.size, match)
                elif style == "link":
                    w = btn(
                        "↗  " + val["title"],
                        lambda checked=False, x=val: self.follow(x),
                    )
                    w.setToolTip("<qt>" + escape(val["title"]) + "</qt>")
                    w.setSizePolicy(
                        QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed
                    )
                else:
                    credit = None
                    if style == "resource":
                        resource = val
                        d = resource["data"]
                        if d["mime"] != "audio/wav":
                            try:
                                v.addWidget(Illustration(self.lib, resource))
                            except Exception:
                                v.addWidget(text("Imagen no disponible o dañada", "eyebrow"))
                        val = resource_caption(e, resource)
                        if d["mime"] == "audio/wav":
                            val += " · Audio WAV · sin reproducción"
                        credit = resource_credit(resource)
                    if e["kind"] == "lesson" and style == "item" and not objective_heading:
                        head = text("Objetivos de aprendizaje")
                        head.setStyleSheet(f"font-size:{self.size + 1}px;font-weight:700;color:#386D59")
                        head.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
                        v.addWidget(head)
                        self.strings.append("Objetivos de aprendizaje")
                        objective_heading = True
                    self.strings.append(val)
                    prefix = "•   " if style == "item" else ""
                    bump = dict(title=7 if t is None else 2, heading=3, stress=5,
                                ru=4, phon=-1, resource=-1, **{"class": -2}).get(style, 0)
                    size = max(12, self.size + bump)
                    color = {
                        "class": "#A33D32", "stress": "#386D59", "resource": "#49616E",
                        "phon": "#49616E", "missing": "#A33D32",
                    }.get(style, accents.get(t, ("#142D40", ""))[0] if style == "title" else "#142D40")
                    css = f"font-size:{size}px;color:{color};" + (
                        "font-weight:700;" if style in ("title", "stress", "ru", "class", "heading") else ""
                    )
                    if len(val) > 1600:
                        w = QTextEdit()
                        w.setReadOnly(True)
                        w.setAcceptRichText(False)
                        w.setPlainText(prefix + val)
                        w.setFixedHeight(320)
                        if match:
                            cur = w.textCursor()
                            a = (
                                len((prefix + val[: match.start]).encode("utf-16-le"))
                                // 2
                            )
                            cur.setPosition(a)
                            cur.setPosition(
                                a
                                + len(val[match.start : match.end].encode("utf-16-le"))
                                // 2,
                                QTextCursor.MoveMode.KeepAnchor,
                            )
                            w.setTextCursor(cur)
                            w.ensureCursorVisible()
                    else:
                        w = text(prefix + val)
                        w.setTextInteractionFlags(
                            Qt.TextInteractionFlag.TextSelectableByMouse
                            | Qt.TextInteractionFlag.TextSelectableByKeyboard
                        )
                        w.setSizePolicy(
                            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
                        )
                        if match:
                            a, b = match.start, match.end
                            w.setTextFormat(Qt.TextFormat.RichText)
                            w.setText(
                                (
                                    escape(prefix + val[:a])
                                    + '<span style="background-color:#F3CE84">'
                                    + escape(val[a:b])
                                    + "</span>"
                                    + escape(val[b:])
                                ).replace("\n", "<br>")
                            )
                    w.setStyleSheet(css)
                if style == "title":
                    v.addLayout(AdaptiveRow(w, note_button))
                else:
                    v.addWidget(w)
                if style == "resource" and credit:
                    w.setToolTip("<qt>" + escape("Crédito y licencia: " + credit) + "</qt>")
                if match:
                    target = w
            if e["kind"] == "lesson":
                if self.sections:
                    v.addWidget(btn("Empezar lectura   →", lambda: self.step(1), True),
                                0, Qt.AlignmentFlag.AlignLeft)
                if not any(self.lib.sub(sec, "block") for sec in self.sections):
                    msg = "Todavía no hay teoría publicada para esta lección."
                    v.addWidget(text(msg))
                    self.strings.append(msg)
            elif e["kind"] == "section" and not study_blocks(self.lib, e):
                if self.lib.sub(e, "block"):
                    v.addWidget(btn("Consultar objetivos de la lección", lambda: self.open(self.lesson["id"])),
                                0, Qt.AlignmentFlag.AlignLeft)
                else:
                    v.addWidget(text("Apartado sin bloques disponibles."))
            self.layout_body.insertWidget(self.layout_body.count() - 1, frame)
            if e["id"] == self.target and (self.section or hit):
                self.active = target

                def focus(w=target):
                    if self.paper is paper and w is self.active:
                        self.area.verticalScrollBar().setValue(
                            max(0, w.mapTo(paper, w.rect().topLeft()).y() - 8)
                        )

                QTimer.singleShot(0, self, focus)
        QTimer.singleShot(0, self, lambda: self.fill(paper, hit))
