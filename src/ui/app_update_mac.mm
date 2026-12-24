#include "app_update.h"

#import <Sparkle/Sparkle.h>

bool checkWithNativeUpdater(MainWindow*, bool atStartup) {
    static SPUStandardUpdaterController* const controller =
        [[SPUStandardUpdaterController alloc] initWithStartingUpdater:YES
                                                      updaterDelegate:nil
                                                   userDriverDelegate:nil];
    if (!atStartup) {
        [controller checkForUpdates:nil];
    } else if (controller.updater.automaticallyChecksForUpdates) {
        // Sparkle's own schedule is daily; LGM checks at every launch.
        [controller.updater checkForUpdatesInBackground];
    }
    return true;
}
