# Sample data notices

These files are redistributed subsets of public datasets. Full citations are in `docs/DATASETS.md`.

- FarmKit weather, soil moisture, pump and soil-sample extracts: CC BY 4.0, UC Merced Experimental Smart Farm.
- PlantVillage images in `plantvillage/` and `plantvillage_eval/`: CC BY-SA 3.0. Mohanty, Hughes and Salathé, 2016.
- UCI Paddy Dataset extract: CC BY 4.0. DOI 10.24432/C55W3J.
- MaizeMask UAV JPEG tiles: CC BY 4.0. Pham et al., 2026, DOI 10.5281/zenodo.23683960.
- Hawaii rural network extracts: CC BY 4.0. Wang et al., SIGMETRICS 2026.

The pretrained model in `ml/models/disease/` is the MIT-licensed ONNX export from `imaflower/plantvillage-mobilenetv3`.

The leaf-photo checker in `ml/models/leaf_gate/` uses the MobileNetV2 ONNX feature extractor from the ONNX Model Zoo, with a linear probe trained for this project. Test fixtures in `tests/fixtures/leaf_gate/` are Wikimedia Commons photographs used only to check that non-leaf uploads are rejected.
