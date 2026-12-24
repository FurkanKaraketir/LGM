#pragma once

#include "state_space.h"

#include <functional>

#include <QWidget>

class GraphScene;
class GraphView;
class QLabel;
class QListWidget;
class QPushButton;
class QVBoxLayout;

namespace lg {

void populateStateSpaceLayout(QVBoxLayout* layout, QWidget* parent, const StateSpaceResult& stateSpace);
void exportStateSpaceMatlabScript(QWidget* parent, const StateSpaceResult& stateSpace);

}  // namespace lg

class AnalyzeWindow : public QWidget {
    Q_OBJECT

public:
    explicit AnalyzeWindow(GraphScene* scene, GraphView* view, QWidget* parent = nullptr);

    void setRefreshCallback(std::function<void()> callback) { m_refreshCallback = std::move(callback); }
    // Word-wrapped labels make the layout height-for-width, and QScrollArea then sizes the panel to that
    // height instead of the dock's; -1 makes it fall back to the minimum size and fill the dock.
    int heightForWidth(int) const override { return -1; }

signals:
    void stateSpaceComputed();

private:
    void refreshNormalTreeSection();
    void refreshValidTreesList();
    void refreshSavedTreesList();
    void runFindNormalTree();
    void runSelectNormalTree();
    void runClearNormalTree();
    void runUseValidTree();
    void runSaveCurrentTree();
    void runRemoveSavedTree();
    void runUseSavedTree();
    void refreshOutputVariablesList();
    void syncOutputVariablesFromList();
    void setAllOutputVariablesChecked(bool checked);
    void runComputeStateSpace();
    void refreshExportMatlabButton();

    GraphScene* m_scene = nullptr;
    GraphView* m_view = nullptr;
    std::function<void()> m_refreshCallback;

    QLabel* m_normalTreeStatus = nullptr;
    QWidget* m_manualTreePanel = nullptr;
    QLabel* m_manualTreeStatus = nullptr;
    QPushButton* m_manualApplyBtn = nullptr;
    QListWidget* m_validTreesList = nullptr;
    QListWidget* m_savedTreesList = nullptr;
    QPushButton* m_saveTreeBtn = nullptr;
    QPushButton* m_removeTreeBtn = nullptr;
    QListWidget* m_outputVariablesList = nullptr;
    QPushButton* m_exportMatlabBtn = nullptr;
};
