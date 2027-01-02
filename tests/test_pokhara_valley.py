"""Pure-Python layout verification tests for the outer Pokhara valley blockout.

Run with: python3 -m unittest tests/test_pokhara_valley.py
"""
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render", "setlib", "pokhara_parts"))

import valley_layout as L
import valley_ao as VAO
import valley_particles as VP


def _overlap(a, b, pad=0.0):
    return not (
        a[2] + pad <= b[0]
        or b[2] + pad <= a[0]
        or a[3] + pad <= b[1]
        or b[3] + pad <= a[1]
    )


def _ray_hits_ellipse(p0, p1, cx, cy, rx, ry):
    """Check if the forward ray from p0 through p1 hits ellipse (cx, cy, rx, ry)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    fx, fy = p0[0] - cx, p0[1] - cy
    a = (dx / rx) ** 2 + (dy / ry) ** 2
    b = 2.0 * ((fx * dx) / (rx * rx) + (fy * dy) / (ry * ry))
    c = (fx / rx) ** 2 + (fy / ry) ** 2 - 1.0
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
        return False
    sq = math.sqrt(disc)
    t1 = (-b - sq) / (2.0 * a)
    t2 = (-b + sq) / (2.0 * a)
    return t1 > 0.0 or t2 > 0.0


class TestPokharaValleyLayout(unittest.TestCase):
    def test_no_bpy_imported(self):
        self.assertNotIn("bpy", sys.modules)

    def test_river_bank_envelope(self):
        y = L.RIVER_Y0
        while y <= L.RIVER_Y1 + 1e-6:
            cx = L.river_x(y)
            bw = L.river_half(y) + L.RIVER_BANK_W
            self.assertGreaterEqual(cx - bw, 655.0, f"west bank clip at y={y}: {cx - bw}")
            self.assertLessEqual(cx + bw, 725.0, f"east bank clip at y={y}: {cx + bw}")
            y += 2.0

    def test_landmarks_clear_of_river(self):
        for name in ("city", "bus_park", "bindhyabasini", "prithvi_chowk", "old_airport",
                     "airport", "kahun_danda", "begnas", "rupa"):
            x0, y0, x1, y1 = L.LANDMARK_BOUNDS[name]
            y = max(y0, L.RIVER_Y0)
            while y <= min(y1, L.RIVER_Y1):
                cx = L.river_x(y)
                bw = L.river_half(y) + L.RIVER_BANK_W
                bank_min, bank_max = cx - bw, cx + bw
                hit = not (x1 <= bank_min or x0 >= bank_max)
                self.assertFalse(hit, f"{name} overlaps Seti river bank at y={y}")
                y += 2.0

    def test_no_landmark_overlaps(self):
        keys = list(L.LANDMARK_BOUNDS.keys())
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                ka, kb = keys[i], keys[j]
                self.assertFalse(
                    _overlap(L.LANDMARK_BOUNDS[ka], L.LANDMARK_BOUNDS[kb]),
                    f"overlap between {ka} {L.LANDMARK_BOUNDS[ka]} and {kb} {L.LANDMARK_BOUNDS[kb]}",
                )

    def test_organized_town_and_district_untouched(self):
        for name, rect in L.LANDMARK_BOUNDS.items():
            self.assertFalse(
                _overlap(rect, L.TOWN_BOUNDS),
                f"{name} overlaps organized town {L.TOWN_BOUNDS}",
            )
            self.assertFalse(
                _overlap(rect, L.DISTRICT_BOUNDS),
                f"{name} overlaps organized shop-street district {L.DISTRICT_BOUNDS}",
            )

    def test_tal_barahi_and_hero_sightlines_clear(self):
        tx, ty, tr = L.TAL_BARAHI
        for name in ("peace_pagoda", "pumdikot", "sarangkot"):
            b = L.LANDMARK_BOUNDS[name]
            self.assertFalse(_overlap(b, (tx - tr, ty - tr, tx + tr, ty + tr)), f"{name} covers Tal Barahi")
        for pen in (L.PEACE_PAGODA_PENINSULA, L.PUMDIKOT_PENINSULA):
            self.assertFalse(
                _ray_hits_ellipse(L.HERO_EYE, L.HERO_LOOK, *pen),
                f"peninsula {pen} blocks hero eye->Tal Barahi sightline",
            )
            self.assertFalse(
                _ray_hits_ellipse(L.JETTY_EYE, L.JETTY_LOOK, *pen),
                f"peninsula {pen} blocks jetty->lake sightline",
            )

    def test_city_grid_clears_avenue(self):
        ax0, ay0, ax1, ay1 = L.AVENUE
        for ci, (x0, x1) in enumerate(L.CITY_COLS):
            for ri, (y0, y1) in enumerate(L.CITY_ROWS):
                self.assertFalse(
                    _overlap((x0, y0, x1, y1), (ax0, ay0, ax1, ay1)),
                    f"city block ({ci},{ri}) overlaps avenue",
                )
        for key in L.CITY_SPECIAL_BLOCKS:
            self.assertNotIn(key, L.OLD_BAZAAR_BLOCKS)

    def test_east_lakes_clear_of_airport_highway_and_hills(self):
        for lake in (L.BEGNAS, L.RUPA):
            cx, cy, rx, ry, _ = lake
            self.assertLessEqual(cx + rx + L.LAKE_SAND_PAD, L.EAST_HILLS_MIN_X)
        # Begnas & Rupa stay clear of Kathmandu highway east corridor
        for seg in L.HIGHWAY_KATHMANDU:
            self.assertFalse(_overlap(seg, L.LANDMARK_BOUNDS["begnas"]), f"hwy hits Begnas: {seg}")
            self.assertFalse(_overlap(seg, L.LANDMARK_BOUNDS["rupa"]), f"hwy hits Rupa: {seg}")

    def test_lake_queries(self):
        self.assertTrue(L.in_east_lake(L.BEGNAS[0], L.BEGNAS[1]))
        self.assertTrue(L.in_east_lake(L.RUPA[0], L.RUPA[1]))
        self.assertFalse(L.in_east_lake(L.TAL_BARAHI[0], L.TAL_BARAHI[1]))
        self.assertFalse(L.in_east_lake(L.TERMINAL[0], L.TERMINAL[1]))

    def test_all_landmarks_inside_land_slab(self):
        ex0, ey0, ex1, ey1, _ = L.LAND_EAST
        for name in ("city", "bus_park", "bindhyabasini", "prithvi_chowk", "old_airport",
                     "airport", "kahun_danda", "begnas", "rupa"):
            x0, y0, x1, y1 = L.LANDMARK_BOUNDS[name]
            self.assertGreaterEqual(x0, ex0, name)
            self.assertGreaterEqual(y0, ey0, name)
            self.assertLessEqual(x1, ex1, name)
            self.assertLessEqual(y1, ey1, name)


    def test_displacement_face_subdivision(self):
        quad = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 2.0, 0.0), (0.0, 2.0, 0.0)]
        subs = L.subdivide_face(quad, 1.0)
        self.assertEqual(len(subs), 4)
        self.assertTrue(all(len(f) == 4 for f in subs))
        def poly_area(f):
            a = 0.0
            for k in range(1, len(f) - 1):
                a += abs((f[k][0] - f[0][0]) * (f[k + 1][1] - f[0][1])
                         - (f[k + 1][0] - f[0][0]) * (f[k][1] - f[0][1])) * 0.5
            return a

        area = sum(poly_area(f) for f in subs)
        self.assertAlmostEqual(area, 4.0)
        self.assertEqual(L.subdivide_face(quad, 5.0), [quad])
        tri = [(0.0, 0.0, 0.0), (3.0, 0.0, 0.0), (0.0, 3.0, 0.0)]
        tsubs = L.subdivide_face(tri, 1.6)
        self.assertEqual(len(tsubs), 9)
        self.assertTrue(all(len(f) == 3 for f in tsubs))
        tarea = sum(poly_area(f) for f in tsubs)
        self.assertAlmostEqual(tarea, 4.5)
        for f in tsubs:
            for k in range(3):
                a, b = f[k], f[(k + 1) % 3]
                self.assertLessEqual(math.dist(a, b), 1.6 + 1e-6)


    def test_valley_particles_pure_helpers(self):
        self.assertEqual(VP.wrap(11.0, 0.0, 10.0), 1.0)
        self.assertEqual(VP.wrap(-1.0, 0.0, 10.0), 9.0)
        # spray arc: launches at z0, peaks at mid-cycle, lands back at z0, fades at both ends
        period = 2.0 * 6.0 / VP.GRAVITY
        zs = [VP.spray_state(0.0, 6.0, 0.0, 0.0, 1.0, 0.0, 0.0, t)[2]
              for t in (0.0, 0.5 * period, period)]
        self.assertAlmostEqual(zs[0], 1.0)
        self.assertAlmostEqual(zs[1], 1.0 + 6.0 * 6.0 / (2.0 * VP.GRAVITY))
        self.assertAlmostEqual(zs[2], 1.0)
        self.assertAlmostEqual(VP.spray_state(0.0, 6.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0)[3], 0.0)
        self.assertGreater(VP.spray_state(0.0, 6.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.5 * period)[3], 0.9)
        # motes wrap inside bounds and stay deterministic
        x0, y0, z0, a0 = VP.mote_state(100.0, 20.0, 3.0, 2.5, 0.5, 0.6, 0.2, 4.0)
        x1, y1, z1, a1 = VP.mote_state(100.0, 20.0, 3.0, 2.5, 0.5, 0.6, 0.2, 4.0)
        self.assertEqual((x0, y0, z0, a0), (x1, y1, z1, a1))
        self.assertGreaterEqual(x0, VP.MOTE_BOUNDS[0])
        self.assertLess(x0, VP.MOTE_BOUNDS[1])
        self.assertGreaterEqual(y0, VP.MOTE_BOUNDS[2])
        self.assertLess(y0, VP.MOTE_BOUNDS[3])
        # fireflies wander within radius*2 around base and blink in [0, 1]
        for i in range(20):
            x, y, z, a = VP.firefly_state(i, 0.7, 10.0, -5.0, 2.0, 3.0, 4.0, 1.0, 2.5)
            self.assertLessEqual(abs(x - 10.0), 3.0 * 1.36)
            self.assertLessEqual(abs(y - (-5.0)), 4.0 * 1.31)
            self.assertLessEqual(abs(z - 2.0), 1.0 + 0.12)
            self.assertTrue(0.0 <= a <= 1.0)
        # birds circle at fixed radius around their centre with finite flap
        x, y, z, yaw, flap = VP.bird_state(0.3, 100.0, 50.0, 30.0, 20.0, 12.0, 3.0, 0.2, 5.0)
        self.assertAlmostEqual(((x - 100.0) / 20.0) ** 2 + ((y - 50.0) / 12.0) ** 2, 1.0)
        self.assertLessEqual(abs(z - 30.0), 3.0)
        self.assertEqual((x, y, z, yaw, flap),
                         VP.bird_state(0.3, 100.0, 50.0, 30.0, 20.0, 12.0, 3.0, 0.2, 5.0))
        self.assertTrue(-1.0 <= flap <= 1.0)
        # crossed-quad vertex count matches mesh builder
        pts = VP._point_coords([(1.0, 2.0, 3.0, 0.5)] * 7)
        self.assertEqual(len(pts), 7 * 12 * 3)

    def test_valley_ambient_occlusion_helpers(self):
        self.assertEqual(VAO.ao_factor(0.0), 1.0 - VAO.AO_STRENGTH)
        self.assertEqual(VAO.ao_factor(-1.0), 1.0 - VAO.AO_STRENGTH)
        self.assertEqual(VAO.ao_factor(VAO.AO_HEIGHT), 1.0)
        self.assertEqual(VAO.ao_factor(5.0), 1.0)
        mid = VAO.ao_factor(0.5 * VAO.AO_HEIGHT)
        self.assertAlmostEqual(mid, 1.0 - VAO.AO_STRENGTH * 0.5)
        self.assertEqual(VAO.ao_factor(0.3, strength=0.0), 1.0)
        # only valley building/prop surfaces get contact AO
        for ok in ("valley_city_pbr_plaster_ochre", "valley_city_pbr_roof_tile",
                   "valley_brick_terracotta", "valley_concrete_tower", "valley_w_stone"):
            self.assertTrue(VAO.is_ao_material(ok), ok)
        for no in ("town_stone", "valley_city_pbr_grass", "valley_city_pbr_win_lit",
                   "valley_city_pbr_road", "valley_city_pbr_water_jet", "valley_fx_bird",
                   "valley_city_pbr_awning_red", "valley_moss_lip", "valley_lake"):
            self.assertFalse(VAO.is_ao_material(no), no)


if __name__ == "__main__":
    unittest.main()
