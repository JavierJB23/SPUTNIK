import os
import pytest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
if os.environ.get('SPUTNIK_REQUIRE_QT') == '1':
    import PySide6
else:
    pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication
from sputnik.app import Window
from sputnik.storage import Store
from sputnik.paths import BASE
LEGACY=BASE/"assets"/"legacy_curriculum.json"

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
    assert win.home_logo.pixmap().toImage()==brand_pixmap('sputnik-logo.png',286,240).toImage()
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
    assert win.home_logo.width()>=250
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
        w.navigate(2);assert w.library_tabs.tabText(0)=='Contenido';assert w.lib_tree.topLevelItemCount()==155
        w.lib_search.setText('a1-official-l01');assert w.lib_tree.topLevelItemCount()>0
    finally:w.close();s.close()


def test_block02_demo_and_history(app,tmp_path):
    s=Store(tmp_path/'current.sqlite3');w=Window(s);w.show();app.processEvents()
    try:
        p=BASE.parent/'examples'/'block02'/'01-leccion-tecnica.sputnik';w.academy.import_files([p]);w.refresh_after_write();w.navigate(2);assert w.lib_tree.topLevelItemCount()==10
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
