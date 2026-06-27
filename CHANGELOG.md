# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project scaffold: KiCad 10 project (`DreamcastPSU.kicad_pro/.kicad_sch/.kicad_pcb`),
  staged design brief (`DESIGN.md`), BOM skeleton, folder structure, and ThisOldScot
  publishing manifest.
- Stage 1 requirements frozen: rail maxima (3.3 V/5 A, 5 V/5 A, 12 V/2 A), JST VHR-6N
  connector + pinout, 50×150×25 mm bay envelope, optical+ODE support.
- Stage 2 architecture + part selection: USB-C PD front end requests highest PDO in a
  **15–20 V window** (CYPD3177, PG-gated rail enable) instead of the optional 12 V PDO,
  and **all three rails are synchronous bucks** (default 3× Diodes AP64501, spread-spectrum)
  with per-rail LC/ferrite post-filters — no 5 A LDO. Efficiency/thermal budget added (§2).

### Changed
- PD strategy moved from a 12 V contract + 12 V pass-through to a 15–20 V window with a
  regulated 12 V buck, for source-independence on standard cables (resolves the Stage 1
  engineering flags).

### Fixed
