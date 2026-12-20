from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QMessageBox,
    QPlainTextEdit,
    QListWidget,
    QListWidgetItem,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QSplitter,
    QScrollArea,
)
from .word import CATEGORIES, groups, save


def text(s, name=""):
    w = QLabel()
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setText(s)
    w.setObjectName(name)
    w.setWordWrap(True)
    return w


def btn(title, action, primary=False):
    w = QPushButton(title)
    w.setAutoDefault(False)
    w.clicked.connect(action)
    if not primary:
        w.setObjectName("secondary")
    return w


def confirm(parent, title, message):
    m = QMessageBox(parent)
    m.setWindowTitle(title)
    m.setTextFormat(Qt.TextFormat.PlainText)
    m.setText(message)
    m.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    m.button(QMessageBox.StandardButton.Yes).setText("Sí")
    m.setDefaultButton(QMessageBox.StandardButton.No)
    return m.exec() == QMessageBox.StandardButton.Yes


class Note(QDialog):
    def __init__(self, parent, lib, lid, target, record=None):
        super().__init__(parent)
        self.setWindowTitle("Apunte personal")
        self.resize(570, 380)
        v = QVBoxLayout(self)
        v.addWidget(text("EDITANDO  /  APUNTE PERSONAL", "eyebrow"))
        v.addWidget(text((record or lib.rows[target])["title"], "subtitle"))
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("Escribe en español o en ruso…")
        self.editor.setPlainText(record["note"] if record else "")
        v.addWidget(self.editor)
        v.addWidget(text("Solo en tu perfil local y sus copias de seguridad."))
        row = QHBoxLayout()
        v.addLayout(row)
        row.addStretch()
        row.addWidget(btn("Cancelar", self.reject))

        def commit():
            val = self.editor.toPlainText()
            if not val.strip():
                return
            try:
                if record:
                    lib.change(record, val)
                else:
                    lib.add(lid, target, val)
            except Exception as exc:
                QMessageBox.warning(self, "Apunte", str(exc))
                return
            self.accept()

        b = btn("Guardar apunte", commit, True)
        row.addWidget(b)
        self.editor.textChanged.connect(
            lambda: b.setEnabled(bool(self.editor.toPlainText().strip()))
        )
        b.setEnabled(bool(self.editor.toPlainText().strip()))

    def reject(self):
        if not self.editor.document().isModified() or confirm(
            self, "Cambios sin guardar", "¿Descartar los cambios de este apunte?"
        ):
            super().reject()


class Records(QDialog):
    def __init__(self, reader):
        super().__init__(reader)
        self.reader = reader
        self.lib = reader.lib
        self.setWindowTitle("Mi cuaderno")
        self.resize(710, 440)
        v = QVBoxLayout(self)
        v.addWidget(text("Marcadores y apuntes", "title"))
        self.items = QListWidget()
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        split = QSplitter()
        split.addWidget(self.items)
        split.addWidget(self.preview)
        v.addWidget(split)
        row = QHBoxLayout()
        v.addLayout(row)
        self.go = btn("Ir al texto", self.jump, True)
        self.edit = btn("Editar apunte", self.modify)
        self.remove = btn("Eliminar", self.delete)
        for w in [self.go, self.edit, self.remove, btn("Cerrar", self.reject)]:
            row.addWidget(w)
        self.items.currentRowChanged.connect(self.show_record)
        self.reload()

    def reload(self):
        self.items.clear()
        self.rows = self.lib.records(self.reader.lesson["id"])
        for r in self.rows:
            self.items.addItem(
                ("★  " if r["note"] is None else "✎  ")
                + r["title"]
                + " · r"
                + str(r["revision"])
            )
        self.items.setCurrentRow(0)
        self.show_record(self.items.currentRow())

    def show_record(self, i):
        self.current = r = self.rows[i] if i >= 0 else None
        self.go.setEnabled(bool(r and self.lib.status(r) != "Destino no disponible"))
        self.remove.setEnabled(bool(r))
        self.edit.setEnabled(bool(r and r["note"] is not None))
        self.preview.setPlainText(
            "\n\n".join(
                filter(
                    None,
                    [
                        r["title"],
                        r["created"] + " UTC",
                        self.lib.status(r),
                        r["note"] or "Marcador personal",
                    ],
                )
            )
            if r
            else "Guarda un marcador o escribe un apunte para verlo aquí."
        )

    def jump(self):
        self.accept()
        self.reader.open(self.current["target"], history=True)

    def modify(self):
        r = self.current
        if Note(self, self.lib, r["lesson"], r["target"], r).exec():
            self.reload()

    def delete(self):
        if confirm(self, "Eliminar", "¿Eliminar este elemento personal?"):
            self.lib.change(self.current)
            self.reload()


class Export(QDialog):
    def __init__(self, reader):
        super().__init__(reader)
        self.lib = reader.lib
        self.reader = reader
        self.setWindowTitle("Exportar a Word")
        self.resize(680, 485)
        layout = QVBoxLayout(self)
        layout.addWidget(text("Exportar a Word", "title"))
        self.scope = QComboBox()
        for name in (
            "Apartado actual",
            "Lección completa",
            "Selección de lecciones",
            "Módulo",
            "Nivel",
            "Currículo",
        ):
            self.scope.addItem(name)
        self.scope.model().item(0).setEnabled(bool(reader.section))
        self.scope.setCurrentIndex(1)
        layout.addWidget(self.scope)
        self.options = QListWidget()
        self.options.setMinimumHeight(78)
        layout.addWidget(self.options)
        for l in self.lib.lessons:
            item = QListWidgetItem(
                "  /  ".join(p["title"] for p in self.lib.path(l)[1:]), self.options
            )
            item.setCheckState(
                Qt.CheckState.Checked if l == reader.lesson else Qt.CheckState.Unchecked
            )
        grid = QGridLayout()
        layout.addLayout(grid)
        self.checks = {}
        for i, k in enumerate(CATEGORIES):
            w = QCheckBox(k)
            w.setChecked(i == 0)
            self.checks[k] = w
            grid.addWidget(w, i // 2, i % 2)
        self.combined = QCheckBox("Integrar todo lo seleccionado en un único documento")
        layout.addWidget(self.combined)
        layout.addWidget(
            text(
                "Las soluciones, los apuntes y la bibliografía solo se incluyen al marcarlos. La bibliografía integrada se añade al final. La teoría contiene también las traducciones y transcripciones ocultas en pantalla.",
                "subtitle",
            )
        )
        self.summary = QPlainTextEdit()
        self.summary.setReadOnly(True)
        self.summary.setMinimumHeight(105)
        layout.addWidget(self.summary, 1)
        row = QHBoxLayout()
        layout.addLayout(row)
        row.addStretch()
        row.addWidget(btn("Cancelar", self.reject))
        self.next = btn("Elegir destino…", self.choose, True)
        row.addWidget(self.next)
        self.scope.currentIndexChanged.connect(self.update_plan)
        self.options.itemChanged.connect(self.update_plan)
        for w in [*self.checks.values(), self.combined]:
            w.toggled.connect(self.update_plan)
        self.update_plan()

    def update_plan(self, *_):
        i = self.scope.currentIndex()
        self.options.setVisible(i == 2)
        self.section = self.reader.section if i == 0 else None
        anchor = (
            self.lib.path(self.reader.lesson)[5 - i] if i >= 3 else self.reader.lesson
        )
        selected = [
            l
            for j, l in enumerate(self.lib.lessons)
            if (
                self.options.item(j).checkState() == Qt.CheckState.Checked
                if i == 2
                else anchor in self.lib.path(l)
            )
        ]
        self.ids = [e["id"] for e in selected]
        self.cats = []
        lines = [f"Lecciones seleccionadas · {len(selected)}   /   DOCX editable"]
        for k, w in self.checks.items():
            if not w.isChecked():
                continue
            materials = [groups(self.lib, l, k, self.section) for l in selected]
            n = sum(bool(g) for g in materials)
            if k in CATEGORIES[1:5]:
                kind = "exercise" if k in CATEGORIES[1:3] else "test"
                omitted = sum(
                    len(self.lib.sub(l, kind)) - len(g)
                    for l, g in zip(selected, materials)
                )
                if omitted:
                    lines.append(
                        f"{k} · {omitted} elementos fuera de alcance o sin soporte"
                    )
            lines.append(
                f"{k} · disponible en {n} de {len(selected)}"
                + (" — faltan materiales compatibles" if n < len(selected) else "")
            )
            if n:
                self.cats.append(k)
        lines.append(
            "Práctica estática solo para respuesta escrita y opción única sin estímulos externos. Tests completos con revisiones vigentes. Sin exámenes ni reproducción WAV."
        )
        self.summary.setPlainText("\n".join(lines))
        self.next.setEnabled(bool(self.cats))

    def choose(self):
        dest = QFileDialog.getExistingDirectory(self, "Carpeta de destino")
        if not dest:
            return
        jobs = {
            Path(dest) / ("Sputnik - " + name + ".docx"): cats
            for name, cats in (
                [("Integrado", self.cats)]
                if self.combined.isChecked()
                else [(k, [k]) for k in self.cats]
            )
        }
        old = [p for p in jobs if p.exists()]
        if not confirm(
            self,
            "Confirmar exportación",
            self.summary.toPlainText()
            + "\n\n"
            + dest
            + "\n"
            + "\n".join(p.name + (" · SOBRESCRIBIR" if p in old else "") for p in jobs)
            + "\n¿Generar documentos?",
        ):
            return
        try:
            save(self.lib, self.ids, jobs, self.section, old)
        except Exception as e:
            QMessageBox.warning(self, "No se pudo completar la exportación", str(e))
            return
        QMessageBox.information(self, "Word", "Documentos creados: " + str(len(jobs)))
        self.accept()
