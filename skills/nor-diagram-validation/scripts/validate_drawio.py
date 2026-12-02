#!/usr/bin/env python3
"""Read native draw.io files and check structure and unaffected-cell preservation."""

import argparse
import base64
import binascii
import json
import math
import sys
from urllib.parse import unquote
import xml.etree.ElementTree as ET
import zlib


def read_pages(path):
    root = ET.parse(path).getroot()
    if root.tag == "mxGraphModel":
        return [("model", {}, root)]
    if root.tag != "mxfile":
        raise ValueError("Expected mxfile or mxGraphModel.")
    pages = []
    for diagram in root.findall("diagram"):
        page_id = diagram.get("id")
        if not page_id:
            raise ValueError("Every diagram page needs an id.")
        model = diagram.find("mxGraphModel")
        if model is None:
            try:
                encoded = base64.b64decode((diagram.text or "").strip(), validate=True)
                xml = unquote(zlib.decompress(encoded, -15).decode("utf-8"))
                model = ET.fromstring(xml)
            except (ValueError, binascii.Error, zlib.error, UnicodeError, ET.ParseError) as exc:
                raise ValueError(f"Page {page_id}: invalid compressed XML: {exc}") from exc
        if model.tag != "mxGraphModel":
            raise ValueError(f"Page {page_id}: expected mxGraphModel.")
        pages.append((page_id, dict(diagram.attrib), model))
    if not pages:
        raise ValueError("No diagram pages found.")
    if len({page[0] for page in pages}) != len(pages):
        raise ValueError("Duplicate page IDs.")
    return pages


def cells_for(page_id, model, errors):
    root = model.find("root")
    if root is None:
        errors.append(f"{page_id}: missing graph root.")
        return {}
    cells = {}
    for element in root:
        cell = element if element.tag == "mxCell" else element.find("mxCell")
        cell_id = element.get("id") or (cell.get("id") if cell is not None else None)
        if cell is None or not cell_id:
            errors.append(f"{page_id}: missing cell or ID.")
            continue
        if element is not cell and cell.get("id") not in (None, cell_id):
            errors.append(f"{page_id}:{cell_id}: wrapper and cell IDs disagree.")
        if cell_id in cells:
            errors.append(f"{page_id}:{cell_id}: duplicate cell ID.")
        cells[cell_id] = (element, cell)
    if "0" not in cells or cells["0"][1].get("parent") is not None:
        errors.append(f"{page_id}: missing/invalid root cell 0.")
    for cell_id, (_, cell) in cells.items():
        parent = cell.get("parent")
        if cell_id != "0" and (parent is None or parent not in cells):
            errors.append(f"{page_id}:{cell_id}: missing/unknown parent {parent}.")
        for endpoint in ("source", "target"):
            reference = cell.get(endpoint)
            if reference is not None and reference not in cells:
                errors.append(f"{page_id}:{cell_id}: unknown {endpoint} {reference}.")
        is_vertex, is_edge = cell.get("vertex") == "1", cell.get("edge") == "1"
        if is_vertex and is_edge:
            errors.append(f"{page_id}:{cell_id}: cannot be both vertex and edge.")
        geometry = cell.find("mxGeometry")
        if is_vertex or is_edge:
            if geometry is None:
                errors.append(f"{page_id}:{cell_id}: missing geometry.")
            else:
                for key in ("x", "y", "width", "height"):
                    raw = geometry.get(key)
                    if raw is None:
                        if is_vertex and key in ("width", "height"):
                            errors.append(f"{page_id}:{cell_id}: missing {key}.")
                        continue
                    try:
                        number = float(raw)
                        valid = math.isfinite(number) and (
                            key not in ("width", "height") or number > 0
                        )
                    except ValueError:
                        valid = False
                    if not valid:
                        errors.append(f"{page_id}:{cell_id}: invalid geometry {key}={raw}.")
                if is_edge and geometry.get("relative") != "1":
                    errors.append(f"{page_id}:{cell_id}: edge geometry must be relative.")
        visited = set()
        ancestor = cell_id
        while ancestor in cells:
            if ancestor in visited:
                errors.append(f"{page_id}:{cell_id}: parent cycle.")
                break
            visited.add(ancestor)
            ancestor = cells[ancestor][1].get("parent")
    return cells


def signature(element):
    return (
        element.tag, tuple(sorted(element.attrib.items())),
        (element.text or "").strip(),
        tuple(signature(child) for child in element),
    )


def validate(path, baseline=None, allowed=()):
    errors, changes = [], []
    try:
        pages = read_pages(path)
        current = {
            page_id: (attrs, model, cells_for(page_id, model, errors))
            for page_id, attrs, model in pages
        }
        if baseline:
            before_pages = read_pages(baseline)
            previous = {
                page_id: (attrs, model, cells_for(page_id, model, errors))
                for page_id, attrs, model in before_pages
            }
            if list(previous) != list(current):
                errors.append("Page addition/removal/reordering requires a separate reviewed workflow.")
            allowed = set(allowed)
            known = {f"{page_id}:{cell_id}" for page_id, (_, _, cells) in previous.items()
                     for cell_id in cells}
            for unknown in sorted(allowed - known):
                errors.append(f"Unknown baseline allowlist entry: {unknown}")
            for page_id, (attrs, model, cells) in previous.items():
                if page_id not in current:
                    continue
                new_attrs, new_model, new_cells = current[page_id]
                if attrs != new_attrs or model.attrib != new_model.attrib:
                    errors.append(f"{page_id}: page/model attributes changed.")
                old_root, new_root = model.find("root"), new_model.find("root")
                if (old_root is not None and new_root is not None
                        and old_root.attrib != new_root.attrib):
                    errors.append(f"{page_id}: graph root attributes changed.")
                old_order = [cell_id for cell_id in cells
                             if f"{page_id}:{cell_id}" not in allowed]
                new_order = [cell_id for cell_id in new_cells if cell_id in cells
                             and f"{page_id}:{cell_id}" not in allowed]
                if old_order != new_order:
                    errors.append(f"{page_id}: unaffected cell order/removal changed.")
                for cell_id, (element, _) in cells.items():
                    key = f"{page_id}:{cell_id}"
                    if cell_id not in new_cells:
                        kind = "removed"
                    elif signature(element) != signature(new_cells[cell_id][0]):
                        kind = "modified"
                    else:
                        continue
                    changes.append({"id": key, "kind": kind})
                    if key not in allowed:
                        errors.append(f"{key}: unapproved {kind} cell.")
                for cell_id in new_cells.keys() - cells.keys():
                    changes.append({"id": f"{page_id}:{cell_id}", "kind": "added"})
        elif allowed:
            errors.append("--allow-change requires --baseline.")
    except (OSError, ValueError, ET.ParseError) as exc:
        errors.append(f"Cannot validate input: {exc}")
    return {"status": "invalid" if errors else "valid", "errors": errors,
            "changes": sorted(changes, key=lambda change: (change["id"], change["kind"]))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("diagram")
    parser.add_argument("--baseline")
    parser.add_argument("--allow-change", action="append", default=[])
    args = parser.parse_args()
    report = validate(args.diagram, args.baseline, args.allow_change)
    print(json.dumps(report, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
