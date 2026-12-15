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
    win.tree.setCurrentItem(win.items['a1-l03'])
    assert 'быть' in win.lesson_title.text()
    assert [win.tabs.tabText(i) for i in range(win.tabs.count())]==['TEORÍA','EJERCICIOS','TEST']
    win.nav[0].click(); assert win.metric_labels[1].text()=='1' and win.metric_labels[2].text()=='0'
    assert 'быть' in win.home_last.text()
    win.resume.click(); assert win.stack.currentIndex()==1
    win.nav[2].click(); assert win.stack.currentIndex()==2
    assert win.store.stats()['visited']==1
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
