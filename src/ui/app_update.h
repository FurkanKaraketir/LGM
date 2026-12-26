#pragma once

class MainWindow;

// Installed copies update in place through Sparkle (macOS) or WinSparkle (Windows).
// The portable Windows zip and Linux get a notice that links to the GitHub release page.
// atStartup: stay quiet unless there is an update the user has not skipped or postponed.
void checkForUpdates(MainWindow* window, bool atStartup = false);

// False when this copy has no native updater.
bool checkWithNativeUpdater(MainWindow* window, bool atStartup);
