"""Campus and academic administration. No exercise or scoring engine."""
import sys, json, tempfile, uuid
from pathlib import Path
from html import escape
from PySide6.QtCore import Qt, QUrl, QLockFile, QTimer
from PySide6.QtGui import QIcon, QFont, QDesktopServices, QPixmap
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QLabel,QPushButton,QStackedWidget,QTreeWidget,QTreeWidgetItem,QTabWidget,QTextBrowser,QFrame,QScrollArea,QMessageBox,QSplitter,QFileDialog,QSizePolicy,QLineEdit,QComboBox,QCheckBox,QDialog,QDialogButtonBox,QFormLayout,QPlainTextEdit,QInputDialog,QStyle,QSpinBox,QListWidget,QGridLayout,QMenu,QHeaderView,QListWidgetItem,QAbstractItemView)
from . import VERSION
from .reader import Reader
from .study import Library, preference, remember
from .storage import Store
from .paths import BASE, data_dir
from .package import PackageError
from .exchange import validate_any, load, write, VERSION as FORMAT_VERSION
from .academic import Academy, backup, restore, backup_info, entity, manifest
from .word_import import recover
from .presentation import tr, field, value_text, route, index_rows, filtered, groups, allowed_kinds, simple_edit, history_text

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
QComboBox {min-height:24px;padding:5px 30px 5px 10px;}
QComboBox::drop-down {subcontrol-origin:padding;subcontrol-position:top right;width:28px;border:0;}
QComboBox::down-arrow {image:url("CHEVRON_PATH");width:16px;height:16px;}
QSpinBox::up-button,QSpinBox::down-button {width:23px;border:0;background:transparent;}
QSpinBox::up-arrow {image:url("CHEVRON_UP");width:12px;height:12px;}
QSpinBox::down-arrow {image:url("CHEVRON_PATH");width:12px;height:12px;}
QComboBox:hover,QSpinBox:hover {border-color:#D5A35B;}
QComboBox QAbstractItemView {background:#FFFEFA;border:1px solid #D5A35B;border-radius:6px;outline:0;selection-background-color:#DDE7E6;selection-color:#142D40;padding:4px;}
QComboBox QAbstractItemView::item {min-height:29px;padding:4px 10px;}
QComboBox:disabled,QSpinBox:disabled {background:#EAE6DA;color:#657078;}
QScrollBar:vertical {background:#F5F2E9;width:11px;margin:0;}
QScrollBar:horizontal {background:#F5F2E9;height:11px;margin:0;}
QScrollBar::handle {background:#B6B7AA;border-radius:5px;min-height:24px;min-width:24px;}
QScrollBar::handle:hover {background:#8C9C95;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QMenu {background:#FFFEFA;border:1px solid #CBC7BB;border-radius:7px;padding:5px;}
QMenu::item {padding:9px 22px 9px 12px;border-radius:4px;}
QMenu::item:selected {background:#DDE7E6;color:#142D40;}
QMenu::item:disabled {color:#8C969B;}
QDialog {background:#F5F2E9;}
QPushButton#secondary {background:#FFFEFA;color:#142D40;border:1px solid #A7B3B7;}
QPushButton#secondary:hover {background:#DDE7E6;}
QPushButton#secondary:disabled {color:#8A9090;background:#EAE6DA;}
QTabBar::tab {border-top-left-radius:7px;border-top-right-radius:7px;margin-right:2px;}
QListWidget {background:#FFFEFA;border:1px solid #CBC7BB;border-radius:6px;}
QListWidget::item {padding:5px;}
QListWidget::item:selected {background:#DDE7E6;color:#142D40;}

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

def ask_text(parent,title,text):
    dialog=QInputDialog(parent);dialog.setWindowTitle(title);dialog.setLabelText(text);dialog.setOkButtonText('Aceptar');dialog.setCancelButtonText('Cancelar');ok=dialog.exec()==QDialog.DialogCode.Accepted;return dialog.textValue(),ok

def ask_text_multiline(parent,title,text):
    dialog=QInputDialog(parent);dialog.setWindowTitle(title);dialog.setLabelText(text);dialog.setOption(QInputDialog.InputDialogOption.UsePlainTextEditForTextInput,True);dialog.setOkButtonText('Aceptar');dialog.setCancelButtonText('Cancelar');ok=dialog.exec()==QDialog.DialogCode.Accepted;return dialog.textValue(),ok

def ask_item(parent,title,text,items,current=0,editable=False):
    dialog=QInputDialog(parent);dialog.setWindowTitle(title);dialog.setLabelText(text);dialog.setComboBoxItems(items);dialog.setComboBoxEditable(editable);dialog.setTextValue(items[current]);dialog.setOkButtonText('Aceptar');dialog.setCancelButtonText('Cancelar');ok=dialog.exec()==QDialog.DialogCode.Accepted;return dialog.textValue(),ok

def ask_question(parent,title,text):
    box=QMessageBox(QMessageBox.Icon.Question,title,text,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,parent);box.setTextFormat(Qt.TextFormat.PlainText);box.button(QMessageBox.StandardButton.Yes).setText('Sí');box.button(QMessageBox.StandardButton.No).setText('No');box.setDefaultButton(QMessageBox.StandardButton.No);return QMessageBox.StandardButton(box.exec())

def notify(parent,title,text,icon=QMessageBox.Icon.Information):
    box=QMessageBox(icon,title,text,QMessageBox.StandardButton.Ok,parent);box.setTextFormat(Qt.TextFormat.PlainText);box.button(QMessageBox.StandardButton.Ok).setText('Aceptar');box.exec()

def kind_icon(kind):
    name={'curriculum':'level','test':'exam','question':'exam','objective':'section','block':'section','reference':'annex','resource':'annex','lexeme':'lesson'}.get(kind,kind);return QIcon(str(BASE/'assets'/f'item-{name}.svg'))

def card():
    f=QFrame(); f.setObjectName('card'); v=QVBoxLayout(f); v.setContentsMargins(14,12,14,12); v.setSpacing(6); return f,v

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

def render_entity(e,index=None,scope=None):
    esc=lambda x:escape(str(x));d=e['data'];h='<h2>'+esc(e['title'])+'</h2><p>'+esc(e['title_ru'])+'</p><p>'+esc(tr(e['kind']))+' · revisión '+str(e['revision'])+' · '+esc(tr(e['editorial']))+'</p>'
    parent=(index or {}).get((scope or e.get('_scope'),e['parent']));h+='<p><b>Destino:</b> '+esc(parent['title'] if parent else 'Biblioteca' if not e['parent'] else e['parent'])+'<br><b>Motivo:</b> '+esc(e['reason'])+'</p>'
    if e['kind']=='block':h+=render_block(d)
    for k,val in d.items():
        if k in ('source_sha256','sha256','path'):continue
        if k=='questions':h+='<p><b>Preguntas incorporadas:</b> '+str(len(val))+'</p>';continue
        if k=='curriculum_fields':
            for f in sorted(val):h+='<h4>'+esc(val[f]['label'])+'</h4><p>'+esc(val[f]['value']).replace('\n','<br>')+'</p>'
        else:h+='<p><b>'+esc(field(k))+':</b> '+esc(value_text(val,key=k)).replace('\n','<br>')+'</p>'
    for k,val in e['reviews'].items():h+='<p><b>'+esc('Revisión '+tr(k).lower())+':</b> '+esc(value_text(val))+'</p>'
    h+='<p><b>Referencias:</b> '+esc('; '.join(x.split(' · SHA-256 ',1)[0] for x in e['references']))+'</p>';return h

def render_report(report,known=None):
    esc=lambda x:escape(str(x));parts=[];titles=dict(known or {});titles.update({(r['scope'],e['id']):e['title'] for r in report for k in ('added','updated','unchanged') for e in r[k]})
    for r in report:
        parts.append('<h2>'+esc(r['title'])+'</h2><p>'+esc(r['file'])+' · '+esc(r['package_id'])+' · r'+str(r['revision'])+' · '+esc(tr(r['scope']))+' · '+esc(tr(r['operation']))+' · '+esc(tr(r['result']))+'</p><p>Formato '+esc(r['format'])+' · Autor '+esc(r['author'])+'<br>Procedencia: '+esc(r['provenance'])+'<br>Dependencias: '+esc(value_text(r['dependencies']))+' · Recursos: '+str(r['resources'])+'</p>')
        for key,title in [('added','Altas'),('updated','Actualizaciones'),('unchanged','Sin cambios')]:
            parts.append('<h3>'+title+' ('+str(len(r[key]))+')</h3>');parts.extend('<p>'+esc(e['title'])+' · '+esc(e['id'])+' · '+esc(tr(e['kind']))+' · '+esc(tr(e['editorial']))+' · destino '+esc(titles.get((r['scope'],e['parent']),e['parent'] or 'Biblioteca'))+' · r'+str(e['revision'])+(' · campos: '+esc(value_text([field(k) for k in e['changes']])) if 'changes' in e else '')+(' — '+esc(e['preview']) if e.get('preview') else '')+'</p>' for e in r[key])
        parts.extend('<p>Advertencia: '+esc(w)+'</p>' for w in r['warnings'])
    return ''.join(parts)

class Window(QMainWindow):
    def __init__(self, store):
        super().__init__(); self.store=store; self.academy=Academy(store); self.setWindowTitle("СПУТНИК — Academia de Lengua Rusa"); self.setWindowIcon(QIcon(str(BASE/'assets'/'sputnik.ico'))); self.resize(1240,800); self.setMinimumSize(780,520)
        self.setStyleSheet(STYLE.replace("CHEVRON_PATH",(BASE/"assets"/"chevron-down.svg").as_posix()).replace("CHEVRON_UP",(BASE/"assets"/"chevron-up.svg").as_posix()))
        root=QWidget(); self.setCentralWidget(root); layout=QHBoxLayout(root); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        side=QFrame(); side.setObjectName('sidebar'); side.setMinimumWidth(204); sv=QVBoxLayout(side); sv.setContentsMargins(14,18,14,16); sv.setSpacing(12)
        emblem=QLabel(); emblem.setObjectName('sidebarOfficialIcon'); emblem.setPixmap(brand_pixmap('sputnik-icon.png',112,112)); emblem.setAlignment(Qt.AlignmentFlag.AlignCenter); emblem.setAccessibleName('СПУТНИК'); sv.addWidget(emblem); tagline=label('ACADEMIA DE LENGUA RUSA','gold'); tagline.setAlignment(Qt.AlignmentFlag.AlignCenter); sv.addWidget(tagline); sv.addSpacing(8)
        self.nav=[]; self.stack=QStackedWidget()
        for i,t in enumerate(('Inicio  /  Главная','Mi curso  /  Мой курс','Biblioteca académica','Configuración')):
            if i in (0,2): sv.addWidget(label('APRENDIZAJE' if i==0 else 'ADMINISTRACIÓN','gold'))
            b=button(t,lambda checked=False,n=i:self.navigate(n)); b.setObjectName('nav'); b.setCheckable(True); b.setIcon(QIcon(str(BASE/'assets'/f'nav-{i}.svg'))); self.nav.append(b); sv.addWidget(b)
        sv.addStretch(); sv.addWidget(label('BLOCK 03 · FIX03','gold')); sv.addWidget(label('Campus local · sin conexión','gold')); side_scroll=QScrollArea();side_scroll.setObjectName('sideScroll');side_scroll.setWidgetResizable(True);side_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);side_scroll.setFixedWidth(232);side_scroll.setWidget(side);layout.addWidget(side_scroll); self.side_scroll=side_scroll;self.history=[];self.links=[];self.reader=None;self.loading=False
        main=QVBoxLayout();main.setSpacing(0);layout.addLayout(main,1)
        strip=QFrame();strip.setStyleSheet("QFrame{background:#142D40} QPushButton{padding:7px 10px;border:0} QPushButton:disabled{background:#142D40;color:#96A6AB} QPushButton:focus{border:1px solid #D5A35B}")
        actions=QHBoxLayout(strip);actions.setContentsMargins(14,4,16,4)
        self.back_button=button("Volver",self.previous);self.start_button=button("Inicio",lambda:self.navigate(0))
        for b,icon in [(self.back_button,"back"),(self.start_button,"nav-0")]:
            b.setIcon(QIcon(str(BASE/"assets"/(icon+".svg"))));actions.addWidget(b)
        self.focus_mode=button('Lectura ampliada',self.focus_reading);self.focus_mode.setCheckable(True);actions.addStretch();actions.addWidget(self.focus_mode);brand=label("СПУТНИК    /    CAMPUS");brand.setStyleSheet("color:#D5A35B;font-size:12px;font-weight:bold");actions.addWidget(brand)
        main.addWidget(strip);main.addWidget(self.stack,1)
        self.build_home(); self.build_course(); self.build_library(); self.build_settings(); self.navigate(0)

    def focus_reading(self,enabled):
        self.side_scroll.setVisible(not enabled)
        self.focus_mode.setText("Mostrar menú" if enabled else "Lectura ampliada")
        QTimer.singleShot(0,self.render_course_cards)

    def previous(self):
        if self.stack.currentIndex()==1 and self.current_course in self.items:
            if self.reader and self.reader.showing_bibliography:
                self.tabs.setCurrentIndex(0);self.reader.open(self.reader.target);return
            if self.reader and self.reader.back:
                self.tabs.setCurrentIndex(0);self.reader.open(self.reader.back.pop());return
            if self.links:
                lid,target=self.links.pop();self.restore_link(lid,target);return
            parent=self.items[self.current_course].parent()
            self.open_course(parent.data(0,256) if parent else None,True);return
        self.navigate(self.history.pop() if self.history else 0,False)

    def restore_link(self,lid,target):
        links=self.links[:];self.open_course(lid,False);self.links=links
        if self.reader:self.tabs.setCurrentIndex(0);self.reader.open(target)

    def follow_link(self,lid,target):
        if lid not in self.items:return
        self.links.append((self.current_course,self.reader.target))
        self.restore_link(lid,target)

    def navigate(self,i,record=True):
        prev=self.stack.currentIndex()
        self.focus_mode.setVisible(i==1)
        if i!=1 and self.focus_mode.isChecked():self.focus_mode.setChecked(False);self.focus_reading(False)
        if not i:self.history.clear()
        elif record and prev>=0 and prev!=i:self.history.append(prev)
        self.start_button.setEnabled(bool(i));self.back_button.setEnabled(bool(i))
        for n,b in enumerate(self.nav): b.setChecked(n==i)
        self.stack.setCurrentIndex(i)
        if i==0: self.refresh_home()
        if i==1 and hasattr(self,'card_specs') and self.course_scroll.isVisible(): QTimer.singleShot(0,self.render_course_cards)
        if i==2: self.refresh_library()

    def build_home(self):
        w,v=page(); v.setContentsMargins(24,16,24,16); v.setSpacing(10); hero=QHBoxLayout(); hero.setSpacing(18)
        self.home_logo=QLabel(); self.home_logo.setObjectName('homeOfficialLogo'); self.home_logo.setAccessibleName('СПУТНИК — Academia de Lengua Rusa'); self.home_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.home_logo.setPixmap(brand_pixmap('sputnik-logo.png',220,168)); hero.addWidget(self.home_logo,0,Qt.AlignmentFlag.AlignVCenter)
        welcome=QVBoxLayout(); welcome.setSpacing(8); welcome.addStretch(); welcome.addWidget(label('BIENVENIDO A TU ACADEMIA','eyebrow')); welcome.addWidget(label('Добро пожаловать!','title')); welcome.addWidget(label('Cada palabra es un paso más en tu viaje.','subtitle')); welcome.addStretch(); hero.addLayout(welcome,1); v.addLayout(hero)
        f,c=card(); f.setObjectName('hero'); c.addWidget(label('TU VIAJE DE APRENDIZAJE','eyebrow')); self.home_last=label(''); c.addWidget(self.home_last); self.resume=button('Explorar mi curso',self.continue_course); c.addWidget(self.resume,alignment=Qt.AlignmentFlag.AlignLeft); v.addWidget(f)
        self.metric_labels=[]; metrics=QHBoxLayout(); metrics.setSpacing(10)
        for title in ('Lecciones planificadas','Consultadas','Completadas','Con material disponible'):
            f,c=card(); c.addWidget(label(title)); value=label('0','metric'); self.metric_labels.append(value); c.addWidget(value); metrics.addWidget(f,1)
        v.addLayout(metrics)
        f,c=card(); c.addWidget(label('ESTADO ACADÉMICO','eyebrow')); self.academic_status=label(''); c.addWidget(self.academic_status); c.addWidget(label('Las consultas de fichas no cuentan como estudio.')); v.addWidget(f)
        f,c=card(); c.addWidget(label('PRÓXIMOS PASOS','eyebrow')); c.addWidget(label('Organiza tus materiales desde la biblioteca académica.')); actions=QHBoxLayout(); actions.addWidget(button('Biblioteca académica',lambda:self.navigate(2))); actions.addWidget(button('Importar contenido',self.start_import)); c.addLayout(actions); v.addWidget(f); v.addStretch(); self.stack.addWidget(scroll(w))

    def refresh_home(self):
        s=self.academy.stats(); last=self.academy.last()
        active=[x['title'] for x in self.academy.course_children() if x.get('official')];course_name=(' '+active[0]) if len(active)==1 else ''
        self.home_last.setText('Última ficha consultada: '+last['title'] if last else ('Pendiente de incorporar el currículo académico de Sputnik.' if not s['planned'] else (f'Tu curso{course_name} está preparado. {s["planned"]} lecciones planificadas. El material académico se incorporará progresivamente.' if not s['imported'] else 'Explora el material disponible para consulta.')))
        saved=preference(self.store.db,'last','')
        if saved in self.items and s['planned']:self.home_last.setText('Última consulta · '+self.items[saved].text(0))
        self.resume.setText('Continuar consulta' if last or saved in self.items else 'Explorar mi curso')
        for l,k in zip(self.metric_labels,('planned','visited','completed','imported')): l.setText(str(s[k]))
        self.academic_status.setText(f"{s['imported']} lecciones con material disponible. El tiempo de estudio aún no se mide.")

    def memo(self,key=None):
        if self.loading or not self.reader:return
        key=key or self.reader.target
        remember(self.store.db,"position."+self.current_course,dict(target=key,tab=self.tabs.currentIndex(),revision=self.reader.lib.rows[key]["revision"]))
        remember(self.store.db,"last",self.current_course)

    def continue_course(self):
        self.navigate(1); last=self.academy.last()
        saved=preference(self.store.db,'last','')
        if saved in self.items:self.open_course(saved)
        elif last and last['id'] in self.items:self.open_course(last['id'])
        else:self.open_course(None)

    def build_course(self):
        w,v=page();v.setContentsMargins(16,6,16,10);v.setSpacing(5)
        bar=QHBoxLayout();bread=QWidget();bread.setObjectName('page');self.breadcrumb=QHBoxLayout(bread);self.breadcrumb.setContentsMargins(0,0,0,0);breadscroll=scroll(bread);breadscroll.setFixedHeight(59);breadscroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);bar.addWidget(breadscroll,1);self.quick_tree=QCheckBox('Índice rápido');bar.addWidget(self.quick_tree);v.addLayout(bar)
        split=QSplitter(Qt.Orientation.Horizontal);self.tree=QTreeWidget();self.tree.setHeaderLabels(['Índice','Estado']);self.tree.setMinimumWidth(170);self.items={};split.addWidget(self.tree)
        panel=QWidget();pv=QVBoxLayout(panel);pv.setContentsMargins(0,0,0,0);self.lesson_title=label('Selecciona tu nivel','title');self.lesson_title.setStyleSheet('font-size:24px;');pv.addWidget(self.lesson_title);self.lesson_status=label('','subtitle');pv.addWidget(self.lesson_status)
        self.overview=label('','subtitle');self.overview.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Maximum);pv.addWidget(self.overview)
        self.course_cards=QWidget();self.course_cards.setObjectName('page');self.course_grid=QGridLayout(self.course_cards);self.course_grid.setContentsMargins(0,0,0,0);self.course_grid.setSpacing(12);self.course_scroll=scroll(self.course_cards);pv.addWidget(self.course_scroll,1)
        self.tabs=QTabWidget();self.tabs.setUsesScrollButtons(True);self.browsers=[]
        for t in ('TEORÍA','EJERCICIOS','TEST'):
            browser=QTextBrowser();browser.setOpenLinks(False);browser.setOpenExternalLinks(False);self.tabs.addTab(browser,t);self.browsers.append(browser)
        self.tabs.currentChanged.connect(lambda _:self.memo());self.tabs.setMinimumHeight(340);pv.addWidget(self.tabs,1);split.addWidget(panel);split.setStretchFactor(1,1);v.addWidget(split,1);self.stack.addWidget(scroll(w))
        self.tree.currentItemChanged.connect(self.select_node);self.quick_tree.toggled.connect(self.tree.setVisible);self.quick_tree.toggled.connect(lambda _:QTimer.singleShot(0,self.render_course_cards));split.splitterMoved.connect(lambda *_:self.render_course_cards());self.tree.hide();self.current_course=None;self.reload_course()

    def reload_course(self):
        current=self.current_course;self.tree.blockSignals(True);self.tree.clear();self.items.clear()
        snapshot=self.academy.entries('course')
        def add(parent,id=None):
            for r in self.academy.course_children(id,snapshot):
                prefix=f"{r['sort_order']:02d} · " if r['kind']=='lesson' else ''
                item=QTreeWidgetItem([prefix+r['title'],STATUS[r['status']]]);item.setData(0,Qt.ItemDataRole.UserRole,r['id']);item.setToolTip(0,'<qt>'+escape(r['title'])+'</qt>');item.setIcon(0,kind_icon(r['kind']));self.items[r['id']]=item
                if parent is None:self.tree.addTopLevelItem(item)
                else:parent.addChild(item)
                add(item,r['id'])
        add(None);self.tree.blockSignals(False);self.open_course(current if current in self.items else None,record=False);self.refresh_home()

    def open_course(self,id,record=True):
        item=self.items.get(id);self.tree.blockSignals(True);self.tree.setCurrentItem(item);self.tree.blockSignals(False);self.show_course(item,record)

    def select_node(self,item,previous=None):
        if item:self.show_course(item,True)

    def clear_layout(self,layout):
        while layout.count():
            it=layout.takeAt(0);w=it.widget()
            if w:w.hide();w.deleteLater()
            elif it.layout():self.clear_layout(it.layout())

    def show_course(self,item,record):
        id=item.data(0,Qt.ItemDataRole.UserRole) if item else None;n=self.academy.course_node(id) if id else None;self.current_course=id;self.links=[]
        if self.reader:self.reader.delay.stop();self.reader.position=None
        self.reader=None
        if record and id:remember(self.store.db,'last',id)
        self.clear_layout(self.breadcrumb);self.breadcrumb.addWidget(button('Mi curso',lambda:self.open_course(None)))
        chain=[];cur=item
        while cur:chain.insert(0,cur);cur=cur.parent()
        for ancestor in chain:
            aid=ancestor.data(0,Qt.ItemDataRole.UserRole);bn=button(ancestor.text(0),lambda checked=False,x=aid:self.open_course(x));bn.setObjectName('secondary');bn.setToolTip('<qt>'+escape(ancestor.text(0))+'</qt>');self.breadcrumb.addWidget(bn)
        self.breadcrumb.addStretch();self.clear_layout(self.course_grid)
        self.tabs.setVisible(bool(n and n['kind']=='lesson'));self.course_scroll.setVisible(not (n and n['kind']=='lesson'));self.overview.setVisible(not (n and n['kind']=='lesson'))
        e=self.academy.entry(id) if id else None;allrows=self.academy.entries('course');rows=self.academy.course_children(id,allrows);self.lesson_title.setText(n['title'] if n else 'Selecciona tu nivel');self.lesson_status.setText((STATUS[n['status']]+' · '+display_provenance(n['provenance'])+(' · '+n['title_ru'] if n.get('title_ru') else '')) if n else 'Tu viaje por la lengua rusa')
        if n and n['kind']=='lesson':
            # Publication status remains visible; administrative provenance lives in Biblioteca.
            self.lesson_status.setText(STATUS[n['status']]+(' · '+n['title_ru'] if n.get('title_ru') else ''))
            if record:self.academy.visit(id);item.setText(1,STATUS[n['status']]+' · Consultada')
            self.loading=True
            self.tabs.setCurrentIndex(0)
            lib=Library(self.academy)
            old=self.tabs.widget(0);self.tabs.removeTab(0);old.deleteLater()
            if e and id in lib.rows:
                self.reader=Reader(lib,lib.rows[id],self,self.follow_link,self.memo)
                self.browsers[0]=self.reader
                saved=preference(self.store.db,"position."+id,{})
                target=saved.get("target",id)
                if isinstance(target,str) and target in lib.rows:self.reader.open(target)
                if self.reader.target!=target:self.lesson_status.setText(self.lesson_status.text()+" · Destino anterior no disponible")
                elif saved.get("revision") and saved["revision"]!=lib.rows[target]["revision"]:self.lesson_status.setText(self.lesson_status.text()+" · Revisión actualizada")
                exercises=len(lib.sub(e,"exercise"));tests=len(list(lib.tests(e)))
            else:
                saved={};exercises=tests=0;self.browsers[0]=QTextBrowser();self.browsers[0].setPlainText("Todavía no hay teoría publicada para esta lección.")
            self.tabs.insertTab(0,self.browsers[0],"TEORÍA")
            self.tabs.setCurrentIndex(saved.get("tab") if saved.get("tab") in (0,1,2) else 0)
            self.browsers[1].setPlainText((f"Ejercicios autorizados: {exercises}." if exercises else "Ejercicios pendientes de incorporar o activar.")+" La práctica interactiva aún no está disponible.")
            self.browsers[2].setPlainText((f"Tests con preguntas autorizadas: {tests}." if tests else "Test pendiente de contenido o activación.")+" Todavía no es posible realizarlo.")
            self.loading=False
            if record:self.memo()
            return
        self.overview.setText(e['data'].get('description','') if e else ('Elige un nivel para explorar sus módulos.' if not n else 'Pendiente de incorporar el currículo académico de Sputnik.'))
        self.card_specs=[];visits={x[0] for x in self.store.db.execute('SELECT id FROM academic_visits')};visits.update(x[0] for x in self.store.db.execute('SELECT lesson_id FROM progress WHERE visits>0') if not self.academy.historical_index())
        for r in rows:
            child=self.academy.course_children(r['id'],allrows);lessons=child if r['kind']=='module' else [l for m in child for l in self.academy.course_children(m['id'],allrows)] if r['kind']=='level' else [r]
            available=sum(x['status'] in ('partial','available') for x in lessons)
            desc= (f'{len(child)} módulos · {len(lessons)} lecciones' if r['kind']=='level' else f'{len(lessons)} lecciones' if r['kind']=='module' else f"Lección {r['sort_order']:02d}")
            if r['kind']=='lesson':
                related=[x for x in allrows if x['parent']==r['id']];ex=sum(x['kind']=='exercise' and self.academy.approved(x) for x in related);tests=sum(x['kind']=='test' and self.academy.approved(x) for x in related)
                desc+=' · '+('Teoría disponible' if available else 'Teoría pendiente')+(f' · {ex} ejercicios' if ex else '')+(f' · {tests} tests' if tests else '')+(' · Consultada' if r['id'] in visits else '')
            else:
                seen=sum(x["id"] in visits for x in lessons)
                if available:desc+=f' · {available} con material'
                if seen:desc+=f' · {seen} '+('consultada' if seen==1 else 'consultadas') 
            exams=[x['title'] for x in allrows if x['parent']==r['id'] and x['kind']=='exam' and (x['editorial']=='planned' or self.academy.approved(x))]
            if exams:desc+=' · Examen previsto'
            if not child and r['kind']=='level':desc='Sin módulos incorporados'
            self.card_specs.append(((f"Módulo {r['sort_order']:02d} · " if r['kind']=='module' else '')+r['title'],r.get('title_ru',''),desc,STATUS[r['status']],lambda checked=False,x=r['id']:self.open_course(x),r['kind']))
        if id:
            for x in allrows:
                if x['parent']==id and x['kind'] in ('exam','annex') and (x['editorial']=='planned' or self.academy.approved(x)):
                    self.card_specs.append((x['title'],x['title_ru'],tr(x['kind']),tr(x['editorial']),lambda checked=False,e=x:self.show_planned(e),x['kind']))
        self.render_course_cards()

    def columns(self):
        return max(1,min(3 if self.current_course is None else 4,self.course_scroll.viewport().width()//228))
    def render_course_cards(self):
        self.clear_layout(self.course_grid);
        for row in range(self.course_grid.rowCount()):self.course_grid.setRowStretch(row,0)
        for col in range(self.course_grid.columnCount()):self.course_grid.setColumnStretch(col,0)
        width=self.course_scroll.viewport().width();cols=self.columns();self._course_cols=cols
        for i,(title,ru,desc,status,action,kind) in enumerate(getattr(self,'card_specs',[])):
            f,c=card();c.setContentsMargins(11,8,11,9);c.setSpacing(4);top=QHBoxLayout();ic=QLabel();ic.setPixmap(kind_icon(kind).pixmap(24,24));top.addWidget(ic);top.addWidget(label(({'module':'Módulo','lesson':'Lección','exam':'Evaluación','annex':'Anexo'}.get(kind,status) if status=='Planificado' else status).upper(),'eyebrow'),1);c.addLayout(top);t=label(title);t.setStyleSheet('font-weight:700;font-size:17px');c.addWidget(t)
            if ru:c.addWidget(label(ru,'subtitle'))
            c.addWidget(label(desc));c.addStretch();b=button('Consultar   →',action);b.setStyleSheet('padding:6px;background:'+('#A33D32' if kind=='exam' else '#386D59' if kind=='annex' else '#142D40')+';');c.addWidget(b);self.course_grid.addWidget(f,i//cols,i%cols)
        if not getattr(self,'card_specs',[]):self.course_grid.addWidget(label('No hay apartados disponibles todavía.'),0,0)
        for col in range(cols):self.course_grid.setColumnStretch(col,1)
        self.course_grid.setRowStretch((len(getattr(self,'card_specs',[]))+cols-1)//cols,1)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'course_scroll') and hasattr(self,'card_specs') and self.course_scroll.isVisible() and self.columns()!=getattr(self,'_course_cols',0):self.render_course_cards()

    def show_planned(self,e):
        notify(self,e['title'],tr(e['kind'])+' · '+tr(e['editorial'])+'\n'+e['data'].get('description','')+('\nConsulta curricular. Aún no se puede realizar esta evaluación.' if e['kind']=='exam' else '\nAnexo previsto. Su contenido se incorporará cuando esté disponible.'))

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

    def demonstration(self):
        lib=Library(self.academy,"demo")
        if not lib.lessons:notify(self,"Demostración","Importa primero un paquete técnico de demostración.");return
        names=[str(i+1)+" · "+x["title"] for i,x in enumerate(lib.lessons)]
        name,ok=ask_item(self,"Visor técnico","Selecciona la lección de prueba",names)
        if not ok:return
        d=QDialog(self);d.setWindowTitle("Sputnik · Demostración aislada");d.resize(min(1080,self.width()),min(740,self.height()))
        v=QVBoxLayout(d);v.addWidget(label("DEMOSTRACIÓN TÉCNICA   /   Sin progreso ni contenido oficial","eyebrow"))
        history=[]
        back=button("Volver",lambda:previous());v.addWidget(back,0,Qt.AlignmentFlag.AlignLeft)
        def previous():
            r=v.itemAt(2).widget()
            if r.showing_bibliography:r.open(r.target)
            elif r.back:r.open(r.back.pop())
            elif history:show(*history.pop())
            else:d.reject()
        def follow(lid,key):
            r=v.itemAt(2).widget();history.append((r.lesson["id"],r.target));show(lid,key)
        def show(lid,key):
            if v.count()>2:
                old=v.takeAt(2).widget();old.hide();old.deleteLater()
            r=Reader(lib,lib.rows[lid],d,follow);v.addWidget(r,1);r.open(key)
        lid=lib.lessons[names.index(name)]["id"];show(lid,lid);d.exec()

    def build_library(self):
        w,v=page();v.addWidget(label('ADMINISTRACIÓN','eyebrow'));v.addWidget(label('Biblioteca académica','title'));v.addWidget(label('Organiza los currículos y materiales. Las pruebas técnicas permanecen separadas del curso.','subtitle'))
        v.addWidget(button('Abrir visor de demostración',self.demonstration),0,Qt.AlignmentFlag.AlignLeft);self.library_tabs=QTabWidget();self.library_tabs.setObjectName('libraryTabs');v.addWidget(self.library_tabs,1)
        content=QWidget();cv=QVBoxLayout(content);filters=QHBoxLayout();self.lib_search=QLineEdit();self.lib_search.setPlaceholderText('Buscar título, ID, ruta, fecha o revisión…');cv.addWidget(self.lib_search)
        self.lib_scope=QComboBox();self.lib_type=QComboBox();self.lib_state=QComboBox();self.lib_scope.setAccessibleName('Ámbito');self.lib_type.setAccessibleName('Tipo de contenido');self.lib_state.setAccessibleName('Estado editorial')
        for combo,caption,values in [(self.lib_scope,'Ámbito',['course','demo']),(self.lib_type,'Tipo de contenido',['curriculum','level','module','lesson','objective','section','block','exercise','question','test','exam','annex','resource','reference','lexeme']),(self.lib_state,'Estado editorial',['planned','draft','pending_review','reviewed','published','technical_fixture','archived'])]:
            combo.addItem('Todos',None)
            for k in values:combo.addItem(tr(k),k)
            col=QVBoxLayout();col.addWidget(label(caption));col.addWidget(combo);filters.addLayout(col,1)
        reset=button('Limpiar',self.clear_filters);reset.setObjectName('secondary');filters.addWidget(reset,alignment=Qt.AlignmentFlag.AlignBottom);cv.addLayout(filters)
        self.inventory=QCheckBox('Inventario avanzado');self.inventory.toggled.connect(self.refresh_library);cv.addWidget(self.inventory)
        split=QSplitter(Qt.Orientation.Horizontal);self.lib_tree=QTreeWidget();self.lib_tree.setHeaderLabels(['Elemento','Tipo','Estado','Rev.']);self.lib_tree.setColumnWidth(0,240);self.lib_tree.setAlternatingRowColors(True);self.lib_tree.setWordWrap(True);split.addWidget(self.lib_tree)
        details=QWidget();dv=QVBoxLayout(details);dv.setContentsMargins(0,0,0,0);self.lib_route=label('','subtitle');dv.addWidget(self.lib_route);self.lib_detail=QTextBrowser();self.lib_detail.setOpenLinks(False);self.lib_detail.setOpenExternalLinks(False);dv.addWidget(self.lib_detail,1)
        self.material_tabs=QTabWidget();self.material_browsers=[]
        for title in ('TEORÍA','EJERCICIOS','TESTS'):
            browser=QTextBrowser();browser.setOpenLinks(False);browser.setOpenExternalLinks(False);self.material_browsers.append(browser);self.material_tabs.addTab(browser,title)
        dv.addWidget(self.material_tabs,1);self.material_tabs.hide();split.addWidget(details);split.setSizes([470,420]);cv.addWidget(split,1);self.lib_tree.currentItemChanged.connect(self.library_selected)
        buttons=QHBoxLayout();buttons.addWidget(button('Importar contenido',self.start_import));self.create_button=QPushButton('Crear contenido');self.create_button.setObjectName('secondary');self.create_menu=QMenu(self.create_button);self.create_button.setMenu(self.create_menu);buttons.addWidget(self.create_button);self.more_button=QPushButton('Más acciones');self.more_button.setObjectName('secondary');self.more_menu=QMenu(self.more_button);self.more_button.setMenu(self.more_menu);buttons.addWidget(self.more_button);buttons.addStretch();cv.addLayout(buttons);self.library_tabs.addTab(scroll(content),'Contenido')
        for signal in (self.lib_search.textChanged,self.lib_scope.currentIndexChanged,self.lib_type.currentIndexChanged,self.lib_state.currentIndexChanged):signal.connect(self.refresh_library)
        imp,iv=page();iv.addWidget(label('IMPORTACIÓN SEGURA','eyebrow'));iv.addWidget(label('Incorporar paquetes Sputnik','title'));iv.addWidget(label('Selecciona uno o varios paquetes. Comprueba los cambios antes de confirmar. Si uno falla, el lote no se aplica.'));iv.addWidget(button('Seleccionar paquetes .sputnik',self.start_import));iv.addWidget(button('Recuperar borrador Word (.docx)',self.import_word));iv.addWidget(label('Los formatos históricos .most y DRAFT 2 se pueden comprobar en Configuración, pero no se incorporan automáticamente.'));self.import_result=label('Todavía no hay operaciones.');iv.addWidget(self.import_result);iv.addStretch();self.library_tabs.addTab(scroll(imp),'Importar')
        hist=QWidget();hv=QVBoxLayout(hist);self.hist_tree=QTreeWidget();self.hist_tree.setHeaderLabels(['Fecha y hora','Resultado','Paquete']);self.hist_tree.setColumnWidth(0,165);self.hist_tree.setColumnWidth(1,185);hv.addWidget(self.hist_tree,1);self.hist_detail=QPlainTextEdit();self.hist_detail.setReadOnly(True);hv.addWidget(self.hist_detail,1);self.hist_items=QCheckBox('Mostrar elementos afectados');self.hist_items.toggled.connect(lambda _:self.history_selected(self.hist_tree.currentItem()));hv.addWidget(self.hist_items);self.hist_tree.currentItemChanged.connect(self.history_selected);hist_actions=QHBoxLayout();hist_actions.addWidget(button('Exportar informe',self.export_history));hist_actions.addWidget(button('Información técnica',self.history_technical));hv.addLayout(hist_actions);self.library_tabs.addTab(hist,'Historial')
        rev=QWidget();rv=QVBoxLayout(rev);rv.addWidget(label('Selecciona un elemento de Contenido para consultar sus revisiones.'));self.rev_tree=QTreeWidget();self.rev_tree.setHeaderLabels(['Revisión','Paquete','Fecha']);self.rev_tree.setColumnWidth(0,90);self.rev_tree.setColumnWidth(1,350);rv.addWidget(self.rev_tree);self.rev_detail=QTextBrowser();self.rev_detail.setOpenLinks(False);self.rev_detail.setOpenExternalLinks(False);rv.addWidget(self.rev_detail,1);rv.addWidget(button('Información técnica de revisión',self.revision_technical));self.rev_tree.currentItemChanged.connect(self.revision_selected);self.library_tabs.addTab(rev,'Revisiones');arch,av=page();av.addWidget(label('Contenido archivado y archivo histórico (solo consulta).'));self.legacy_browser=QTextBrowser();self.legacy_browser.setOpenLinks(False);av.addWidget(self.legacy_browser,1);self.library_tabs.addTab(scroll(arch),'Archivo');self.stack.addWidget(scroll(w))
    def clear_filters(self):
        for combo in (self.lib_scope,self.lib_type,self.lib_state):combo.setCurrentIndex(0)
        self.lib_search.clear();self.refresh_library()

    def selected_entry(self):
        item=self.lib_tree.currentItem();key=item.data(0,Qt.ItemDataRole.UserRole) if item else None
        return self.academy.entry(key[1],key[0]) if key else None

    def refresh_library(self,*_):
        if not hasattr(self,'lib_tree'):return
        selected=self.selected_entry();expanded=set()
        def remember(item):
            key=item.data(0,Qt.ItemDataRole.UserRole)
            if key and item.isExpanded():expanded.add(tuple(key))
            for i in range(item.childCount()):remember(item.child(i))
        for i in range(self.lib_tree.topLevelItemCount()):remember(self.lib_tree.topLevelItem(i))
        self.lib_tree.blockSignals(True);self.lib_tree.clear();self.rev_tree.clear();self.material_tabs.hide();self.lib_route.clear();self.lib_detail.setPlainText('Selecciona un elemento para consultar sus datos.')
        rows=self.academy.entries(archived=True);idx=index_rows(rows);matches=filtered(rows,self.lib_scope.currentData(),self.lib_type.currentData(),self.lib_state.currentData(),self.lib_search.text());advanced=self.inventory.isChecked();self.lib_tree.setHeaderLabels(['Elemento','Tipo','Estado','Rev.','Identificador','Fecha','Destino'] if advanced else ['Elemento','Tipo','Estado','Rev.']);self.lib_tree.setColumnCount(7 if advanced else 4)
        if not advanced and self.lib_state.currentData()!='archived' and not self.lib_search.text():matches=[e for e in matches if not e['archived']]
        keys={(e['_scope'],e['id']) for e in matches};items={}
        def add(e):
            key=(e['_scope'],e['id'])
            if key in items:return items[key]
            parent=idx.get((e['_scope'],e['parent']));pit=add(parent) if parent and not self.inventory.isChecked() else None
            name=('PRUEBA · ' if e['_scope']=='demo' and not pit else '')+e['title'];item=QTreeWidgetItem([name,tr(e['kind']),tr('archived' if e['archived'] else e['editorial']),str(e['revision'])]+([e['id'],e['_date'],route(e,idx)] if advanced else []));item.setIcon(0,kind_icon(e['kind']));item.setToolTip(0,route(e,idx)+'\n'+e['id']);
            for col in range(1,item.columnCount()):item.setToolTip(col,item.text(col))
            item.setData(0,Qt.ItemDataRole.UserRole,key);items[key]=item
            if pit:
                group={'objective':'Objetivos','section':'TEORÍA','exercise':'EJERCICIOS','test':'TESTS','question':'TESTS','annex':'Anexos','lexeme':'Vocabulario','resource':'Recursos','reference':'Referencias'}.get(e['kind'])
                if group and parent['kind'] in ('lesson','level'):
                    gkey=(key[0],parent['id'],group);g=items.get(gkey)
                    if not g:g=QTreeWidgetItem([group,'','','']);pit.addChild(g);items[gkey]=g
                    g.addChild(item)
                else:pit.addChild(item)
            else:self.lib_tree.addTopLevelItem(item)
            if key in expanded or (not expanded and e['kind'] in ('curriculum','level')) or (self.lib_search.text() and parent):item.setExpanded(True)
            return item
        for e in matches:add(e)
        if self.lib_search.text() or any(c.currentData() for c in (self.lib_scope,self.lib_type,self.lib_state)):self.lib_tree.expandAll()
        if selected:
            item=items.get((selected['_scope'],selected['id']))
            if item:self.lib_tree.setCurrentItem(item)
        self.lib_tree.blockSignals(False);self.library_selected(self.lib_tree.currentItem());
        if not matches:self.lib_detail.setPlainText('No hay elementos que coincidan con los filtros. Prueba a limpiar la búsqueda.')
        old=self.store.db.execute('SELECT c.*,p.visits FROM curriculum c LEFT JOIN progress p ON p.lesson_id=c.id ORDER BY c.kind,c.sort_order,c.id').fetchall()
        archived=[e for e in rows if e['archived']];html='<h2>Contenido archivado del curso y demostración</h2>'+(''.join('<p>'+escape(route(e,idx))+' · '+tr(e['kind'])+' · revisión '+str(e['revision'])+' · '+escape(e['_date'])+'<br>'+escape(e['reason'])+'</p>' for e in archived) if archived else '<p>No hay elementos archivados.</p>')
        html+='<h2>Archivo histórico MOST</h2>'+(''.join('<p>'+escape(r['title'])+' · consultas históricas: '+str(r['visits'] or 0)+'</p>' for r in old if r['kind']!='level') if self.academy.historical_index() else '<p>No hay un índice histórico que archivar.</p>');self.legacy_browser.setHtml(html)
        self.hist_tree.clear();self.hist_detail.clear()
        for h in self.academy.history():
            data=json.loads(h['details']);title=' / '.join(r['title'] for r in data) if isinstance(data,list) else ', '.join(data.get('files',[])) or 'Operación local';item=QTreeWidgetItem([h['created_at'],tr(h['result']),title]);item.setToolTip(2,title);item.setData(0,Qt.ItemDataRole.UserRole,h);self.hist_tree.addTopLevelItem(item)

    def library_selected(self,item,previous=None):
        self.rev_tree.clear();self.rev_detail.clear();self.material_tabs.hide();e=self.selected_entry();self.create_menu.clear();self.more_menu.clear()
        if not e:self.create_menu.addAction('Nuevo currículo',lambda:self.new_draft(root=True))
        self.create_button.setEnabled(bool(allowed_kinds(e)))
        for kind in allowed_kinds(e):
            if kind!='curriculum':self.create_menu.addAction('Añadir '+tr(kind).lower(),lambda checked=False,k=kind:self.new_draft(kind=k))
        self.more_menu.addAction('Quitar selección',lambda:self.lib_tree.setCurrentItem(None))
        if not e:
            self.lib_route.clear();self.lib_detail.setPlainText('Selecciona un elemento para consultar sus datos.');return
        for title,fn,enabled in [('Editar contenido',self.edit_draft,not e['archived'] and e['kind']!='resource'),('Consultar revisiones',lambda:self.library_tabs.setCurrentIndex(3),True),('Autorizar acceso al alumno',self.authorize_entry,e['_scope']=='course' and e['editorial']=='published' and not e['archived']),('Archivar',self.archive_entry,not e['archived'])]:
            action=self.more_menu.addAction(title,fn);action.setEnabled(enabled)
        rows=self.academy.entries(archived=True);idx=index_rows(rows);self.lib_route.setText(route(e,idx));self.lib_detail.setHtml(render_entity(e,idx));
        if e['kind']=='lesson':
            self.material_tabs.show()
            for browser,entries,title in zip(self.material_browsers,groups(e,rows),('Teoría','Ejercicios','Tests')):
                summary=(f" · {sum(x['kind']=='test' and x['editorial']=='planned' for x in entries)} previstos · {sum(x['kind']=='question' for x in entries)} preguntas" if title=='Tests' else f" · {sum(x['kind']=='exercise' for x in entries)} actividades" if title=='Ejercicios' else '')
                browser.setHtml('<h3>'+title+' · '+str(len(entries))+' elementos'+summary+'</h3>'+(''.join('<p><b>'+escape(x['title'])+'</b> · '+tr(x['kind'])+' · '+tr(x['editorial'])+' · revisión '+str(x['revision'])+'</p>' for x in entries) if entries else '<p>Material pendiente de incorporar.</p>'))
        for r in self.academy.revisions(e['_scope'],e['id']):
            it=QTreeWidgetItem([str(r['revision']),r['package_id']+' r'+str(r['package_revision']),r['created_at']]);it.setData(0,Qt.ItemDataRole.UserRole,r);self.rev_tree.addTopLevelItem(it)

    def revision_selected(self,item,previous=None):
        if item:
            r=item.data(0,Qt.ItemDataRole.UserRole);self.rev_detail.setHtml(render_entity(json.loads(r['payload']),index_rows(self.academy.entries(archived=True)),r['scope']))
    def revision_technical(self):
        item=self.rev_tree.currentItem()
        if item:self.show_details('Información técnica',json.dumps(item.data(0,Qt.ItemDataRole.UserRole),ensure_ascii=False,indent=2))
    def show_details(self,title,text):
        dlg=QDialog(self);dlg.setWindowTitle(title);dlg.resize(720,520);v=QVBoxLayout(dlg);out=QPlainTextEdit(text);out.setReadOnly(True);v.addWidget(out);v.addWidget(button('Cerrar',dlg.accept));dlg.exec()
    def history_selected(self,item,previous=None):
        if item:self.hist_detail.setPlainText(history_text(item.data(0,Qt.ItemDataRole.UserRole),include_items=self.hist_items.isChecked()))
    def history_technical(self):
        item=self.hist_tree.currentItem()
        if item:self.show_details('Información técnica de la operación',history_text(item.data(0,Qt.ItemDataRole.UserRole),True))
    def export_history(self):
        item=self.hist_tree.currentItem()
        if not item:return
        path,typ=QFileDialog.getSaveFileName(self,'Guardar informe','sputnik-operacion.txt','Texto (*.txt);;JSON técnico (*.json)')
        if path:
            try:
                h=dict(item.data(0,Qt.ItemDataRole.UserRole));h['backup']=bool(h.get('backup'));Path(path).write_text(json.dumps(h,ensure_ascii=False,indent=2) if typ.startswith('JSON') or path.endswith('.json') else history_text(h),encoding='utf-8')
            except Exception as exc:self.error(exc)
    def error(self,exc):notify(self,'Sputnik',str(exc),QMessageBox.Icon.Warning)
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
                m,c,_,_=load(p);summaries.append(f"{Path(p).name}: {m['title']} · {tr(m['scope'])} · r{m['revision']}")
            except Exception as exc:errors.append(f'{Path(p).name}: {exc}')
        if errors:
            self.academy.log('rejected',{'files':[Path(p).name for p in paths],'errors':errors});self.import_result.setText('\n'.join(summaries+errors));self.refresh_library();self.error('\n'.join(errors));return False
        try:report=self.academy.preview(paths)
        except Exception as exc:
            self.academy.log('rejected',{'files':[Path(p).name for p in paths],'error':str(exc)});self.import_result.setText(str(exc));self.refresh_library();self.error(exc);return False
        dlg=QDialog(self);dlg.setWindowTitle('Previsualizar importación');dlg.resize(850,640);dv=QVBoxLayout(dlg);dv.addWidget(label('Revisa el alcance antes de incorporar contenido.','title'));b=QTextBrowser();b.setOpenLinks(False);b.setHtml(render_report(report,{(e['_scope'],e['id']):e['title'] for e in self.academy.entries(archived=True)}));dv.addWidget(b,1);approval=QCheckBox('Autorizar para consulta básica las revisiones declaradas publicadas (solo curso real)');dv.addWidget(approval);bb=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);bb.button(QDialogButtonBox.StandardButton.Ok).setText('Confirmar importación');bb.button(QDialogButtonBox.StandardButton.Cancel).setText('Cancelar');bb.accepted.connect(dlg.accept);bb.rejected.connect(dlg.reject);dv.addWidget(bb)
        if dlg.exec()!=QDialog.DialogCode.Accepted:
            self.import_result.setText('Cancelado. No se modificaron los materiales.');self.academy.log('cancelled',{'files':[Path(p).name for p in paths]});self.refresh_library();return False
        try:
            result=self.academy.import_files(paths,approval.isChecked(),expected=report);self.import_result.setText(f"{sum(r['result']=='imported' for r in result)} paquetes incorporados · {sum(r['result']=='unchanged' for r in result)} sin cambios · {sum(len(r['added']) for r in result)} altas · {sum(len(r['updated']) for r in result)} revisiones · {sum(r['resources'] for r in result)} recursos declarados");self.refresh_after_write();notify(self,'Importación',self.import_result.text());return True
        except Exception as exc:self.import_result.setText(str(exc));self.refresh_library();self.error(exc);return False
    def local_edit(self,e,scope,operation,extra=None,blobs=None,package_manifest=None):
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'edicion-local.sputnik';m=package_manifest or manifest('local-'+uuid.uuid4().hex,'Edición local',scope=scope,operation=operation);write(p,m,[e]+(extra or []),blobs);return self.confirm_import([p])
        except Exception as exc:self.error(exc);return False
    def new_draft(self,root=False,kind=None):
        parent=None if root else self.selected_entry();scope=parent['_scope'] if parent else 'course';pid=parent['id'] if parent else None
        from .exchange import PARENTS
        kinds=allowed_kinds(parent)
        if not kinds:self.error('Selecciona un elemento que admita hijos o deselecciona para crear un currículo.');return
        if kind is None:
            if len(kinds)==1:kind=kinds[0]
            else:
                choice,ok=ask_item(self,'Nuevo borrador','Tipo de elemento',[tr(k) for k in kinds],0,False)
                if not ok:return
                kind=next(k for k in kinds if tr(k)==choice)
        if kind not in kinds:return
        e=entity(('demo-' if scope=='demo' else 'local-')+uuid.uuid4().hex,kind,pid,'Nuevo '+tr(kind).lower(),editorial='technical_fixture' if scope=='demo' else 'draft',data={'type':'paragraph','text':'Texto en preparación'} if kind=='block' else {})
        self.edit_dialog(e,scope,True)
    def edit_draft(self):
        e=self.selected_entry()
        if not e:return
        if e['archived']:self.error('No se editan elementos archivados.');return
        self.edit_dialog(e,e['_scope'],False)
    def edit_dialog(self,e,scope,new):
        e={k:v for k,v in e.items() if not k.startswith('_')};dlg=QDialog(self);dlg.resize(720,650);dlg.setWindowTitle('Crear contenido' if new else 'Editar contenido');v=QVBoxLayout(dlg)
        v.addWidget(label(tr(e['kind']),'eyebrow'));v.addWidget(label('Nuevo borrador' if new else 'Nueva revisión','title'));parent=self.academy.entry(e['parent'],scope) if e['parent'] else None;v.addWidget(label('Destino: '+(parent['title'] if parent else 'Biblioteca académica'),'subtitle'))
        tabs=QTabWidget();v.addWidget(tabs,1);formpage=QWidget();fl=QVBoxLayout(formpage);form=QFormLayout();title=QLineEdit(e['title']);title.setObjectName('editTitle');ru=QLineEdit(e['title_ru']);ru.setObjectName('editRussianTitle');order=QSpinBox();order.setRange(0,999999);order.setValue(min(e['order'],999999));reason=QLineEdit('Alta manual' if new else '');reason.setObjectName('editReason');form.addRow('Título en español',title);form.addRow('Título en ruso',ru);form.addRow('Orden',order);form.addRow('Motivo',reason)
        simple_kind=e['kind'] in ('curriculum','level','module','lesson','objective','section','annex');description=QPlainTextEdit(str(e['data'].get('description','')));description.setObjectName('editDescription');description.setMaximumHeight(90);objectives=QListWidget();objectives.setMaximumHeight(116);objectives.addItems(e['data'].get('objectives',[]));objectives.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        if simple_kind:form.addRow('Descripción',description)
        if e['kind'] in ('level','module','lesson'):
            form.addRow('Objetivos',objectives);acts=QHBoxLayout()
            def add_objective():
                value,ok=ask_text_multiline(dlg,'Añadir objetivo','Objetivo académico')
                if ok and value.strip():objectives.addItem(value.strip())
            acts.addWidget(button('Añadir objetivo',add_objective));acts.addWidget(button('Retirar seleccionados',lambda:[objectives.takeItem(objectives.row(it)) for it in objectives.selectedItems()]));form.addRow('',acts)
        prereqs=QListWidget();prereqs.setMaximumHeight(145);existing=set(e['data'].get('prerequisites',[]));seen=set();rows=self.academy.entries(scope,archived=True)
        if e['kind']=='lesson':
            for x in rows:
                if x['kind']=='lesson' and x['id']!=e['id']:
                    if x['archived'] and x['id'] not in existing:continue
                    it=QListWidgetItem(x['title']+' · '+x['id']);it.setData(Qt.ItemDataRole.UserRole,x['id']);it.setFlags(it.flags()|Qt.ItemFlag.ItemIsUserCheckable);it.setCheckState(Qt.CheckState.Checked if x['id'] in existing else Qt.CheckState.Unchecked);prereqs.addItem(it);seen.add(x['id'])
            for x in existing-seen:
                it=QListWidgetItem(x);it.setData(Qt.ItemDataRole.UserRole,x);it.setCheckState(Qt.CheckState.Checked);prereqs.addItem(it)
            form.addRow('Prerrequisitos',prereqs)
        block_text=QPlainTextEdit(str(e['data'].get('text','')));block_text.setMaximumHeight(120)
        editable_block=e['kind']=='block' and e['data'].get('type') in ('heading','paragraph','rule','exception','note','warning','summary')
        if editable_block:form.addRow('Texto del bloque',block_text)
        activity=e['kind'] in ('exercise','question');prompt=QPlainTextEdit(str(e['data'].get('prompt','')));prompt.setMaximumHeight(90);points=QLineEdit(str(e['data'].get('points',1)));objective=QComboBox();accepted=QPlainTextEdit('\n'.join(e['data'].get('accepted',[])));accepted.setMaximumHeight(95)
        if activity:
            objective.addItem('Selecciona un objetivo',None)
            for x in rows:
                if x['kind']=='objective' and x['parent']==e['parent'] and not x['archived']:objective.addItem(x['title'],x['id'])
            objective.setCurrentIndex(max(0,objective.findData(e['data'].get('objective_id'))));form.addRow('Objetivo',objective);form.addRow('Enunciado',prompt);form.addRow('Puntuación',points)
            if new or e['data'].get('type')=='written':form.addRow('Respuestas aceptadas (una por línea)',accepted)
            else:form.addRow('Modalidad',label(tr(e['data'].get('type'))+' · soluciones en Opciones avanzadas'))
        fl.addLayout(form);fl.addWidget(label('Guardar crea un borrador o una revisión. No publica ni certifica el material.'));fl.addStretch();tabs.addTab(scroll(formpage),'Edición sencilla')
        advanced=QWidget();av=QVBoxLayout(advanced);av.addWidget(label('Identificador: '+e['id']+' · revisión '+str(e['revision'])));refs=QLineEdit(', '.join(e['refs']));av.addWidget(label('Referencias a identificadores'));av.addWidget(refs);av.addWidget(label('Datos estructurados (JSON). Si modificas este contenido, se utiliza la versión avanzada y no se aplican los campos simples de datos.'));data=QPlainTextEdit(json.dumps(e['data'],ensure_ascii=False,indent=2));data.setObjectName('editAdvancedJson');av.addWidget(data,1);tabs.addTab(advanced,'Opciones avanzadas');initial_json=data.toPlainText();initial_refs=refs.text()
        bb=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel);bb.button(QDialogButtonBox.StandardButton.Save).setText('Guardar borrador');bb.button(QDialogButtonBox.StandardButton.Cancel).setText('Cancelar');bb.accepted.connect(dlg.accept);bb.rejected.connect(dlg.reject);v.addWidget(bb)
        if dlg.exec()!=QDialog.DialogCode.Accepted:return
        try:
            from .package import parse_json
            from .exchange import require
            require(bool(title.text().strip() and reason.text().strip()),'Título y motivo son obligatorios');e.update(title=title.text().strip(),title_ru=ru.text().strip(),order=order.value() if order.value()!=min(e['order'],999999) else e['order'],reason=reason.text().strip())
            if data.toPlainText()!=initial_json or refs.text()!=initial_refs:
                require(ask_question(self,'Opciones avanzadas','Se aplicarán los datos avanzados. Los cambios simples de descripción, objetivos y prerrequisitos no se aplicarán. ¿Continuar?')==QMessageBox.StandardButton.Yes,'Edición cancelada');e['data']=parse_json(data.toPlainText().encode());e['refs']=[x.strip() for x in refs.text().split(',') if x.strip()]
            else:
                desc=description.toPlainText();objs=[objectives.item(i).text() for i in range(objectives.count())];pp=[prereqs.item(i).data(Qt.ItemDataRole.UserRole) for i in range(prereqs.count()) if prereqs.item(i).checkState()==Qt.CheckState.Checked]
                # Preserve exact original order for unchanged prereqs, then append newly selected.
                pp=[x for x in e['data'].get('prerequisites',[]) if x in pp]+[x for x in pp if x not in existing]
                e=simple_edit(e,desc if simple_kind and desc!=e['data'].get('description','') else None,objs if e['kind'] in ('level','module','lesson') and objs!=e['data'].get('objectives',[]) else None,pp if e['kind']=='lesson' and pp!=e['data'].get('prerequisites',[]) else None)
            if data.toPlainText()==initial_json and refs.text()==initial_refs:
                if editable_block:e['data']['text']=block_text.toPlainText()
                if activity:
                    d=e['data'];old_obj=d.get('objective_id');obj=objective.currentData();require(obj is not None,'Selecciona un objetivo de la lección');new_points=float(points.text().replace(',','.'));d.update(prompt=prompt.toPlainText(),points=d.get('points',new_points) if d.get('points')==new_points else new_points,objective_id=obj);e['refs']=list(dict.fromkeys([x for x in e['refs'] if x!=old_obj]+[obj]));
                    if new or d.get('type')=='written':d.update(type='written',accepted=[x.strip() for x in accepted.toPlainText().splitlines() if x.strip()])
            if not new:e['revision']+=1
            e['editorial']='technical_fixture' if scope=='demo' else 'draft';e['reviews']={k:{'status':'not_started'} for k in e['reviews']}
            if e['kind']=='resource':self.error('Los recursos se revisan mediante paquetes que incluyen sus bytes.');return
            self.local_edit(e,scope,'incorporate' if new else 'update')
        except Exception as exc:self.error(exc)
    def archive_entry(self):
        e=self.selected_entry()
        if not e or e['archived']:return
        reason,ok=ask_text(self,'Archivar sin borrar','Motivo (se rechaza si hay dependencias activas)')
        if not ok or not reason.strip():return
        scope=e.pop('_scope');e={k:v for k,v in e.items() if not k.startswith('_')};e.update(archived=True,revision=e['revision']+1,reason=reason);self.local_edit(e,scope,'archive')
    def authorize_entry(self):
        e=self.selected_entry()
        if not e:return
        if ask_question(self,'Autorización editorial','¿Autorizar esta revisión declarada publicada para el alumno? Los metadatos no certifican la revisión real.')!=QMessageBox.StandardButton.Yes:return
        try:self.academy.authorize(e['_scope'],e['id'],e['revision']);self.refresh_after_write()
        except Exception as exc:self.error(exc)
    def import_word(self):
        path,_=QFileDialog.getOpenFileName(self,'Seleccionar DOCX','','Word (*.docx)')
        if not path:return
        lessons=[e for e in self.academy.entries('course') if e['kind']=='lesson']; choices=[e['title']+' · '+e['id'] for e in lessons]
        if not choices:self.error('Incorpora primero un currículo con lecciones.');return
        target,ok=ask_item(self,'Destino del borrador','Lección',choices,0,False)
        if not ok:return
        try:
            m,es,blobs,warnings=recover(path,lessons[choices.index(target)]['id']);notify(self,'Recuperación Word','\n'.join(warnings));self.local_edit(es[0],'course','extend',es[1:],blobs,m)
        except Exception as exc:self.error(exc)

    def build_settings(self):
        w,v=page(); v.addWidget(label('ADMINISTRACIÓN','eyebrow')); v.addWidget(label('Configuración','title'));tabs=QTabWidget();v.addWidget(tabs,1)
        general,gv=page();f,c=card();c.addWidget(label('Nombre del alumno (opcional)')); self.student_name=QLineEdit();row=self.store.db.execute("SELECT value FROM settings WHERE key='student_name'").fetchone();self.student_name.setText(row[0] if row else '');c.addWidget(self.student_name);c.addWidget(button('Guardar nombre',self.save_name));gv.addWidget(f);gv.addStretch();tabs.addTab(scroll(general),'General')
        st,sv=page();f,c=card();c.addWidget(label('Almacenamiento local'));p=label(str(self.store.path.parent));p.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse);c.addWidget(p);c.addWidget(label('Los datos se guardan fuera del EXE. No elimines esta carpeta al actualizar.'));c.addWidget(button('Abrir carpeta de datos',self.open_data));sv.addWidget(f)
        if (self.store.path.parent/'migration-from-most.json').exists():sv.addWidget(label('Perfil copiado de MOST. No continúes utilizando el ejecutable antiguo.'))
        sv.addStretch();tabs.addTab(scroll(st),'Almacenamiento')
        bk,bv=page();bv.addWidget(label('Copias consistentes de SQLite, incluidos recursos académicos administrados.'));bv.addWidget(button('Crear copia manual',self.make_backup));bv.addWidget(button('Consultar copias',self.open_backups));bv.addWidget(button('Restaurar copia',self.restore_backup));self.backup_status=label('');bv.addWidget(self.backup_status);bv.addStretch();tabs.addTab(scroll(bk),'Copias de seguridad')
        tabs.addTab(self.build_technical(),'Herramientas técnicas');about,av=page();f,c=card();c.addWidget(label(VERSION));c.addWidget(label('SQLite · esquema 3 · formato '+FORMAT_VERSION));c.addWidget(label('Modo local, sin conexión. Formatos históricos disponibles para validación.'));av.addWidget(f);av.addStretch();tabs.addTab(scroll(about),'Acerca de');self.stack.addWidget(scroll(w))
    def save_name(self):
        with self.store.transaction() as db:db.execute("INSERT INTO settings VALUES('student_name',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(self.student_name.text(),))
        notify(self,'Configuración','Nombre guardado.')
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
        if ask_question(self,'Restaurar copia',f"¿Restaurar {Path(path).name}?\nEsquema: {info['schema']} · Fecha: {info['modified']} · Tamaño: {info['size']} bytes.\nSe conservará una copia del estado actual.")!=QMessageBox.StandardButton.Yes:return
        try:
            before=restore(self.store,path);self.backup_status.setText('Restauración correcta. Copia anterior: '+str(before));row=self.store.db.execute("SELECT value FROM settings WHERE key='student_name'").fetchone();self.student_name.setText(row[0] if row else '');self.refresh_after_write()
        except Exception as exc:self.error(exc)

    def open_data(self):
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.path.parent))): notify(self,'Carpeta de datos','No se pudo abrir la carpeta.',QMessageBox.Icon.Warning)

def main():
    if sys.platform=='win32':
        # Stable taskbar identity, independent of temporary onefile path.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('SPUTNIK.Academia')
    app=QApplication(sys.argv); app.setApplicationName('SPUTNIK'); app.setApplicationDisplayName('СПУТНИК — Academia de Lengua Rusa'); app.setApplicationVersion('0.1 BLOCK 03 FIX03'); app.setFont(QFont('Segoe UI',10)); app.setWindowIcon(QIcon(str(BASE/'assets'/'sputnik.ico')))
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
                from .word import build
                lib=Library(a,'demo')
                with tempfile.TemporaryDirectory() as td:
                    build(lib,[lib.lessons[0]['id']]).save(Path(td)/'prueba.docx')
            from PySide6.QtCore import QTimer
            QTimer.singleShot(500,app.quit)
        return app.exec()
    except Exception as exc:
        if '--smoke-test' in sys.argv: print(str(exc),file=sys.stderr)
        else: notify(None,'СПУТНИК — error de inicio',str(exc),QMessageBox.Icon.Critical)
        return 1
    finally:
        if store:store.close()
        if lock and lock.isLocked():lock.unlock()
