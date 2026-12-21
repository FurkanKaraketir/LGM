# Quick Start

Linear Graph Modeling is a CAD-style editor for drawing **linear graphs**: nodes, directed branches, and two-port elements on a snapping grid.

## Canvas controls

| Action | Input |
|--------|--------|
| Pan view | Middle mouse drag, or **Space** + left drag |
| Zoom | **Shift** + mouse wheel, **Ctrl++** / **Ctrl+-**, or the zoom control at the bottom right (**Fit** shows the whole graph) |
| Select | **Select** tool, click or rubber-band drag |
| Move node | Drag selected node |
| Add node | **Add Node** tool, click empty canvas |
| Connect nodes | **Add Branch** tool: click source, then target |
| Add two-port | **Add Two-Port** tool: click empty canvas (places four nodes and two port branches) |
| Combine nodes | Select two nodes and press **M**, or drop one node onto another |
| Delete selection | **Delete** or **Backspace** |
| Undo / Redo | **Ctrl+Z** / **Ctrl+Y** (macOS: **⌘Z** / **⇧⌘Z**) |

Branches bow to the left of the directed edge (`from → to`). Multiple branches between the same pair spread perpendicular to the chord.

## Typical workflow

1. Choose a **default domain** (mechanical, electrical, …) from the toolbar or **Settings**.
2. Draw the graph with nodes, branches, and two-ports.
3. Set element parameters in the **Properties** panel (right, under **Objects**) when a branch or two-port is selected.
4. Click **Analyze** (top right of the toolbar) to open the Analyze tab under the canvas; find or pick a **normal tree**, then compute **state space**. Results open in the **State Space** tab next to it.

## Analysis

- **Find All Normal Trees** (**Ctrl+Shift+T**) — automatic tree search; lists the best-ranked trees and highlights the first (green tree twigs, gray co-tree links).
- **Select Normal Tree** — click branches to build a manual tree, then apply. Use **Save** in Analyze to name and store the current twig set for later comparison.
- **Compute State Space** — derives state equations (`ẋ = Ax + Bu`) from a **valid** committed normal tree; check **output variables** first to also get `y = Cx + Du`. If the highlighted tree fails validation, the Analyze status shows the reason — see the Analysis documentation on GitHub for details.
- **Export MATLAB® Script** — after a successful computation, save state-space matrices as a `.m` file for MATLAB®.

For debug output, run the app from a terminal; `[state_space]` lines appear on **stderr** as well as in the log panel.

See **Help → Guides → State-Space Derivation** for the in-app algorithm walkthrough. Source-level detail with file links: [docs/state_space_from_normal_tree.md](../docs/state_space_from_normal_tree.md) on GitHub.

MATLAB and Simulink are registered trademarks of The MathWorks, Inc. See [mathworks.com/trademarks](https://www.mathworks.com/company/trust-center/trademarks.html) for additional trademarks.

## Files

Graphs are saved as `.lgm` JSON documents. Use **File → Open / Save** as usual; recently used files are under **File → Open Recent** and sample graphs under **File → Examples**. The window size and panel arrangement are remembered between sessions; **View → Reset Layout** restores the defaults.
