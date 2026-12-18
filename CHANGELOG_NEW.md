# Changelog — Privacy Scribe

All notable changes to Privacy Scribe Desktop.

## [v1.2.0] — 2026-09-01
### Added
- Vocabulary learning (VoiceProfile): learns your distinctive vocabulary (names, jargon) from past dictations and biases faster-whisper/Whisper API decoding via `initial_prompt`
- LicenseTier system (FREE/PRO/LIFETIME) derived from cached `license_type` (Gumroad product/variant name)
- Settings opt-in checkbox: "Learn my vocabulary to improve accuracy" (disabled on Free, enabled on Pro/Lifetime)
- Vocabulary caps: 300 terms (Pro) / 3000 terms (Lifetime)

### Changed
- Worktree XP theme refresh
- Updated landing page with Gumroad checkout (replaced Stripe placeholder)

### Fixed
- Windows download link now points to latest installer (`PrivacyScribe-Setup.exe`) instead of bare `PrivacyScribe.exe` v1.0.0

## [v1.1.1] — 2026-08-22
### Changed
- Version bump for update testing

## [v1.1.0] — 2026-08-22
### Added
- Update checker with GitHub Releases integration
- Auto-update notification in system tray

## [v1.0.0] — 2026-08-18
### Added
- **Full Offline Local Whisper Engine**: Added offline transcription using `faster-whisper` (tiny, base, small, medium, large-v3) with zero cloud dependencies.
- **Hardware-Locked Pro Licensing**: Machine fingerprint verification with offline cached activation and Gumroad integration.
- **Authentic Retro Tape Recorder Acoustics**: Instant physical mechanical latch/release click audio feedback using zero-latency memory buffers.
- **Curated Global Hotkey Presets**: Configurable hotkeys (`Ctrl + Win`, `Ctrl + Shift`, `Ctrl + Alt`, `Ctrl + Space`, `F1-F12`, `Caps Lock`) that work reliably system-wide.
- **Export Capabilities**: Direct transcription export to `.txt`, `.md` (Markdown), and `.srt` (Subtitles).
- **Sound Effects Toggle**: Option in Settings to toggle acoustic feedback.

### Fixed
- Fixed duplicate transcription paste bug by filtering OS key-repeat events and verifying active window focus.
- Eliminated audio popping by transitioning to high-quality synthesized acoustic models.
- Upgraded paste simulation with atomic debouncing to ensure single-keystroke emission into target applications.
- Synchronized standalone distribution build with taskbar launcher.

---

## 2026-07-15

### Added
- Global hotkey, auto-paste, and system tray (#88cec80, #92589ee)
- Property/fuzz tests for WAV header parsing (#7)

### Fixed
- Resolved pre-existing ruff lint errors blocking CI (#b80fec9)
- CI: added ruff as dev dependency for `uv run ruff check` (#715b9fb)

### Docs
- Added START_HERE.md routing back to neural-network hub (#d8f869b)
- Added multi-agent coordination section with kanban reference (#1938f49)

---

## Upcoming (Roadmap)

### v1.3.0 — macOS & Linux Beta
- Native macOS app (Swift/SwiftUI + whisper.cpp)
- Linux AppImage/Flatpak (GTK4 + whisper.cpp)
- Cross-platform license sync

### v1.4.0 — Pro Tier Features
- VoiceProfile vocabulary learning (300 terms Pro / 3000 Lifetime)
- Custom hotkey presets per application
- Advanced formatting modes (code, markdown, legal, medical)
- Snippet expansion via voice commands

### v2.0.0 — Enterprise
- On-prem deployment (Docker/K8s)
- SSO/SAML/OIDC integration
- Audit logging & compliance reporting
- Team license management dashboard