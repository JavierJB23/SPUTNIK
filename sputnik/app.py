"""Campus and academic administration. No exercise or scoring engine."""
import sys, json, tempfile, uuid
from pathlib import Path
from html import escape
from PySide6.QtCore import Qt, QUrl, QLockFile
from PySide6.QtGui import QIcon, QFont, QDesktopServices, QPixmap
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QLabel,QPushButton,QStackedWidget,QTreeWidget,QTreeWidgetItem,QTabWidget,QTextBrowser,QFrame,QScrollArea,QMessageBox,QSplitter,QFileDialog,QSizePolicy,QLineEdit,QComboBox,QCheckBox,QDialog,QDialogButtonBox,QFormLayout,QPlainTextEdit,QInputDialog,QStyle,QSpinBox,QListWidget)
from . import VERSION
from .storage import Store
from .paths import BASE, data_dir
from .package import PackageError
from .exchange import validate_any, load, write, VERSION as FORMAT_VERSION
from .academic import Academy, backup, restore, backup_info, entity, manifest
from .word_import import recover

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
QFrame#hero {background:#142D40;border-radius:12px;}
QFrame#hero QLabel {color:#F5F2E9;}
QFrame#hero QLabel#eyebrow {color:#D5A35B;}
QFrame#hero QPushButton {background:#D5A35B;color:#142D40;}
QLineEdit,QComboBox,QSpinBox,QPlainTextEdit {background:#FFFEFA;border:1px solid #CBC7BB;border-radius:6px;padding:7px;}
QLineEdit:focus,QComboBox:focus,QSpinBox:focus,QPlainTextEdit:focus {border:2px solid #D5A35B;}
QFrame#card {background:#FFFEFA;border:1px solid #DAD7CB;border-radius:10px;}
QPushButton {background:#142D40;color:white;border:1px solid #142D40;border-radius:6px;padding:10px 15px;font-weight:600;}
QPushButton:hover {background:#28485C;}
QPushButton:focus {border:2px solid #D5A35B;}
QPushButton:disabled {background:#D8D8D0;color:#52616B;border:1px solid #D8D8D0;}
QPushButton#nav {text-align:left;background:transparent;color:#F5F2E9;border:1px solid transparent;padding:10px;font-size:13px;}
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
QScrollArea#sideScroll {background:#142D40;}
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

def render_block(d):
    t=d.get('type'); esc=lambda x:escape(str(x))
    if t=='table':return '<table border="1" cellpadding="7"><tr>'+''.join('<th>'+esc(x)+'</th>' for x in d['headers'])+'</tr>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in r)+'</tr>' for r in d['rows'])+'</table>'
    if t=='list':return '<ul>'+''.join('<li>'+esc(x)+'</li>' for x in d['items'])+'</ul>'
    if t=='example':return '<p><b>'+esc(d['ru'])+'</b> — '+esc(d['es'])+'</p>'
    return ('<h3>'+esc(d.get('text',''))+'</h3>') if t=='heading' else '<p>'+esc(d.get('text','')).replace('\n','<br>')+'</p>'

def render_entity(e):
    esc=lambda x:escape(str(x));d=e['data'];h='<h2>'+esc(e['title'])+'</h2><p>'+esc(e['title_ru'])+'</p><p>'+esc(e['id'])+' · '+esc(e['kind'])+' · r'+str(e['revision'])+' · '+esc(e['editorial'])+'</p>'
    h+='<p><b>Destino:</b> '+esc(e['parent'])+'<br><b>Motivo:</b> '+esc(e['reason'])+'</p>'
    if e['kind']=='block':h+=render_block(d)
    for k,val in d.items():
        if k=='curriculum_fields':
            for f in sorted(val):h+='<h4>'+esc(val[f]['label'])+'</h4><p>'+esc(val[f]['value']).replace('\n','<br>')+'</p>'
        else:h+='<p><b>'+esc(k)+':</b> '+esc(json.dumps(val,ensure_ascii=False) if isinstance(val,(list,dict)) else val).replace('\n','<br>')+'</p>'
    for k,val in e['reviews'].items():h+='<p><b>'+esc(k)+':</b> '+esc(val)+'</p>'
    h+='<p><b>Referencias:</b> '+esc('; '.join(e['references']))+'</p>';return h

def render_report(report):
    esc=lambda x:escape(str(x));parts=[]
    for r in report:
        parts.append('<h2>'+esc(r['title'])+'</h2><p>'+esc(r['file'])+' · '+esc(r['package_id'])+' · r'+str(r['revision'])+' · '+esc(r['scope'])+' · '+esc(r['operation'])+' · '+esc(r['result'])+'</p><p>Formato '+esc(r['format'])+' · Autor '+esc(r['author'])+'<br>Procedencia: '+esc(r['provenance'])+'<br>Dependencias: '+esc(r['dependencies'])+' · Recursos: '+str(r['resources'])+'</p>')
        for key,title in [('added','Altas'),('updated','Actualizaciones'),('unchanged','Sin cambios')]:
            parts.append('<h3>'+title+' ('+str(len(r[key]))+')</h3>');parts.extend('<p>'+esc(e['title'])+' · '+esc(e['id'])+' · '+esc(e['kind'])+' · '+esc(e['editorial'])+' · destino '+esc(e['parent'])+' · r'+str(e['revision'])+(' · campos: '+esc(e['changes']) if 'changes' in e else '')+(' — '+esc(e['preview']) if e.get('preview') else '')+'</p>' for e in r[key])
        parts.extend('<p>Advertencia: '+esc(w)+'</p>' for w in r['warnings'])
    return ''.join(parts)

class Window(QMainWindow):
    def __init__(self, store):
        super().__init__(); self.store=store; self.academy=Academy(store); self.setWindowTitle("СПУТНИК — Academia de Lengua Rusa"); self.setWindowIcon(QIcon(str(BASE/'assets'/'sputnik.ico'))); self.resize(1240,800); self.setMinimumSize(780,520)
        self.setStyleSheet(STYLE)
        root=QWidget(); self.setCentralWidget(root); layout=QHBoxLayout(root); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        side=QFrame(); side.setObjectName('sidebar'); side.setMinimumWidth(204); sv=QVBoxLayout(side); sv.setContentsMargins(14,18,14,16); sv.setSpacing(12)
        emblem=QLabel(); emblem.setObjectName('sidebarOfficialIcon'); emblem.setPixmap(brand_pixmap('sputnik-icon.png',112,112)); emblem.setAlignment(Qt.AlignmentFlag.AlignCenter); emblem.setAccessibleName('СПУТНИК'); sv.addWidget(emblem); tagline=label('ACADEMIA DE LENGUA RUSA','gold'); tagline.setAlignment(Qt.AlignmentFlag.AlignCenter); sv.addWidget(tagline); sv.addSpacing(8)
        self.nav=[]; self.stack=QStackedWidget()
        for i,t in enumerate(('Inicio  /  Главная','Mi curso  /  Мой курс','Biblioteca académica','Configuración')):
            if i in (0,2): sv.addWidget(label('APRENDIZAJE' if i==0 else 'ADMINISTRACIÓN','gold'))
            b=button(t,lambda checked=False,n=i:self.navigate(n)); b.setObjectName('nav'); b.setCheckable(True); b.setIcon(QIcon(str(BASE/'assets'/f'nav-{i}.svg'))); self.nav.append(b); sv.addWidget(b)
        sv.addStretch(); sv.addWidget(label('BLOCK 02 · BUILD01','gold')); sv.addWidget(label('Campus local · sin conexión','gold')); side_scroll=QScrollArea();side_scroll.setObjectName('sideScroll');side_scroll.setWidgetResizable(True);side_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);side_scroll.setFixedWidth(232);side_scroll.setWidget(side);layout.addWidget(side_scroll); layout.addWidget(self.stack,1)
        self.build_home(); self.build_course(); self.build_library(); self.build_settings(); self.navigate(0)

    def navigate(self,i):
        for n,b in enumerate(self.nav): b.setChecked(n==i)
        self.stack.setCurrentIndex(i)
        if i==0: self.refresh_home()
        if i==2: self.refresh_library()

    def build_home(self):
        w,v=page(); hero=QHBoxLayout(); hero.setSpacing(22)
        self.home_logo=QLabel(); self.home_logo.setObjectName('homeOfficialLogo'); self.home_logo.setAccessibleName('СПУТНИК — Academia de Lengua Rusa'); self.home_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.home_logo.setPixmap(brand_pixmap('sputnik-logo.png',286,240)); hero.addWidget(self.home_logo,0,Qt.AlignmentFlag.AlignVCenter)
        welcome=QVBoxLayout(); welcome.setSpacing(8); welcome.addStretch(); welcome.addWidget(label('BIENVENIDO A TU ACADEMIA','eyebrow')); welcome.addWidget(label('Добро пожаловать!','title')); welcome.addWidget(label('Твой спутник в изучении русского языка','subtitle')); welcome.addWidget(label('Cada palabra es un paso más en tu viaje.','subtitle')); welcome.addStretch(); hero.addLayout(welcome,1); v.addLayout(hero)
        f,c=card(); f.setObjectName('hero'); c.addWidget(label('TU VIAJE DE APRENDIZAJE','eyebrow')); self.home_last=label(''); c.addWidget(self.home_last); self.resume=button('Explorar mi curso',self.continue_course); c.addWidget(self.resume,alignment=Qt.AlignmentFlag.AlignLeft); v.addWidget(f)
        self.metric_labels=[]; metrics=QHBoxLayout(); metrics.setSpacing(10)
        for title in ('Lecciones planificadas','Consultadas','Completadas','Con material disponible'):
            f,c=card(); c.addWidget(label(title)); value=label('0','metric'); self.metric_labels.append(value); c.addWidget(value); metrics.addWidget(f,1)
        v.addLayout(metrics)
        f,c=card(); c.addWidget(label('ESTADO ACADÉMICO','eyebrow')); self.academic_status=label(''); c.addWidget(self.academic_status); c.addWidget(label('Consultar una ficha no equivale a estudiar una lección. El tiempo de estudio y el vocabulario aprendido aún no se miden.')); v.addWidget(f)
        f,c=card(); c.addWidget(label('PRÓXIMOS PASOS','eyebrow')); c.addWidget(label('Organiza tus materiales desde la biblioteca académica.')); c.addWidget(button('Biblioteca académica',lambda:self.navigate(2)),alignment=Qt.AlignmentFlag.AlignLeft); c.addWidget(button('Importar contenido',self.start_import),alignment=Qt.AlignmentFlag.AlignLeft); v.addWidget(f); v.addStretch(); self.stack.addWidget(scroll(w))

    def refresh_home(self):
        s=self.academy.stats(); last=self.academy.last()
        self.home_last.setText('Última entrada del índice consultada: '+last['title'] if last else ('Pendiente de incorporar el currículo académico de Sputnik.' if not s['planned'] else ('Tu curso está preparado. Todavía no hay lecciones disponibles para estudiar.' if not s['imported'] else 'Explora el material disponible para consulta.')))
        self.resume.setText('Continuar consulta' if last else 'Explorar mi curso')
        for l,k in zip(self.metric_labels,('planned','visited','completed','imported')): l.setText(str(s[k]))
        self.academic_status.setText(f"Lecciones con teoría disponible para consulta básica: {s['imported']}. Sesiones: {s['sessions']}. Actividad de estudio: aún no medida.")

    def continue_course(self):
        self.navigate(1); last=self.academy.last()
        if last and last['id'] in self.items:
            item=self.items[last['id']]; self.tree.setCurrentItem(item); self.tree.scrollToItem(item)

    def build_course(self):
        w,v=page(); v.addWidget(label('CURRÍCULO','eyebrow')); v.addWidget(label('Mi curso','title')); v.addWidget(label('Explora tus niveles, objetivos y materiales de aprendizaje.','subtitle'))
        split=QSplitter(Qt.Orientation.Horizontal); self.tree=QTreeWidget(); self.tree.setHeaderLabels(['Nivel / módulo / lección','Estado']); self.tree.setColumnWidth(0,255); self.tree.setMinimumWidth(175); self.tree.setAlternatingRowColors(True); self.items={}
        def add(parent,id=None):
            for r in self.academy.course_children(id):
                prefix=f"{r['sort_order']:02d} · " if r['kind']=='lesson' else ''
                item=QTreeWidgetItem([prefix+r['title'],STATUS[r['status']]]); item.setData(0,Qt.ItemDataRole.UserRole,r['id']); item.setToolTip(0,r['title']+'\n'+display_provenance(r['provenance'])); self.items[r['id']]=item
                if parent is None:self.tree.addTopLevelItem(item)
                else:parent.addChild(item)
                add(item,r['id'])
        self.add_course_items=add
        add(None)
        if self.tree.topLevelItemCount():
            first=self.tree.topLevelItem(0); first.setExpanded(True)
            if first.childCount(): first.child(0).setExpanded(True)
        split.addWidget(self.tree); panel=QWidget(); pv=QVBoxLayout(panel); pv.setContentsMargins(8,0,0,0); self.lesson_title=label('Selecciona una lección' if self.academy.stats()['planned'] else 'Currículo por incorporar','title'); self.lesson_title.setStyleSheet('font-size:22px;'); pv.addWidget(self.lesson_title); self.lesson_status=label('Navega por el índice para consultar su estructura.','subtitle'); pv.addWidget(self.lesson_status)
        self.overview=QTextBrowser(); self.overview.setOpenLinks(False); pv.addWidget(self.overview,1); self.tabs=QTabWidget(); self.tabs.setUsesScrollButtons(True); self.browsers=[]
        for t in ('TEORÍA','EJERCICIOS','TEST'):
            browser=QTextBrowser(); browser.setOpenLinks(False); browser.setOpenExternalLinks(False); browser.setPlainText('Selecciona una lección del árbol.'); self.tabs.addTab(browser,t); self.browsers.append(browser)
        pv.addWidget(self.tabs,1); self.tabs.hide(); self.overview.setPlainText("Selecciona un nivel, módulo o lección."); split.addWidget(panel); split.setSizes([365,650]); split.setStretchFactor(1,1); v.addWidget(split,1); self.stack.addWidget(w); self.tree.currentItemChanged.connect(self.select_node)

    def reload_course(self):
        self.tree.blockSignals(True); self.tree.clear(); self.items.clear(); self.add_course_items(None); self.tree.blockSignals(False)
        if self.tree.topLevelItemCount():self.tree.topLevelItem(0).setExpanded(True)
        self.tabs.hide();self.overview.show();self.overview.setPlainText('Selecciona un nivel, módulo o lección.');self.lesson_title.setText('Mi curso');self.lesson_status.setText('Explora el currículo.');self.refresh_home()

    def select_node(self,item,previous=None):
        if not item:return
        n=self.academy.course_node(item.data(0,Qt.ItemDataRole.UserRole))
        if n is None:return
        id=n['id']; e=self.academy.entry(id); self.lesson_title.setText(n['title']); self.lesson_status.setText(STATUS[n['status']]+' · '+display_provenance(n['provenance'])+(' · '+n['title_ru'] if n.get('title_ru') else '')); self.tabs.setCurrentIndex(0)
        if n['kind']=='lesson':
            self.overview.hide();self.tabs.show(); self.academy.visit(id);item.setText(1,STATUS[n['status']]+' · Consultada')
            head=[]
            if e:
                head=['<h3>Objetivos</h3>']+['<p>'+escape(t)+'</p>' for t in e['data'].get('objectives',[])]+['<p><b>Prerrequisitos:</b> '+escape(e['data'].get('prerequisite_text','Sin especificar'))+'</p>']
            parts=list(head)
            for section,blocks in self.academy.materials(id):
                if not blocks:continue
                parts.append('<h2>'+escape(section['title'])+'</h2>')
                for block in blocks:parts.append(render_block(block['data']))
            if parts==head:parts.append('<p>Todavía no hay teoría publicada para esta lección.</p>')
            self.browsers[0].setHtml(''.join(parts));self.browsers[1].setPlainText('Las actividades se habilitarán cuando estén publicadas y el sistema de práctica esté disponible.');self.browsers[2].setPlainText('El test está previsto. Todavía no es posible realizarlo.');
        else:
            self.tabs.hide(); self.overview.show(); desc=e['data'].get('description','') if e else ''; rows=self.academy.course_children(id)
            exams=[x['title'] for x in self.academy.entries('course') if x['parent']==id and x['kind'] in ('exam','annex')]
            self.overview.setHtml('<h3>'+escape(n['title'])+'</h3><p>'+escape(desc or 'Selecciona un apartado del índice.')+'</p>'+''.join('<p>• '+escape(r['title'])+'</p>' for r in rows)+(' <h3>Evaluaciones y anexos previstos</h3>'+''.join('<p>'+escape(t)+'</p>' for t in exams) if exams else ''))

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
        v.addWidget(self.demo_tabs,1); f,c=card(); c.addWidget(label('VALIDADOR DE FORMATO PROVISIONAL','eyebrow')); c.addWidget(label('Valida estructura y referencias sin importar datos. No garantiza calidad lingüística.')); self.validation_result=label('No se ha seleccionado un archivo.'); c.addWidget(self.validation_result); c.addWidget(button('Comprobar paquete .sputnik',self.choose_package),alignment=Qt.AlignmentFlag.AlignLeft); v.addWidget(f); return scroll(w)

    def choose_package(self):
        path,_=QFileDialog.getOpenFileName(self,'Comprobar paquete', '', 'Paquetes Sputnik (*.sputnik *.most)')
        if not path:return
        try:
            m,_=validate_any(path); self.validation_result.setText(f"Válido estructuralmente: {m['package_id']} · revisión {m['revision']}. No importado. Formato: {m['schema_version']}. No certifica revisión académica.")
        except (PackageError,OSError) as exc:self.validation_result.setText('Rechazado: '+str(exc))

    def build_library(self):
        w,v=page();v.addWidget(label('ADMINISTRACIÓN','eyebrow'));v.addWidget(label('Biblioteca académica','title'));v.addWidget(label('Organiza los currículos y materiales. Las pruebas técnicas permanecen separadas del curso.','subtitle'))
        self.library_tabs=QTabWidget();v.addWidget(self.library_tabs,1)
        content=QWidget();cv=QVBoxLayout(content);filters=QHBoxLayout();self.lib_search=QLineEdit();self.lib_search.setPlaceholderText('Buscar título, ID, ruta, fecha o revisión…');self.lib_scope=QComboBox();self.lib_scope.addItems(['Todos','Curso','Demostración']);self.lib_type=QComboBox();self.lib_type.addItems(['Todos','curriculum','level','module','lesson','objective','section','block','exercise','question','test','exam','annex','resource','reference','lexeme']);self.lib_state=QComboBox();self.lib_state.addItems(['Todos','planned','draft','pending_review','reviewed','published','technical_fixture','Archivado']);cv.addWidget(self.lib_search);filters.addWidget(self.lib_scope);filters.addWidget(self.lib_type);filters.addWidget(self.lib_state);cv.addLayout(filters)
        for widget,signal in [(self.lib_search,self.lib_search.textChanged),(self.lib_scope,self.lib_scope.currentTextChanged),(self.lib_type,self.lib_type.currentTextChanged),(self.lib_state,self.lib_state.currentTextChanged)]:signal.connect(self.refresh_library)
        split=QSplitter(Qt.Orientation.Horizontal);self.lib_tree=QTreeWidget();self.lib_tree.setHeaderLabels(['Elemento','Tipo','Estado','Rev.']);self.lib_tree.setColumnWidth(0,240);split.addWidget(self.lib_tree);self.lib_detail=QTextBrowser();self.lib_detail.setOpenLinks(False);self.lib_detail.setOpenExternalLinks(False);split.addWidget(self.lib_detail);split.setSizes([470,420]);cv.addWidget(split,1);self.lib_tree.currentItemChanged.connect(self.library_selected)
        buttons=QHBoxLayout();buttons.addWidget(button('Crear borrador',self.new_draft));buttons.addWidget(button('Editar / revisar',self.edit_draft));buttons.addWidget(button('Archivar',self.archive_entry));cv.addLayout(buttons);buttons2=QHBoxLayout();buttons2.addWidget(button('Nuevo currículo',lambda:self.new_draft(root=True)));buttons2.addWidget(button('Autorizar acceso',self.authorize_entry));cv.addLayout(buttons2);self.library_tabs.addTab(content,'Contenido')
        imp,iv=page();iv.addWidget(label('IMPORTACIÓN SEGURA','eyebrow'));iv.addWidget(label('Incorporar paquetes Sputnik','title'));iv.addWidget(label('Selecciona uno o varios paquetes. Comprueba los cambios antes de confirmar. Si uno falla, el lote no se aplica.'));iv.addWidget(button('Seleccionar paquetes .sputnik',self.start_import));iv.addWidget(button('Recuperar borrador Word (.docx)',self.import_word));iv.addWidget(label('Los formatos históricos .most y DRAFT 2 se pueden comprobar en Configuración, pero no se incorporan automáticamente.'));self.import_result=label('Todavía no hay operaciones.');iv.addWidget(self.import_result);iv.addStretch();self.library_tabs.addTab(scroll(imp),'Importar')
        hist=QWidget();hv=QVBoxLayout(hist);self.hist_tree=QTreeWidget();self.hist_tree.setHeaderLabels(['Fecha','Resultado','Operación']);self.hist_tree.setColumnWidth(0,145);hv.addWidget(self.hist_tree,1);self.hist_detail=QPlainTextEdit();self.hist_detail.setReadOnly(True);hv.addWidget(self.hist_detail,1);self.hist_tree.currentItemChanged.connect(self.history_selected);hv.addWidget(button('Exportar informe de operación',self.export_history));self.library_tabs.addTab(hist,'Historial')
        rev=QWidget();rv=QVBoxLayout(rev);rv.addWidget(label('Selecciona un elemento de Contenido para consultar sus revisiones.'));self.rev_tree=QTreeWidget();self.rev_tree.setHeaderLabels(['Revisión','Paquete','Fecha']);rv.addWidget(self.rev_tree);self.rev_detail=QTextBrowser();self.rev_detail.setOpenLinks(False);self.rev_detail.setOpenExternalLinks(False);rv.addWidget(self.rev_detail,1);self.rev_tree.currentItemChanged.connect(self.revision_selected);self.library_tabs.addTab(rev,'Revisiones');arch,av=page();av.addWidget(label('Archivo histórico, solo consulta. No forma parte del nuevo currículo.'));self.legacy_browser=QTextBrowser();self.legacy_browser.setOpenLinks(False);av.addWidget(self.legacy_browser,1);self.library_tabs.addTab(arch,'Archivo');self.stack.addWidget(w)
    def selected_entry(self):
        item=self.lib_tree.currentItem()
        if item:
            scope,id=item.data(0,Qt.ItemDataRole.UserRole);return self.academy.entry(id,scope)
        return None
    def refresh_library(self,*_):
        if not hasattr(self,'lib_tree'):return
        selected=self.selected_entry(); self.lib_tree.clear(); self.lib_detail.setPlainText('Selecciona un elemento para consultar sus datos.');self.rev_tree.clear()
        allrows=self.academy.entries(archived=True); index={(e['_scope'],e['id']):e for e in allrows}; query=self.lib_search.text().casefold();scope=self.lib_scope.currentText();typ=self.lib_type.currentText();state=self.lib_state.currentText()
        for e in allrows:
            if scope!='Todos' and e['_scope']!=('course' if scope=='Curso' else 'demo'):continue
            if typ!='Todos' and typ!=e['kind']:continue
            if state!='Todos' and (('Archivado' if e['archived'] else e['editorial'])!=state):continue
            parent=e; route=[]
            while parent:
                route.append(parent['title']);parent=index.get((e['_scope'],parent['parent']))
                if len(route)>10:break
            route=' / '.join(reversed(route));hay=(route+' '+e['id']+' '+e['title_ru']+' '+e['_date']+' r'+str(e['revision'])).casefold()
            if query not in hay:continue
            item=QTreeWidgetItem([('PRUEBA · ' if e['_scope']=='demo' else '')+e['title'],e['kind'],'Archivado' if e['archived'] else e['editorial'],str(e['revision'])]);item.setToolTip(0,route+'\n'+e['id']);item.setData(0,Qt.ItemDataRole.UserRole,(e['_scope'],e['id']));self.lib_tree.addTopLevelItem(item)
            if selected and selected['id']==e['id'] and selected['_scope']==e['_scope']:self.lib_tree.setCurrentItem(item)
        old=self.store.db.execute('SELECT c.*,p.visits FROM curriculum c LEFT JOIN progress p ON p.lesson_id=c.id ORDER BY c.kind,c.sort_order,c.id').fetchall()
        self.legacy_browser.setHtml('<h3>Índice anterior conservado</h3>'+''.join('<p>'+escape(r['title'])+' · '+escape(r['id'])+' · r'+str(r['current_revision'])+' · consultas históricas: '+str(r['visits'] or 0)+'</p>' for r in old if r['kind']!='level') if self.academy.historical_index() else '<p>No hay un índice histórico que archivar.</p>')
        self.hist_tree.clear();self.hist_detail.clear()
        for h in self.academy.history():
            item=QTreeWidgetItem([h['created_at'],h['result'],str(h['id'])]);item.setData(0,Qt.ItemDataRole.UserRole,h);self.hist_tree.addTopLevelItem(item)
    def library_selected(self,item,previous=None):
        self.rev_tree.clear();self.rev_detail.clear();e=self.selected_entry()
        if not e:return
        self.lib_detail.setHtml(render_entity(e));
        for r in self.academy.revisions(e['_scope'],e['id']):
            it=QTreeWidgetItem([str(r['revision']),r['package_id']+' r'+str(r['package_revision']),r['created_at']]);it.setData(0,Qt.ItemDataRole.UserRole,r);self.rev_tree.addTopLevelItem(it)
    def revision_selected(self,item,previous=None):
        if item:self.rev_detail.setHtml(render_entity(json.loads(item.data(0,Qt.ItemDataRole.UserRole)['payload'])))
    def history_selected(self,item,previous=None):
        if item:self.hist_detail.setPlainText(json.dumps(item.data(0,Qt.ItemDataRole.UserRole),ensure_ascii=False,indent=2))
    def export_history(self):
        item=self.hist_tree.currentItem()
        if not item:return
        path,_=QFileDialog.getSaveFileName(self,'Guardar informe','sputnik-operacion.txt','Texto (*.txt)')
        if path:
            try:
                h=dict(item.data(0,Qt.ItemDataRole.UserRole));h.pop('backup',None);Path(path).write_text(json.dumps(h,ensure_ascii=False,indent=2),encoding='utf-8')
            except Exception as exc:self.error(exc)
    def error(self,exc):QMessageBox.warning(self,'Sputnik',str(exc))
    def refresh_after_write(self):self.reload_course();self.refresh_library()
    def start_import(self):
        paths,_=QFileDialog.getOpenFileNames(self,'Seleccionar paquetes','','Paquetes Sputnik (*.sputnik *.most)')
        if not paths:return
        self.navigate(2);self.library_tabs.setCurrentIndex(1);self.confirm_import(paths)
    def confirm_import(self,paths):
        # Show individual structural errors; no academic writes on preview or cancel.
        summaries=[];errors=[]
        if len(paths)>32:
            self.error('El lote admite hasta 32 paquetes. Divide la selección.');return False
        try:
            if sum(Path(p).stat().st_size for p in paths)>128*1024*1024:
                self.error('El lote supera 128 MiB. Divide la selección.');return False
        except OSError as exc:self.error(exc);return False
        for p in paths:
            try:
                m,c,_,_=load(p);summaries.append(f"{Path(p).name}: {m['title']} · {m['scope']} · r{m['revision']}")
            except Exception as exc:errors.append(f'{Path(p).name}: {exc}')
        if errors:
            self.academy.log('rejected',{'files':[Path(p).name for p in paths],'errors':errors});self.import_result.setText('\n'.join(summaries+errors));self.refresh_library();self.error('\n'.join(errors));return False
        try:report=self.academy.preview(paths)
        except Exception as exc:
            self.academy.log('rejected',{'files':[Path(p).name for p in paths],'error':str(exc)});self.import_result.setText(str(exc));self.refresh_library();self.error(exc);return False
        dlg=QDialog(self);dlg.setWindowTitle('Previsualizar importación');dlg.resize(850,640);dv=QVBoxLayout(dlg);dv.addWidget(label('Revisa el alcance antes de incorporar contenido.','title'));b=QTextBrowser();b.setOpenLinks(False);b.setHtml(render_report(report));dv.addWidget(b,1);approval=QCheckBox('Autorizar para consulta básica las revisiones declaradas publicadas (solo curso real)');dv.addWidget(approval);bb=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);bb.button(QDialogButtonBox.StandardButton.Ok).setText('Confirmar importación');bb.accepted.connect(dlg.accept);bb.rejected.connect(dlg.reject);dv.addWidget(bb)
        if dlg.exec()!=QDialog.DialogCode.Accepted:
            self.import_result.setText('Cancelado. No se modificaron los materiales.');self.academy.log('cancelled',{'files':[Path(p).name for p in paths]});self.refresh_library();return False
        try:
            result=self.academy.import_files(paths,approval.isChecked(),expected=report);self.import_result.setText(f"{sum(r['result']=='imported' for r in result)} paquetes incorporados · {sum(r['result']=='unchanged' for r in result)} sin cambios · {sum(len(r['added']) for r in result)} altas · {sum(len(r['updated']) for r in result)} revisiones · {sum(r['resources'] for r in result)} recursos declarados");self.refresh_after_write();QMessageBox.information(self,'Importación',self.import_result.text());return True
        except Exception as exc:self.import_result.setText(str(exc));self.refresh_library();self.error(exc);return False
    def local_edit(self,e,scope,operation,extra=None,blobs=None,package_manifest=None):
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'edicion-local.sputnik';m=package_manifest or manifest('local-'+uuid.uuid4().hex,'Edición local',scope=scope,operation=operation);write(p,m,[e]+(extra or []),blobs);return self.confirm_import([p])
        except Exception as exc:self.error(exc);return False
    def new_draft(self,root=False):
        parent=None if root else self.selected_entry();scope=parent['_scope'] if parent else 'course';pid=parent['id'] if parent else None
        from .exchange import PARENTS
        kinds=[k for k,p in PARENTS.items() if (parent['kind'] if parent else None) in p and k!='resource']
        if not kinds:self.error('Selecciona un elemento que admita hijos o deselecciona para crear un currículo.');return
        kind,ok=QInputDialog.getItem(self,'Nuevo borrador','Tipo de elemento',kinds,0,False)
        if not ok:return
        e=entity(('demo-' if scope=='demo' else 'local-')+uuid.uuid4().hex,kind,pid,'Nuevo '+kind,editorial='technical_fixture' if scope=='demo' else 'draft',data={'type':'paragraph','text':'Texto en preparación'} if kind=='block' else {})
        self.edit_dialog(e,scope,True)
    def edit_draft(self):
        e=self.selected_entry()
        if not e:return
        if e['archived']:self.error('No se editan elementos archivados.');return
        self.edit_dialog(e,e['_scope'],False)
    def edit_dialog(self,e,scope,new):
        old=e.copy();e={k:v for k,v in e.items() if not k.startswith('_')};dlg=QDialog(self);dlg.resize(690,580);dlg.setWindowTitle('Editar borrador y metadatos');v=QVBoxLayout(dlg);form=QFormLayout();title=QLineEdit(e['title']);ru=QLineEdit(e['title_ru']);order=QSpinBox();order.setRange(0,999999);order.setValue(e['order']);reason=QLineEdit('Alta manual' if new else '');form.addRow('Título ES',title);form.addRow('Título RU',ru);form.addRow('Orden',order);form.addRow('Motivo de revisión',reason);refs=QLineEdit(', '.join(e['refs']));form.addRow('Referencias a IDs',refs);description=QLineEdit(str(e['data'].get('description','')));form.addRow('Descripción',description);objectives=QLineEdit(' | '.join(e['data'].get('objectives',[])));form.addRow('Objetivos (separa con |)',objectives);prereqs=QLineEdit(', '.join(e['data'].get('prerequisites',[])));form.addRow('Prerrequisitos (IDs)',prereqs);v.addLayout(form);simple=QCheckBox('Aplicar los campos simples de descripción, objetivos y prerrequisitos');simple.setChecked(e['kind'] in ('curriculum','level','module','lesson','objective'));v.addWidget(simple);v.addWidget(label('Datos estructurados (JSON, edición avanzada). La revisión manual vuelve a borrador; no certifica el contenido.'));data=QPlainTextEdit(json.dumps(e['data'],ensure_ascii=False,indent=2));v.addWidget(data,1);bb=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);bb.accepted.connect(dlg.accept);bb.rejected.connect(dlg.reject);v.addWidget(bb)
        if dlg.exec()!=QDialog.DialogCode.Accepted:return
        try:
            from .package import parse_json
            from .exchange import require
            require(bool(title.text().strip() and reason.text().strip()),'Título y motivo son obligatorios');e.update(title=title.text().strip(),title_ru=ru.text().strip(),order=order.value(),reason=reason.text().strip(),refs=[x.strip() for x in refs.text().split(',') if x.strip()],data=parse_json(data.toPlainText().encode()))
            if simple.isChecked():
                if description.text() or 'description' in e['data']:e['data']['description']=description.text()
                if objectives.text() or 'objectives' in e['data']:e['data']['objectives']=[x.strip() for x in objectives.text().split('|') if x.strip()]
                if e['kind']=='lesson':
                    pp=[x.strip() for x in prereqs.text().split(',') if x.strip()]; e['refs']=list(dict.fromkeys([x for x in e['refs'] if x not in old['data'].get('prerequisites',[])]+pp));e['data']['prerequisites']=pp
            if not new:e['revision']+=1
            e['editorial']='technical_fixture' if scope=='demo' else 'draft';e['reviews']={k:{'status':'not_started'} for k in e['reviews']}
            if e['kind']=='resource':self.error('Los recursos se revisan mediante paquetes que incluyen sus bytes.');return
            self.local_edit(e,scope,'incorporate' if new else 'update')
        except Exception as exc:self.error(exc)
    def archive_entry(self):
        e=self.selected_entry()
        if not e or e['archived']:return
        reason,ok=QInputDialog.getText(self,'Archivar sin borrar','Motivo (se rechaza si hay dependencias activas)')
        if not ok or not reason.strip():return
        scope=e.pop('_scope');e={k:v for k,v in e.items() if not k.startswith('_')};e.update(archived=True,revision=e['revision']+1,reason=reason);self.local_edit(e,scope,'archive')
    def authorize_entry(self):
        e=self.selected_entry()
        if not e:return
        if QMessageBox.question(self,'Autorización editorial','¿Autorizar esta revisión declarada publicada para el alumno? Los metadatos no certifican la revisión real.')!=QMessageBox.StandardButton.Yes:return
        try:self.academy.authorize(e['_scope'],e['id'],e['revision']);self.refresh_after_write()
        except Exception as exc:self.error(exc)
    def import_word(self):
        path,_=QFileDialog.getOpenFileName(self,'Seleccionar DOCX','','Word (*.docx)')
        if not path:return
        lessons=[e for e in self.academy.entries('course') if e['kind']=='lesson']; choices=[e['title']+' · '+e['id'] for e in lessons]
        if not choices:self.error('Incorpora primero un currículo con lecciones.');return
        target,ok=QInputDialog.getItem(self,'Destino del borrador','Lección',choices,0,False)
        if not ok:return
        try:
            m,es,blobs,warnings=recover(path,lessons[choices.index(target)]['id']);QMessageBox.information(self,'Recuperación Word','\n'.join(warnings));self.local_edit(es[0],'course','extend',es[1:],blobs,m)
        except Exception as exc:self.error(exc)

    def build_settings(self):
        w,v=page(); v.addWidget(label('ADMINISTRACIÓN','eyebrow')); v.addWidget(label('Configuración','title'));tabs=QTabWidget();v.addWidget(tabs,1)
        general,gv=page();f,c=card();c.addWidget(label('Nombre del alumno (opcional)')); self.student_name=QLineEdit();row=self.store.db.execute("SELECT value FROM settings WHERE key='student_name'").fetchone();self.student_name.setText(row[0] if row else '');c.addWidget(self.student_name);c.addWidget(button('Guardar nombre',self.save_name));gv.addWidget(f);gv.addStretch();tabs.addTab(scroll(general),'General')
        st,sv=page();f,c=card();c.addWidget(label('Almacenamiento local'));p=label(str(self.store.path.parent));p.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);c.addWidget(p);c.addWidget(label('Los datos se guardan fuera del EXE. No elimines esta carpeta al actualizar.'));c.addWidget(button('Abrir carpeta de datos',self.open_data));sv.addWidget(f)
        if (self.store.path.parent/'migration-from-most.json').exists():sv.addWidget(label('Perfil copiado de MOST. No continúes utilizando el ejecutable antiguo.'))
        sv.addStretch();tabs.addTab(scroll(st),'Almacenamiento')
        bk,bv=page();bv.addWidget(label('Copias consistentes de SQLite, incluidos recursos académicos administrados.'));bv.addWidget(button('Crear copia manual',self.make_backup));bv.addWidget(button('Consultar copias',self.open_backups));bv.addWidget(button('Restaurar copia',self.restore_backup));self.backup_status=label('');bv.addWidget(self.backup_status);bv.addStretch();tabs.addTab(scroll(bk),'Copias de seguridad')
        tabs.addTab(self.build_technical(),'Herramientas técnicas');about,av=page();f,c=card();c.addWidget(label(VERSION));c.addWidget(label('SQLite · esquema 2 · formato '+FORMAT_VERSION));c.addWidget(label('Modo local, sin conexión. Formatos históricos disponibles para validación.'));av.addWidget(f);av.addStretch();tabs.addTab(scroll(about),'Acerca de');self.stack.addWidget(w)
    def save_name(self):
        with self.store.transaction() as db:db.execute("INSERT INTO settings VALUES('student_name',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(self.student_name.text(),))
        QMessageBox.information(self,'Configuración','Nombre guardado.')
    def make_backup(self):
        directory=QFileDialog.getExistingDirectory(self,'Destino de la copia',str(self.store.path.parent/'backups'))
        if directory:
            try:self.backup_status.setText('Copia verificada: '+str(backup(self.store.db,directory)))
            except Exception as exc:self.error(exc)
    def open_backups(self):
        directory=self.store.path.parent/'backups';directory.mkdir(exist_ok=True);chosen=QFileDialog.getExistingDirectory(self,'Consultar copias de seguridad',str(directory))
        if not chosen:return
        dlg=QDialog(self);dlg.setWindowTitle('Copias disponibles');dlg.resize(720,460);v=QVBoxLayout(dlg);tree=QTreeWidget();tree.setHeaderLabels(['Archivo','Tamaño']);v.addWidget(tree,1);out=label('Selecciona una copia para verificarla.');v.addWidget(out)
        for p in sorted(Path(chosen).glob('*.sqlite3'),key=lambda p:p.stat().st_mtime,reverse=True):
            item=QTreeWidgetItem([p.name,str(p.stat().st_size)+' bytes']);item.setData(0,Qt.ItemDataRole.UserRole,str(p));tree.addTopLevelItem(item)
        def verify():
            item=tree.currentItem()
            if not item:return
            try:info=backup_info(item.data(0,Qt.ItemDataRole.UserRole));out.setText(f"Copia íntegra · esquema {info['schema']} · {info['modified']}")
            except Exception as exc:out.setText('Copia rechazada: '+str(exc))
        v.addWidget(button('Verificar copia seleccionada',verify));v.addWidget(button('Abrir carpeta',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(chosen))));v.addWidget(button('Cerrar',dlg.accept));dlg.exec()
    def restore_backup(self):
        path,_=QFileDialog.getOpenFileName(self,'Restaurar copia',str(self.store.path.parent/'backups'),'SQLite (*.sqlite3)')
        if not path:return
        try:info=backup_info(path)
        except Exception as exc:self.error(exc);return
        if QMessageBox.question(self,'Restaurar copia',f"¿Restaurar {Path(path).name}?\nEsquema: {info['schema']} · Fecha: {info['modified']} · Tamaño: {info['size']} bytes.\nSe conservará una copia del estado actual.")!=QMessageBox.StandardButton.Yes:return
        try:
            before=restore(self.store,path);self.backup_status.setText('Restauración correcta. Copia anterior: '+str(before));row=self.store.db.execute("SELECT value FROM settings WHERE key='student_name'").fetchone();self.student_name.setText(row[0] if row else '');self.refresh_after_write()
        except Exception as exc:self.error(exc)

    def open_data(self):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.path.parent))): QMessageBox.warning(self,'Carpeta de datos','No se pudo abrir la carpeta.')

def main():
    if sys.platform=='win32':
        # Stable taskbar identity, independent of temporary onefile path.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('SPUTNIK.Academia')
    app=QApplication(sys.argv); app.setApplicationName('SPUTNIK'); app.setApplicationDisplayName('СПУТНИК — Academia de Lengua Rusa'); app.setApplicationVersion('0.1 BLOCK 02 BUILD01'); app.setFont(QFont('Segoe UI',10)); app.setWindowIcon(QIcon(str(BASE/'assets'/'sputnik.ico')))
    store=None;lock=None
    try:
        profile=data_dir();lock=QLockFile(str(profile/'sputnik.lock'));lock.setStaleLockTime(0)
        if not lock.tryLock(0):raise RuntimeError('Sputnik ya está abierto o existe un bloqueo de perfil. Cierra la otra instancia antes de continuar.')
        store=Store(profile/'sputnik.sqlite3'); window=Window(store); window.show()
        if '--smoke-test' in sys.argv:
            if window.library_tabs.count()<4 or window.home_logo.pixmap().isNull() or window.findChild(QLabel,'sidebarOfficialIcon').pixmap().isNull() or window.windowIcon().isNull() or app.windowIcon().isNull():
                raise RuntimeError('No se pudieron cargar los recursos oficiales empaquetados.')
            if '--smoke-package' in sys.argv:
                sample=Path(sys.argv[sys.argv.index('--smoke-package')+1]); a=window.academy
                result=a.import_files([sample]); assert result[0]['result']=='imported' and a.entries('demo') and not a.stats()['planned']
                assert a.import_files([sample])[0]['result']=='unchanged'
                window.refresh_after_write()
            from PySide6.QtCore import QTimer
            QTimer.singleShot(500,app.quit)
        return app.exec()
    except Exception as exc:
        if '--smoke-test' in sys.argv: print(str(exc),file=sys.stderr)
        else: QMessageBox.critical(None,'СПУТНИК — error de inicio',str(exc))
        return 1
    finally:
        if store:store.close()
        if lock and lock.isLocked():lock.unlock()
