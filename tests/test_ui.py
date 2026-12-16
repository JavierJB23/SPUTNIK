import os
import pytest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
if os.environ.get('SPUTNIK_REQUIRE_QT') == '1':
    import PySide6
else:
    pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from sputnik.app import Window
from sputnik.storage import Store
from sputnik.paths import BASE
LEGACY=BASE/"assets"/"legacy_curriculum.json"

def capture(widget,name,app):
    directory=os.environ.get('SPUTNIK_CAPTURE_DIR')
    if directory:
        from pathlib import Path
        path=Path(directory);path.mkdir(parents=True,exist_ok=True);app.processEvents();assert widget.grab().save(str(path/(name+'.png')))

@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])

@pytest.fixture
def win(app,tmp_path):
    s=Store(tmp_path/'most.sqlite3',seed_file=LEGACY); w=Window(s); w.show(); app.processEvents()
    yield w
    w.close(); app.processEvents(); s.close()

def test_navigation(win):
    assert win.stack.currentIndex()==0
    win.nav[1].click(); assert win.stack.currentIndex()==1
    assert 'a1-l03' not in win.items # old Word index is archived, not the new A1
    win.tree.setCurrentItem(win.items['level-a1']); assert not win.tabs.isVisible()
    assert [win.tabs.tabText(i) for i in range(win.tabs.count())]==['TEORÍA','EJERCICIOS','TEST']
    win.store.visit('a1-l03') # historic record retained, never counted in the new course
    win.nav[0].click(); assert win.metric_labels[1].text()=='0' and win.metric_labels[2].text()=='0'
    assert 'Pendiente de incorporar' in win.home_last.text()
    win.resume.click(); assert win.stack.currentIndex()==1
    win.nav[2].click(); assert win.stack.currentIndex()==2
    assert 'быть' in win.legacy_browser.toPlainText() and win.store.stats()['visited']==1
    win.nav[3].click(); assert win.stack.currentIndex()==3

def test_demo_unicode(win):
    b=win.demo_tabs.widget(0)
    assert 'Москва́' in b.toPlainText() and 'Ё' in b.toPlainText()
    assert win.store.stats()['imported']==0

def test_smaller_window(win,app):
    win.resize(900,600); app.processEvents()
    for i in range(4):
        win.navigate(i); app.processEvents(); assert win.stack.currentWidget().isVisible()

@pytest.mark.parametrize('n',[0,1,2,3,4,7])
def test_alternate_curriculum_ui(app,tmp_path,n):
    # Build unrelated identifiers and reverse order directly in SQLite.
    from test_fix01 import alternate
    s=Store(tmp_path/'alt.sqlite3'); alternate(s,n); w=Window(s); w.show(); app.processEvents()
    try:
        assert w.tree.topLevelItemCount()==2
        assert w.tree.topLevelItem(0).text(0)=='Ё empty-root'
        root=w.items['alt-root']; assert root.childCount()==n
        for i in range(n): assert root.child(i).data(0,256)==f'unit-{n-1-i}'
        w.navigate(1); w.tree.setCurrentItem(root); assert s.stats()['visited']==0
        if n>=2:
            w.tree.setCurrentItem(w.items['item-1-0']); assert s.stats()['visited']==1
            assert [w.tabs.tabText(i) for i in range(w.tabs.count())]==['TEORÍA','EJERCICIOS','TEST']; assert s.stats()['completed']==0
            w.navigate(0); w.resume.click(); assert w.tree.currentItem()==w.items['item-1-0']
    finally:w.close(); app.processEvents(); s.close()


def test_empty_ui(app,tmp_path):
    from test_fix01 import alternate
    s=Store(tmp_path/'empty.sqlite3'); alternate(s,0,True); w=Window(s)
    try: assert w.tree.topLevelItemCount()==0; w.resume.click(); assert w.stack.currentIndex()==1; assert s.stats()['visited']==0
    finally:w.close();s.close()


def test_new_brand_ui(app,tmp_path):
    s=Store(tmp_path/'fresh.sqlite3');w=Window(s)
    try: assert 'СПУТНИК' in w.windowTitle();assert not w.windowIcon().isNull();assert w.tree.topLevelItemCount()==6;assert w.metric_labels[0].text()=='0';assert w.metric_labels[1].text()=='0'
    finally:w.close();s.close()


def test_official_brand_widgets(win,app):
    from PySide6.QtWidgets import QLabel
    from PySide6.QtGui import QPixmap,QIcon
    assert not win.home_logo.pixmap().isNull()
    assert win.home_logo.pixmap().devicePixelRatio()==2.0
    side=win.findChild(QLabel,'sidebarOfficialIcon');assert side and not side.pixmap().isNull()
    assert side.pixmap().devicePixelRatio()==2.0
    from sputnik.app import brand_pixmap
    assert win.home_logo.pixmap().toImage()==brand_pixmap('sputnik-logo.png',220,168).toImage()
    assert side.pixmap().toImage()==brand_pixmap('sputnik-icon.png',112,112).toImage()
    assert not win.windowIcon().pixmap(32,32).isNull()
    assert win.findChild(QLabel,'brand') is None


@pytest.mark.parametrize('name',['sputnik-logo','sputnik-icon'])
def test_load_official_svg_png(app,name):
    from PySide6.QtGui import QPixmap,QImage
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QPainter
    p=QPixmap(str(BASE/'assets'/f'{name}.png'));assert not p.isNull()
    r=QSvgRenderer(str(BASE/'assets'/f'{name}.svg'));assert r.isValid() and r.defaultSize()==p.size()
    im=QImage(p.size(),QImage.Format.Format_ARGB32);im.fill(0);paint=QPainter(im);r.render(paint);paint.end()
    assert im.pixelColor(im.width()//2,im.height()//2).alpha()>0


@pytest.mark.parametrize('width,height',[(780,520),(900,600),(1240,800)])
def test_brand_layout(win,app,width,height):
    win.resize(width,height);app.processEvents()
    win.navigate(0);app.processEvents();assert win.home_logo.isVisible()
    assert win.home_logo.pixmap().deviceIndependentSize().width()>=180
    for i in range(4):
        win.navigate(i);app.processEvents();assert win.stack.currentWidget().isVisible()


def test_current_curriculum_message(app,tmp_path):
    s=Store(tmp_path/'old.sqlite3')
    with s.transaction() as db:db.execute("UPDATE node_revisions SET provenance='Nuevo currículo A1 pendiente de aprobación.' WHERE node_id='level-a1'")
    w=Window(s)
    try:
        assert 'Pendiente de incorporar' in w.home_last.text();w.navigate(1);w.tree.setCurrentItem(w.items['level-a1'])
        assert 'Pendiente de incorporar' in w.lesson_status.text()
        assert s.node('level-a1')['provenance']=='Nuevo currículo A1 pendiente de aprobación.'
        assert s.stats()['visited']==0
    finally:w.close();s.close()

# Additional mandatory Qt tests for the real BLOCK 02 surfaces.
def test_block02_curriculum_and_library(app,tmp_path):
    from sputnik.academic import Academy
    s=Store(tmp_path/'current.sqlite3');w=Window(s);w.show();app.processEvents()
    try:
        p=BASE.parent/'examples'/'block02'/'SPUTNIK_CURRICULO_A1_v1.1.sputnik';w.academy.import_files([p]);w.refresh_after_write();w.navigate(1)
        root=w.items['a1-official'];assert root.childCount()==8;assert sum(root.child(i).childCount() for i in range(8))==32
        w.tree.setCurrentItem(root);app.processEvents();assert not w.tabs.isVisible() and w.overview.isVisible()
        w.tree.setCurrentItem(w.items['a1-official-l01']);app.processEvents();assert w.tabs.isVisible();assert 'Objetivos' in w.browsers[0].toPlainText();assert 'Todavía no hay teoría publicada' in w.browsers[0].toPlainText()
        w.navigate(0);assert [v.text() for v in w.metric_labels]==['32','1','0','0']
        w.navigate(2);assert w.library_tabs.tabText(0)=='Contenido';assert w.lib_tree.topLevelItemCount()==1;w.inventory.setChecked(True);assert w.lib_tree.topLevelItemCount()==155
        w.lib_search.setText('a1-official-l01');assert w.lib_tree.topLevelItemCount()>0
    finally:w.close();s.close()


def test_block02_demo_and_history(app,tmp_path):
    s=Store(tmp_path/'current.sqlite3');w=Window(s);w.show();app.processEvents()
    try:
        p=BASE.parent/'examples'/'block02'/'01-leccion-tecnica.sputnik';w.academy.import_files([p]);w.refresh_after_write();w.navigate(2);assert w.lib_tree.topLevelItemCount()==1;w.inventory.setChecked(True);assert w.lib_tree.topLevelItemCount()==10
        w.lib_scope.setCurrentText('Curso');assert w.lib_tree.topLevelItemCount()==0;w.lib_scope.setCurrentText('Demostración');assert w.lib_tree.topLevelItemCount()==10
        w.lib_tree.setCurrentItem(w.lib_tree.topLevelItem(0));assert w.rev_tree.topLevelItemCount()==1
        w.library_tabs.setCurrentIndex(2);assert w.hist_tree.topLevelItemCount()==1
        w.navigate(0);assert w.metric_labels[0].text()=='0'
    finally:w.close();s.close()


def test_block02_validation_moved(win):
    win.navigate(3);assert 'Biblioteca' in win.nav[2].text();assert win.demo_tabs.count()==3;assert win.windowTitle()=='СПУТНИК — Academia de Lengua Rusa'


@pytest.mark.parametrize('width,height',[(780,520),(900,600),(1240,800)])
def test_block02_layout(win,app,width,height):
    win.resize(width,height);app.processEvents()
    for i in range(4):
        win.navigate(i);app.processEvents();assert win.stack.currentWidget().isVisible()
    assert all(not b.icon().isNull() for b in win.nav)

# FIX02: visual routes, hierarchy, Spanish labels, and persisted curriculum.
def test_fix02_card_navigation_and_materials(app,tmp_path):
    s=Store(tmp_path/'official.sqlite3');w=Window(s);w.show();app.processEvents()
    try:
        p=BASE.parent/'examples'/'block02'/'SPUTNIK_CURRICULO_A1_v1.1.sputnik';w.academy.import_files([p]);w.refresh_after_write();capture(w,'01-inicio',app);w.navigate(1);app.processEvents()
        assert len(w.card_specs)==6 and not w.quick_tree.isChecked();capture(w,'02-niveles',app)
        w.open_course('a1-official');assert len(w.card_specs)==17;capture(w,'03-nivel-a1',app) # 8 modules, final exam, 8 annexes
        mod=w.academy.course_children('a1-official')[0];w.open_course(mod['id']);assert len(w.card_specs)==5;capture(w,'04-modulo',app)
        w.open_course('a1-official-l01');assert w.tabs.isVisible() and w.academy.stats()['visited']==1;capture(w,'05-leccion',app)
        w.navigate(2);w.navigate(1);assert w.current_course=='a1-official-l01'
        w.navigate(2);assert w.lib_scope.itemData(1)=='course' and w.lib_scope.itemText(1)=='Curso';assert w.lib_type.findText('Lección')>=0
        w.lib_search.setText('El alfabeto cirílico');assert w.lib_tree.topLevelItemCount()==1;capture(w,'06-biblioteca',app)
        w.inventory.setChecked(True);items=w.lib_tree.findItems('El alfabeto cirílico',Qt.MatchFlag.MatchExactly,0);assert items;w.lib_tree.setCurrentItem(items[0]);assert w.material_tabs.count()==3;capture(w,'07-inventario',app)
        assert 'Objetivos' in w.lib_detail.toPlainText();assert 'Test de lección' in w.material_browsers[2].toPlainText()
        w.library_tabs.setCurrentIndex(2);w.hist_tree.setCurrentItem(w.hist_tree.topLevelItem(0));assert 'Lección: 32' in w.hist_detail.toPlainText();assert '"added"' not in w.hist_detail.toPlainText();capture(w,'08-historial',app)
        assert len(w.academy.entries())==155
    finally:w.close();s.close()

@pytest.mark.parametrize('width,height',[(780,520),(900,600),(1240,800)])
def test_fix02_accessible_controls(win,app,width,height):
    win.resize(width,height);app.processEvents();win.navigate(0);app.processEvents();home=win.stack.currentWidget();assert win.resume.isEnabled();home.ensureWidgetVisible(win.resume);app.processEvents();assert home.viewport().rect().intersects(win.resume.rect().translated(win.resume.mapTo(home.viewport(),win.resume.rect().topLeft())))
    win.navigate(2);app.processEvents();assert win.lib_scope.isEnabled();win.lib_scope.showPopup();app.processEvents();assert win.lib_scope.view().isVisible();capture(win.lib_scope.view(),'10-desplegable-'+str(width),app);win.lib_scope.hidePopup()
    assert win.create_button.isEnabled() and win.more_button.isEnabled()

def test_fix02_simple_editor_preserves_data(app,tmp_path,monkeypatch):
    import copy
    from PySide6.QtWidgets import QDialog,QLineEdit,QTabWidget
    s=Store(tmp_path/'edit.sqlite3');w=Window(s);p=BASE.parent/'examples'/'block02'/'SPUTNIK_CURRICULO_A1_v1.1.sputnik';w.academy.import_files([p]);original=w.academy.entry('a1-official-l01');captured=[]
    try:
        def edit(dialog):
            tabs=dialog.findChild(QTabWidget);assert tabs.currentIndex()==0 and tabs.tabText(1)=='Opciones avanzadas';dialog.show();capture(dialog,'11-editor-sencillo',app);tabs.setCurrentIndex(1);capture(dialog,'12-editor-avanzado',app);tabs.setCurrentIndex(0)
            dialog.findChild(QLineEdit,'editTitle').setText('Título de prueba')
            dialog.findChild(QLineEdit,'editReason').setText('Regresión sin publicar');dialog.hide()
            return QDialog.DialogCode.Accepted
        monkeypatch.setattr(QDialog,'exec',edit);monkeypatch.setattr(w,'local_edit',lambda e,scope,op:captured.append((copy.deepcopy(e),scope,op)))
        w.edit_dialog(original,'course',False);assert len(captured)==1;edited,scope,operation=captured[0]
        assert edited['id']==original['id'] and edited['revision']==2 and edited['editorial']=='draft'
        assert edited['data']==original['data'] and edited['refs']==original['refs'];assert w.academy.entry(original['id'])==original
    finally:w.close();s.close()

def test_fix02_context_menu_and_revision(app,tmp_path):
    s=Store(tmp_path/'context.sqlite3');w=Window(s);w.show();app.processEvents()
    try:
        p=BASE.parent/'examples'/'block02'/'SPUTNIK_CURRICULO_A1_v1.1.sputnik';w.academy.import_files([p]);w.refresh_after_write();w.navigate(2)
        w.lib_tree.setCurrentItem(None);w.library_selected(None);assert [a.text() for a in w.create_menu.actions()]==['Nuevo currículo']
        w.inventory.setChecked(True);items=w.lib_tree.findItems('El alfabeto cirílico',Qt.MatchFlag.MatchExactly,0);w.lib_tree.setCurrentItem(items[0]);assert 'Añadir sección teórica' in [a.text() for a in w.create_menu.actions()]
        assert 'Nuevo currículo' not in [a.text() for a in w.create_menu.actions()]
        w.rev_tree.setCurrentItem(w.rev_tree.topLevelItem(0));assert 'Revisión lingüística' in w.rev_detail.toPlainText() and 'not_started' not in w.rev_detail.toPlainText();w.library_tabs.setCurrentIndex(3);capture(w,'09-revisiones',app)
        assert not next(a for a in w.more_menu.actions() if a.text()=='Autorizar acceso al alumno').isEnabled()
    finally:w.close();s.close()
