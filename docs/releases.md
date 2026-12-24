# Releasing LGM

Releases are published from [GitHub](https://github.com/FurkanKaraketir/LGM/releases) when you push a version tag.

## Version numbers

Keep these in sync when bumping a release:

| Location | Example |
|----------|---------|
| `CMakeLists.txt` → `project(LGM VERSION …)` | `0.2.0` |
| `vcpkg.json` → `"version"` | `0.2.0` |
| Git tag | `v0.2.0` |
| `README.md` and `wiki/Home.md` → download link and "latest" version | `v0.2.0` |

The app reads its version from CMake via the `LGM_VERSION` compile definition (shown in **Help → About**).

## Release artifacts (per platform)

| Platform | Installer (recommended) | Portable |
|----------|-------------------------|----------|
| Windows | `LGM-x.y.z-win64-setup.exe` (Inno Setup) | `LGM-x.y.z-win64-portable.zip` |
| macOS 13+ (Apple Silicon) | `LGM-x.y.z-macos-arm64.dmg` (drag to Applications) | `LGM-x.y.z-macos-arm64-portable.zip` |
| macOS 13+ (Intel) | `LGM-x.y.z-macos-x86_64.dmg` | `LGM-x.y.z-macos-x86_64-portable.zip` |
| Linux | `LGM-x.y.z-linux-x86_64.AppImage` (chmod +x, run; glibc 2.35+) | — |

## Cut a release

1. Update the version in every location in the table above.
2. Commit and push to `master` (the Build workflow must pass). Optionally run `docs/publication/benchmarks/check.ps1` first to confirm the example analysis output still matches the goldens.
3. Tag and push:

   ```bash
   git tag v0.2.0
   git push origin v0.2.0
   ```

4. The [Build workflow](../.github/workflows/build.yml) builds and packages all platforms with Qt **6.11.0** (same as local dev); for a `v*` tag it then signs the updates and publishes the GitHub Release with generated notes, the seven artifacts above and the three update feeds (`appcast-*.xml`). Every push to `master` and every pull request runs the same build (tests on Linux) and keeps the packages as workflow artifacts versioned `0.0.0-ci`. CI installs Qt via [aqt](https://github.com/miurahr/aqtinstall) from `master` because the released aqt 3.3.0 does not yet support Qt 6.11’s repository layout.

## Local packaging

**Windows** requires [Inno Setup 6](https://jrsoftware.org/isinfo.php) for `setup.exe`. The portable zip is always produced.

```powershell
cmake --preset windows-mingw
cmake --build build
./scripts/package-windows.ps1 -Version 0.2.0
```

```bash
# macOS (.app bundle required)
cmake --preset ci-macos -DLGM_MACOS_BUNDLE=ON
cmake --build build
./scripts/package-macos.sh 0.2.0 build

# Linux (downloads linuxdeploy on first run)
cmake --preset ci-linux
cmake --build build
./scripts/package-linux.sh 0.2.0 build
```

Installer sources:

- Windows: `scripts/installer/LGM.iss`
- macOS: `scripts/package-macos.sh` (`hdiutil` DMG)
- Linux: `scripts/package-linux.sh` (linuxdeploy AppImage)

## Updates in the app

LGM checks for an update at every launch and from **Help → Check for Updates**.

| Copy | Updater | What it does |
|------|---------|--------------|
| macOS | [Sparkle](https://sparkle-project.org/) | Installs `…-portable.zip` over the app and relaunches |
| Windows, installed | [WinSparkle](https://winsparkle.org/) | Runs `…-setup.exe /SILENT`, which reopens LGM |
| Windows portable zip, Linux | GitHub API check | Links to the release page |

LGM 0.5.1 and older only have the GitHub API check, so those users install 0.6.0 by hand once.

The updaters read `appcast-macos-arm64.xml`, `appcast-macos-x86_64.xml` or `appcast-windows.xml` from `releases/latest/download/`. `scripts/make-appcast.py` writes them in the release job, so a release marked as a pre-release is not offered to anyone.

### Update signing key

Every update is signed with one Ed25519 key. The public half is `LGM_UPDATE_PUBLIC_KEY` in `CMakeLists.txt`; the private half is the `SPARKLE_PRIVATE_KEY` GitHub Actions secret and must never be committed. The macOS app has no Apple Developer ID, so this key is the only thing its updates are checked against: **if it is lost, installed copies can never update themselves again**, and whoever holds it can sign an update they will accept. Keep a backup.

The release job stops if the secret is missing, does not match the public key, or if the tag differs from the version in `CMakeLists.txt`.

## Code signing (recommended before wide distribution)

| Platform | Tool |
|----------|------|
| Windows | `signtool` on `setup.exe` and `LGM.exe` |
| macOS | `codesign` + Apple notarization on `.app` / `.dmg` |
| Linux | Optional for AppImage |

Unsigned builds work but trigger SmartScreen / Gatekeeper warnings. Release CI ad-hoc-signs the macOS `.app` after `macdeployqt` (examples live in `Contents/Resources/`; frameworks and binary signed separately). If macOS still blocks a download, remove quarantine: `xattr -cr /Applications/LGM.app`.

## GPL source offer

Each release notes body should link to the matching source tag, e.g. `https://github.com/FurkanKaraketir/LGM/tree/v0.2.0`.
