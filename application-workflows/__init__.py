"""Application Workflows supporting area (NOT an eleventh domain module).

Coordinates multi-module use cases through published interfaces only
(ADR-006). Owns no domain data; contains no domain business rules; must not
bypass published interfaces or access any module's ``internal/`` or tables
directly. Slice 01 scaffold.
"""
