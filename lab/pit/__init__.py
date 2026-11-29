"""Point-in-time data layer: bitemporal store, as-of materialisation, source permissions,
level 0 measurement and the adapter interface (DATA-01 of the master development plan).

See docs/lab/PIT_DATA_MODEL.md. Everything shipped and tested here is synthetic: nothing in
this package downloads, reads a real archive or computes an outcome statistic.
"""
STORE = "btc-lab/pit-store/1"
SOURCES = "btc-lab/pit-sources/1"
ZONE_PLAN = "btc-lab/pit-zones/1"
BUILD = "btc-lab/pit-build/1"
LEVEL0 = "btc-lab/pit-level0/1"
NAMESPACE = 105             # random streams are seeded [NAMESPACE, stream, seed] (plan section 6.1)
