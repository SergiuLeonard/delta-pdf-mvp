# Changelog

All notable changes to the Delta Container Protocol (DCP) and its reference implementation.

## [1.0.0] - 2024-02-15
### Specification
- Released DCP Specification v1.0
- Defined Document Coordinate Space (DCS)
- Defined Delta Schema Versioning (MAJOR.MINOR)
- Defined Container Format (.dcp.pdf)
- Defined Transaction Semantics and Determinism Requirements

## [0.2.0-alpha] - 2024-02-15
### Implementation
- Reference MVP implementation
- Multi-page Delta Engine
- DCP Writer (container generation)
- DCP Reader (extraction and regeneration)
- Tkinter visual selector (viewer.py)
- CLI interface (argparse)

## [0.1.0-dev] - 2024-02-14
### Prototype
- Initial proof-of-concept
- Single-page processing
- Basic whiteout and text overlay
- JSON delta format (unversioned)