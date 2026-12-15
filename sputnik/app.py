"""Campus Qt; no scoring, importing or simulated academic progress."""
import sys, json
from html import escape
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QIcon, QFont, QDesktopServices, QPixmap
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QLabel,QPushButton,QStackedWidget,QTreeWidget,QTreeWidgetItem,QTabWidget,QTextBrowser,QFrame,QScrollArea,QMessageBox,QSplitter,QFileDialog,QSizePolicy)
from . import VERSION
from .storage import Store
from .paths import BASE
from .package import validate_package, PackageError

CURRICULUM_PENDING='Pendiente de incorporar el currículo académico de Sputnik.'

def display_provenance(value):
    # Preserve old persisted provenance; only modernize this obsolete UI message.
    return CURRICULUM_PENDING if value=='Nuevo currículo A1 pendiente de aprobación.' else value

STATUS={'available':'Disponible','partial':'Parcial','planned':'Planificado','pending':'Pendiente'}
STYLE='''
QMainWindow, QWidget#page {background:#F5F2E9;color:#142D40;}
QWidget {font-family:"Segoe UI";font-size:14px;color:#142D40;}
QFrame#sidebar {background:#142D40; border:0;}
QFrame#sidebar QLabel {color:#F5F2E9;}
QFrame#sidebar QLabel#gold {color:#D5A35B;font-size:12px;}
QLabel#title {font-family:Georgia;font-size:30px;font-weight:bold;}
QLabel#subtitle {color:#49616E;font-size:14px;}
QLabel#eyebrow {color:#A33D32;font-size:12px;font-weight:bold;}
QLabel#metric {font-size:30px;font-weight:bold;color:#386D59;}
QFrame#card {background:#FFFEFA;border:1px solid #DAD7CB;border-radius:10px;}
QPushButton {background:#142D40;color:white;border:1px solid #142D40;border-radius:6px;padding:10px 15px;font-weight:600;}
QPushButton:hover {background:#28485C;}
QPushButton:focus {border:2px solid #D5A35B;}
QPushButton:disabled {background:#D8D8D0;color:#52616B;border:1px solid #D8D8D0;}
QPushButton#nav {text-align:left;background:transparent;color:#F5F2E9;border:1px solid transparent;padding:12px;}
QPushButton#nav:checked {background:#29465A;border-left:3px solid #D5A35B;}
QPushButton#nav:hover {background:#29465A;}
QPushButton#nav:focus {border:1px solid #D5A35B;}
QTreeWidget {background:#FFFEFA;border:1px solid #DAD7CB;border-radius:6px;alternate-background-color:#F5F2E9;outline:0;}
QTreeWidget::item {padding:8px 3px;}
QTreeWidget::item:selected {background:#DDE7E6;color:#142D40;}
QHeaderView::section {background:#EAE6DA;padding:7px;border:0;font-weight:bold;}
QTabWidget::pane {border:1px solid #DAD7CB;background:#FFFEFA;}
QTabBar::tab {background:#E8E4D9;color:#142D40;padding:10px 12px;}
QTabBar::tab:selected {background:#A33D32;color:white;}
QTextBrowser {background:#FFFEFA;border:0;padding:16px;selection-background-color:#D5A35B;}
QScrollArea {border:0;background:#F5F2E9;}
QSplitter::handle {background:#DDD8CD;width:5px;}
'''

def label(text='',name=None):
    w=QLabel(text); w.setTextFormat(Qt.TextFormat.PlainText); w.setWordWrap(True)
    if name: w.setObjectName(name)
    return w

def brand_pixmap(name,width,height):
    # Render from the original raster at 2x for common Windows high-DPI scales.
    p=QPixmap(str(BASE/'assets'/name)).scaled(width*2,height*2,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
    p.setDevicePixelRatio(2.0)
    return p

def button(text, fn):
    b=QPushButton(text); b.clicked.connect(fn); return b

def card():
    f=QFrame(); f.setObjectName('card'); v=QVBoxLayout(f); v.setContentsMargins(18,16,18,16); v.setSpacing(8); return f,v

def page():
    w=QWidget(); w.setObjectName('page'); v=QVBoxLayout(w); v.setContentsMargins(26,24,26,24); v.setSpacing(15); return w,v

def scroll(widget):
    s=QScrollArea(); s.setWidgetResizable(True); s.setWidget(widget); return s

class Window(QMainWindow):
    def __init__(self, store):
        super().__init__(); self.store=store; self.setWindowTitle(VERSION); self.setWindowIcon(QIcon(str(BASE/'assets'/'sputnik.ico'))); self.resize(1240,800); self.setMinimumSize(780,520)
        self.setStyleSheet(STYLE)
        root=QWidget(); self.setCentralWidget(root); layout=QHBoxLayout(root); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        side=QFrame(); side.setObjectName('sidebar'); side.setFixedWidth(212); sv=QVBoxLayout(side); sv.setContentsMargins(18,22,18,18); sv.setSpacing(12)
        emblem=QLabel(); emblem.setObjectName('sidebarOfficialIcon'); emblem.setPixmap(brand_pixmap('sputnik-icon.png',112,112)); emblem.setAlignment(Qt.AlignmentFlag.AlignCenter); emblem.setAccessibleName('СПУТНИК'); sv.addWidget(emblem); tagline=label('ACADEMIA DE LENGUA RUSA','gold'); tagline.setAlignment(Qt.AlignmentFlag.AlignCenter); sv.addWidget(tagline); sv.addSpacing(12)
        self.nav=[]; self.stack=QStackedWidget()
        for i,t in enumerate(('Inicio  /  Главная','Mi curso  /  Мой курс','Área técnica','Configuración')):
            b=button(t,lambda checked=False,n=i:self.navigate(n)); b.setObjectName('nav'); b.setCheckable(True); self.nav.append(b); sv.addWidget(b)
        sv.addStretch(); sv.addWidget(label('BLOCK 01 · FIX02','gold')); sv.addWidget(label('Campus local · sin conexión','gold')); layout.addWidget(side); layout.addWidget(self.stack,1)
        self.build_home(); self.build_course(); self.build_technical(); self.build_settings(); self.navigate(0)

    def navigate(self,i):
        for n,b in enumerate(self.nav): b.setChecked(n==i)
        self.stack.setCurrentIndex(i)
        if i==0: self.refresh_home()

    def build_home(self):
        w,v=page(); hero=QHBoxLayout(); hero.setSpacing(22)
        self.home_logo=QLabel(); self.home_logo.setObjectName('homeOfficialLogo'); self.home_logo.setAccessibleName('СПУТНИК — Academia de Lengua Rusa'); self.home_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.home_logo.setPixmap(brand_pixmap('sputnik-logo.png',286,240)); hero.addWidget(self.home_logo,0,Qt.AlignmentFlag.AlignVCenter)
        welcome=QVBoxLayout(); welcome.setSpacing(8); welcome.addStretch(); welcome.addWidget(label('BIENVENIDO A TU ACADEMIA','eyebrow')); welcome.addWidget(label('Добро пожаловать','title')); welcome.addWidget(label('Твой спутник в изучении русского языка','subtitle')); welcome.addWidget(label('Tu compañero en el aprendizaje del ruso.','subtitle')); welcome.addStretch(); hero.addLayout(welcome,1); v.addLayout(hero)
        f,c=card(); c.addWidget(label('TU CURSO','eyebrow')); self.home_last=label(''); c.addWidget(self.home_last); self.resume=button('Explorar mi curso',self.continue_course); c.addWidget(self.resume,alignment=Qt.AlignmentFlag.AlignLeft); v.addWidget(f)
        self.metric_labels=[]; metrics=QHBoxLayout(); metrics.setSpacing(10)
        for title in ('Lecciones incorporadas al índice','Lecciones consultadas','Lecciones completadas'):
            f,c=card(); c.addWidget(label(title)); value=label('0','metric'); self.metric_labels.append(value); c.addWidget(value); metrics.addWidget(f,1)
        v.addLayout(metrics)
        f,c=card(); c.addWidget(label('ESTADO ACADÉMICO','eyebrow')); self.academic_status=label(''); c.addWidget(self.academic_status); c.addWidget(label('Las consultas del índice no son progreso académico ni equivalen a dominio del idioma. La práctica y las recomendaciones se habilitarán cuando existan contenidos y motores compatibles.')); v.addWidget(f)
        f,c=card(); c.addWidget(label('PRÓXIMOS PASOS','eyebrow')); c.addWidget(label('Consulta Mi curso. Pendiente de incorporar el currículo académico de Sputnik. La importación de material y el visor completo se desarrollarán en los siguientes bloques.')); c.addWidget(button('Ir a Mi curso',lambda:self.navigate(1)),alignment=Qt.AlignmentFlag.AlignLeft); v.addWidget(f); v.addStretch(); self.stack.addWidget(scroll(w))

    def refresh_home(self):
        s=self.store.stats(); last=self.store.last_lesson()
        self.home_last.setText('Última entrada del índice consultada: '+last['title'] if last else ('Pendiente de incorporar el currículo académico de Sputnik.' if not s['planned'] else 'Aún no has consultado ninguna lección.'))
        self.resume.setText('Continuar consulta' if last else 'Explorar mi curso')
        for l,k in zip(self.metric_labels,('planned','visited','completed')): l.setText(str(s[k]))
        self.academic_status.setText(f"Lecciones con contenido almacenado: {s['imported']}. Sesiones de ejercicios o test: {s['sessions']}. Lecciones estudiadas: aún no se mide en este bloque.")

    def continue_course(self):
        self.navigate(1); last=self.store.last_lesson()
        if last and last['id'] in self.items:
            item=self.items[last['id']]; self.tree.setCurrentItem(item); self.tree.scrollToItem(item)

    def build_course(self):
        w,v=page(); v.addWidget(label('CURRÍCULO','eyebrow')); v.addWidget(label('Mi curso','title')); v.addWidget(label('Currículo dinámico. El índice histórico, si existe, es provisional y no constituye material académico aprobado.','subtitle'))
        split=QSplitter(Qt.Orientation.Horizontal); self.tree=QTreeWidget(); self.tree.setHeaderLabels(['Nivel / módulo / lección','Estado']); self.tree.setColumnWidth(0,255); self.tree.setMinimumWidth(175); self.tree.setAlternatingRowColors(True); self.items={}
        def add(parent,id=None):
            for r in self.store.children(id):
                prefix=f"{r['sort_order']:02d} · " if r['kind']=='lesson' else ''
                item=QTreeWidgetItem([prefix+r['title'],STATUS[r['status']]]); item.setData(0,Qt.ItemDataRole.UserRole,r['id']); item.setToolTip(0,r['title']+'\n'+display_provenance(r['provenance'])); self.items[r['id']]=item
                if parent is None:self.tree.addTopLevelItem(item)
                else:parent.addChild(item)
                add(item,r['id'])
        add(None)
        if self.tree.topLevelItemCount():
            first=self.tree.topLevelItem(0); first.setExpanded(True)
            if first.childCount(): first.child(0).setExpanded(True)
        split.addWidget(self.tree); panel=QWidget(); pv=QVBoxLayout(panel); pv.setContentsMargins(8,0,0,0); self.lesson_title=label('Selecciona una lección' if self.store.stats()['planned'] else 'Currículo por incorporar','title'); self.lesson_title.setStyleSheet('font-size:22px;'); pv.addWidget(self.lesson_title); self.lesson_status=label('Navega por el índice para consultar su estructura.','subtitle'); pv.addWidget(self.lesson_status)
        self.tabs=QTabWidget(); self.tabs.setUsesScrollButtons(True); self.browsers=[]
        for t in ('TEORÍA','EJERCICIOS','TEST'):
            browser=QTextBrowser(); browser.setOpenLinks(False); browser.setOpenExternalLinks(False); browser.setPlainText('Selecciona una lección del árbol.'); self.tabs.addTab(browser,t); self.browsers.append(browser)
        pv.addWidget(self.tabs,1); split.addWidget(panel); split.setSizes([365,650]); split.setStretchFactor(1,1); v.addWidget(split,1); self.stack.addWidget(w); self.tree.currentItemChanged.connect(self.select_node)

    def select_node(self,item,previous=None):
        if not item:return
        n=self.store.node(item.data(0,Qt.ItemDataRole.UserRole))
        if n is None:return
        self.lesson_title.setText(n['title']); self.lesson_status.setText(STATUS[n['status']]+' · '+display_provenance(n['provenance'])); self.tabs.setCurrentIndex(0)
        if n['kind']=='lesson':
            self.store.visit(n['id'])
            texts=['Contenido teórico pendiente de importación. El nuevo contenido académico se incorporará en los bloques correspondientes.', 'Motor de ejercicios pendiente (BLOCK 04). No hay actividades disponibles ni respuestas simuladas.', 'Tests y exámenes pendientes. No se han importado preguntas ni registrado calificaciones.']
        else:
            texts=['Selecciona una lección de este nivel o módulo.' if item.childCount() else 'Todavía no hay contenido curricular en esta sección.','Selecciona una lección para consultar su estado.','Los exámenes de módulo y nivel se incorporarán en sus bloques.']
        for b,t in zip(self.browsers,texts):b.setPlainText(t)

    def build_technical(self):
        w,v=page(); v.addWidget(label('SOLO INGENIERÍA · NO ACADÉMICO','eyebrow')); v.addWidget(label('Área técnica','title')); v.addWidget(label('Demostración sintética para comprobar cirílico, estructura y navegación. No cuenta en el progreso.','subtitle'))
        demo=json.loads((BASE/'assets'/'demo.json').read_text(encoding='utf-8')); self.demo_tabs=QTabWidget()
        for t in ('TEORÍA','EJERCICIOS','TEST'):
            b=QTextBrowser(); b.setOpenLinks(False)
            if t=='TEORÍA':
                html=['<h2>Muestra técnica de Unicode</h2><p>No es una lección académica.</p>']
                for section in demo['theory']:
                    for block in section['blocks']:
                        if block['type']=='table':
                            html.append('<table border="1" cellspacing="0" cellpadding="9"><tr>'+''.join('<th>'+escape(x)+'</th>' for x in block['headers'])+'</tr>'); html.extend('<tr>'+''.join('<td>'+escape(x)+'</td>' for x in row)+'</tr>' for row in block['rows']); html.append('</table>')
                        elif block['type']=='example': html.append('<p>'+escape(block['ru'])+' — '+escape(block['es'])+'</p>')
                        else: html.append('<p>'+escape(block['text'])+'</p>')
                b.setHtml(''.join(html))
            else: b.setPlainText(f"{len(demo['practice'] if t=='EJERCICIOS' else demo['tests'])} elementos sintéticos de prueba del contrato. No ejecutables ni evaluables en este bloque.")
            self.demo_tabs.addTab(b,t)
        v.addWidget(self.demo_tabs,1); f,c=card(); c.addWidget(label('VALIDADOR DE FORMATO PROVISIONAL','eyebrow')); c.addWidget(label('Valida estructura y referencias sin importar datos. No garantiza calidad lingüística.')); self.validation_result=label('No se ha seleccionado un archivo.'); c.addWidget(self.validation_result); c.addWidget(button('Comprobar paquete .sputnik',self.choose_package),alignment=Qt.AlignmentFlag.AlignLeft); v.addWidget(f); self.stack.addWidget(scroll(w))

    def choose_package(self):
        path,_=QFileDialog.getOpenFileName(self,'Comprobar paquete', '', 'Paquetes Sputnik (*.sputnik *.most)')
        if not path:return
        try:
            m,_=validate_package(path); self.validation_result.setText(f"Válido estructuralmente: {m['package_id']} · revisión {m['revision']}. No importado. Estado declarado: {m['editorial_status']}. No certifica revisión académica.")
        except (PackageError,OSError) as exc:self.validation_result.setText('Rechazado: '+str(exc))

    def build_settings(self):
        w,v=page(); v.addWidget(label('SISTEMA','eyebrow')); v.addWidget(label('Configuración','title')); f,c=card(); c.addWidget(label('Almacenamiento local')); p=label(str(self.store.path.parent)); p.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); c.addWidget(p); c.addWidget(label('Los datos se guardan fuera del EXE. No elimines esta carpeta al actualizar.'));
        if (self.store.path.parent/'migration-from-most.json').exists(): c.addWidget(label('Perfil copiado de MOST. La carpeta antigua se conserva como respaldo; no uses el EXE antiguo para seguir trabajando.'));
        c.addWidget(button('Abrir carpeta de datos',self.open_data),alignment=Qt.AlignmentFlag.AlignLeft); v.addWidget(f)
        f,c=card(); c.addWidget(label(VERSION)); c.addWidget(label('SQLite · esquema 1 · formato 1.0-draft.2')); c.addWidget(label('Modo local. Copias de seguridad y restauración integradas previstas en BLOCK 02.')); v.addWidget(f); v.addStretch(); self.stack.addWidget(scroll(w))

    def open_data(self):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.path.parent))): QMessageBox.warning(self,'Carpeta de datos','No se pudo abrir la carpeta.')

def main():
    if sys.platform=='win32':
        # Stable taskbar identity, independent of temporary onefile path.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('SPUTNIK.Academia')
    app=QApplication(sys.argv); app.setApplicationName('SPUTNIK'); app.setApplicationDisplayName('СПУТНИК — Academia de Lengua Rusa'); app.setApplicationVersion('0.1 BLOCK 01 FIX02'); app.setFont(QFont('Segoe UI',10)); app.setWindowIcon(QIcon(str(BASE/'assets'/'sputnik.ico')))
    store=None
    try:
        store=Store(); window=Window(store); window.show()
        if '--smoke-test' in sys.argv:
            if window.home_logo.pixmap().isNull() or window.findChild(QLabel,'sidebarOfficialIcon').pixmap().isNull() or window.windowIcon().isNull() or app.windowIcon().isNull():
                raise RuntimeError('No se pudieron cargar los recursos oficiales empaquetados.')
            from PySide6.QtCore import QTimer
            QTimer.singleShot(500,app.quit)
        return app.exec()
    except Exception as exc:
        if '--smoke-test' in sys.argv: print(str(exc),file=sys.stderr)
        else: QMessageBox.critical(None,'СПУТНИК — error de inicio',str(exc))
        return 1
    finally:
        if store:store.close()
