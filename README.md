# Footpath Surface Inventory

Aggregate surface types and missing inspection lengths from synthetic measured segment entries.

![Terminal capture from the bundled sample run](docs/demo.webp)

## Run

Use Python 3.11 or newer. The tools use only the Python standard library.

```sh
python app.py sample.json
python app.py sample.json --json
```

The input is a JSON array of objects with id, route, surface, length_m, and inspected_m. Use plain metre values with up to two decimal places. A missing or null inspected_m means unrecorded. Zero marks a recorded inspection length with the entire segment still outstanding.

The report combines surface labels case-insensitively, gives route and overall totals, and lists outstanding segments from longest to shortest. The machine-readable report uses integer centimetres so totals preserve exact precision. Segment IDs must be unique within each route.

Run `python check.py` to verify the bundled sample and edge cases.
