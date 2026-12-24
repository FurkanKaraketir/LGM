#include "mainwindow.h"
#include "detail.h"

#include <QAction>
#include <QDockWidget>
#include <QScreen>
#include <QSettings>
#include <QSignalBlocker>
#include <QTabBar>
#include <QTabWidget>
#include <QToolBar>

#include <cassert>

using namespace mw;

namespace {

int indexForPanelTab(QTabWidget* tabs, PanelTab tab) {
    if (!tabs) {
        return -1;
    }
    const int id = static_cast<int>(tab);
    for (int i = 0; i < tabs->count(); ++i) {
        if (tabs->tabBar()->tabData(i).toInt() == id) {
            return i;
        }
    }
    return -1;
}

bool anyVisibleTab(QTabWidget* tabs) {
    if (!tabs) {
        return false;
    }
    for (int i = 0; i < tabs->count(); ++i) {
        if (tabs->tabBar()->isTabVisible(i)) {
            return true;
        }
    }
    return false;
}

void switchFromClosedTab(QTabWidget* tabs, int closedIndex) {
    if (!tabs || tabs->currentIndex() != closedIndex) {
        return;
    }
    for (int i = 0; i < tabs->count(); ++i) {
        if (tabs->tabBar()->isTabVisible(i)) {
            tabs->setCurrentIndex(i);
            return;
        }
    }
}

}  // namespace

namespace {

bool isOutputPanelTab(PanelTab tab) {
    return tab != PanelTab::Properties;
}

}  // namespace

void MainWindow::showPanelTab(PanelTab tab) {
    QTabWidget* tabs = isOutputPanelTab(tab) ? m_outputTabs : m_sidePanelTabs;
    QDockWidget* dock = isOutputPanelTab(tab) ? m_outputDock : m_sidePanelDock;
    const int index = indexForPanelTab(tabs, tab);
    if (!tabs || !dock || index < 0) {
        return;
    }
    assert(index < tabs->count());
    tabs->tabBar()->setTabVisible(index, true);
    tabs->setCurrentIndex(index);
    const bool wasHidden = dock->isHidden();
    dock->show();
    dock->raise();
    if (wasHidden && dock == m_outputDock && !dock->isFloating()) {
        // Without this the dock opens at the Analyze panel's size hint and takes over half the window
        const int dockHeight = m_outputDockHeight > 0 ? m_outputDockHeight : qMax(220, height() * 30 / 100);
        resizeDocks({m_outputDock}, {dockHeight}, Qt::Vertical);
    }
    syncPanelMenuActions();
}

void MainWindow::hidePanelTab(PanelTab tab) {
    QTabWidget* tabs = isOutputPanelTab(tab) ? m_outputTabs : m_sidePanelTabs;
    QDockWidget* dock = isOutputPanelTab(tab) ? m_outputDock : m_sidePanelDock;
    const int index = indexForPanelTab(tabs, tab);
    if (!tabs || !dock || index < 0) {
        return;
    }
    tabs->tabBar()->setTabVisible(index, false);
    switchFromClosedTab(tabs, index);
    if (!anyVisibleTab(tabs)) {
        if (dock == m_outputDock && dock->isVisible() && !dock->isFloating()) {
            m_outputDockHeight = dock->height();  // reopen at the height the user left it
        }
        dock->hide();
    }
    syncPanelMenuActions();
}

bool MainWindow::isPanelTabVisible(PanelTab tab) const {
    QTabWidget* tabs = isOutputPanelTab(tab) ? m_outputTabs : m_sidePanelTabs;
    const QDockWidget* dock = isOutputPanelTab(tab) ? m_outputDock : m_sidePanelDock;
    const int index = indexForPanelTab(tabs, tab);
    if (!tabs || !dock || index < 0) {
        return false;
    }
    // isHidden, not isVisible: this also runs before the window is first shown
    return !dock->isHidden() && tabs->tabBar()->isTabVisible(index);
}

void MainWindow::syncPanelMenuActions() {
    const auto sync = [this](const char* name, bool checked) {
        if (auto* action = findChild<QAction*>(name)) {
            QSignalBlocker blocker(action);
            action->setChecked(checked);
        }
    };
    sync("view.propertyPanel", isPanelTabVisible(PanelTab::Properties));
    sync("view.analyzePanel", isPanelTabVisible(PanelTab::Analyze));
    sync("view.consolePanel", isPanelTabVisible(PanelTab::Console));
    sync("view.stateSpacePanel", isPanelTabVisible(PanelTab::StateSpace));
    sync("view.objectList", m_objectListDock && !m_objectListDock->isHidden());
    if (const auto* toolbar = findChild<QToolBar*>("mainToolBar")) {
        sync("view.toolbar", !toolbar->isHidden());
    }
}

void MainWindow::showAnalyzeWindow() {
    showPanelTab(PanelTab::Analyze);
}

void MainWindow::placeDefaultDocks() {
    addDockWidget(Qt::RightDockWidgetArea, m_objectListDock);
    addDockWidget(Qt::RightDockWidgetArea, m_sidePanelDock);
    splitDockWidget(m_objectListDock, m_sidePanelDock, Qt::Vertical);
    addDockWidget(Qt::BottomDockWidgetArea, m_outputDock);
    m_objectListDock->show();
    showPanelTab(PanelTab::Properties);
    for (const PanelTab tab : {PanelTab::Analyze, PanelTab::StateSpace, PanelTab::Console}) {
        hidePanelTab(tab);
    }
    resizeDocks({m_objectListDock, m_sidePanelDock}, {1, 1}, Qt::Vertical);  // equal halves
    resizeDocks({m_sidePanelDock}, {320}, Qt::Horizontal);
}

namespace {

constexpr int kWindowLayoutVersion = 3;  // bump when the dock arrangement changes
const PanelTab kAllPanelTabs[] = {PanelTab::Properties, PanelTab::Analyze, PanelTab::StateSpace,
                                  PanelTab::Console};

}  // namespace

void MainWindow::restoreWindowLayout() {
    QSettings settings;
    settings.beginGroup(QStringLiteral("window"));
    if (!restoreGeometry(settings.value(QStringLiteral("geometry")).toByteArray())) {
        const QScreen* screen = this->screen();
        resize(screen ? screen->availableGeometry().size() * 0.8 : QSize(1200, 800));  // size when un-maximized
        setWindowState(windowState() | Qt::WindowMaximized);
    }
    if (settings.value(QStringLiteral("layoutVersion")).toInt() != kWindowLayoutVersion) {
        return;  // first run or older arrangement: keep the defaults from placeDefaultDocks
    }
    const QStringList openTabs = settings.value(QStringLiteral("openPanels")).toStringList();
    for (const PanelTab tab : kAllPanelTabs) {
        if (openTabs.contains(QString::number(static_cast<int>(tab)))) {
            showPanelTab(tab);
        } else {
            hidePanelTab(tab);
        }
    }
    restoreState(settings.value(QStringLiteral("state")).toByteArray(), kWindowLayoutVersion);
    // restoreState may show a dock whose tabs were all closed
    for (QTabWidget* tabs : {m_sidePanelTabs, m_outputTabs}) {
        if (!anyVisibleTab(tabs)) {
            (tabs == m_outputTabs ? m_outputDock : m_sidePanelDock)->hide();
        }
    }
    syncPanelMenuActions();
}

void MainWindow::saveWindowLayout() const {
    QStringList openTabs;
    for (const PanelTab tab : kAllPanelTabs) {
        if (isPanelTabVisible(tab)) {
            openTabs.push_back(QString::number(static_cast<int>(tab)));
        }
    }
    QSettings settings;
    settings.beginGroup(QStringLiteral("window"));
    settings.setValue(QStringLiteral("layoutVersion"), kWindowLayoutVersion);
    settings.setValue(QStringLiteral("geometry"), saveGeometry());
    settings.setValue(QStringLiteral("state"), saveState(kWindowLayoutVersion));
    settings.setValue(QStringLiteral("openPanels"), openTabs);
}
