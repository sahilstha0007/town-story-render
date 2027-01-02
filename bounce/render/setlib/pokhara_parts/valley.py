"""Thin orchestrator for the raw-blocky outer Pokhara valley assembly.

Calls the five disjoint zone modules over `valley_layout` + `valley_kit`:
  city    -> floor slabs, avenue, Prithvi Chowk, highways, city grid, Old Bazaar,
             Spawn Lobby / Bike-Car Rental / Chipledhunga pads, Bindhyabasini, Bus Park, Kahun Danda
  airport -> Old Pokhara Airport + Pokhara Intl Airport (POX)
  gorge   -> Seti River gorge, road bridge, suspension footbridge/zipline, Devi's Falls, Gupteshwor Cave
  west    -> Sarangkot + paragliders, World Peace Pagoda peninsula, Pumdikot Shiva peninsula
  lakes   -> Begnas & Rupa lakes, patchwork fields, scattered pines, shoreline rocks

Organized areas (town, shop-street district, Phewa Lake, Tal Barahi, Himalaya)
are never modified here.
"""
from . import (
    valley_airport,
    valley_ao,
    valley_city,
    valley_gorge,
    valley_kit,
    valley_lakes,
    valley_particles,
    valley_west,
)


def build(rng, lk):
    M = valley_kit.make_materials()
    valley_city.build(M)
    valley_airport.build(M)
    valley_gorge.build(M)
    valley_west.build(M)
    valley_lakes.build(M)
    valley_particles.build(M, lk)
    valley_ao.apply(lk)
