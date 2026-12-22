"""Helpers for cutting sprites out of ripped sheets.

Sheets are laid out in grids separated by empty (transparent) gaps, so we
find sprites by looking for runs of non-empty rows / columns instead of
hard-coding pixel coordinates.
"""
import pygame


def _runs(profile, min_gap=1):
    """[(start, end_exclusive)] for each stretch of True, merging gaps < min_gap+1."""
    runs, start, gap = [], None, 0
    for i, on in enumerate(profile):
        if on:
            if start is None:
                start = i
            gap = 0
        elif start is not None:
            gap += 1
            if gap > min_gap:
                runs.append((start, i - gap + 1))
                start, gap = None, 0
    if start is not None:
        runs.append((start, len(profile) - gap))
    return runs


def grid_cells(sheet, region, alpha_min=16, min_gap=1):
    """Split ``region`` (x, y, w, h) into rows of sprite bounding boxes.

    Returns a list of rows; each row is a list of pygame.Rect in sheet coords.
    """
    x0, y0, w, h = region
    sub = sheet.subsurface(pygame.Rect(region))
    mask = pygame.mask.from_surface(sub, alpha_min)
    row_on = [any(mask.get_at((x, y)) for x in range(w)) for y in range(h)]
    rows = []
    for ry0, ry1 in _runs(row_on, min_gap):
        col_on = [any(mask.get_at((x, y)) for y in range(ry0, ry1)) for x in range(w)]
        rows.append([pygame.Rect(x0 + cx0, y0 + ry0, cx1 - cx0, ry1 - ry0)
                     for cx0, cx1 in _runs(col_on, min_gap)])
    return rows


def cut(sheet, rect, pad_to=None):
    """Copy ``rect`` out of the sheet; optionally centre it on a ``pad_to`` canvas
    so every frame of an animation has the same size (no jitter)."""
    img = sheet.subsurface(rect).copy()
    if pad_to is None:
        return img
    canvas = pygame.Surface(pad_to, pygame.SRCALPHA)
    canvas.blit(img, img.get_rect(center=canvas.get_rect().center))
    return canvas
