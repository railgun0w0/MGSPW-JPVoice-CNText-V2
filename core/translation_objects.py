"""Stable translation identities and strict object-addressed lookup.

Copy equivalence must be established before grouping identical coordinates.
Current catalog proves one referenced RBX region per class/file identity.
Japanese text is an integrity check, never an object-mode lookup key.
"""
from __future__ import annotations

SCHEMA = "resource-object-v1"


def object_id(resource_class: str, row: dict) -> str:
    prefix = f"{resource_class}:{row['file_id'].upper()}"
    if resource_class == "YPK_GTT":
        return f"{prefix}:RECORD:{int(row['record_index'])}:SEGMENT:{int(row['segment_index'])}"
    if resource_class == "OHD":
        return f"{prefix}:RECORD:{int(row['record_index'])}"
    if resource_class in ("SLOT_OLANG", "STAGEDAT_OLANG", "LOOSE_OLANG"):
        return f"{prefix}:REF:{int(row['reference_index'])}"
    raise ValueError(f"unsupported object resource class: {resource_class}")


class TranslationTable:
    def __init__(self, resource_class: str, file_id: str, rows: list[dict]):
        self.resource_class = resource_class
        self.file_id = file_id.upper()
        modes = {bool(row.get('object_id')) for row in rows}
        if not rows or len(modes) != 1:
            raise ValueError(f"{resource_class}/{file_id}: empty or mixed identity scheme")
        self.object_mode = modes == {True}
        self.rows = {}
        for row in rows:
            if row.get('file_id', self.file_id).upper() != self.file_id:
                raise ValueError(f"{resource_class}/{file_id}: row file identity mismatch")
            key = row['object_id'] if self.object_mode else row['jpn_text']
            if self.object_mode and not key.startswith(f'{resource_class}:{self.file_id}:'):
                raise ValueError(f"{resource_class}/{file_id}: foreign object_id {key}")
            if key in self.rows:
                raise ValueError(f"{resource_class}/{file_id}: duplicate translation identity {key}")
            self.rows[key] = row

    def resolve(self, master: dict) -> dict:
        key = object_id(self.resource_class, master) if self.object_mode else master['jpn_text']
        if key not in self.rows:
            raise ValueError(f"{self.resource_class}/{self.file_id}: missing translation for {key}")
        result = self.rows[key]
        if result['jpn_text'] != master['jpn_text']:
            raise ValueError(f"{key}: source text mismatch")
        return result

    def text(self, jpn_text: str, **coordinates) -> str:
        master = dict(file_id=self.file_id, jpn_text=jpn_text, **coordinates)
        return self.resolve(master)['cn_text']
