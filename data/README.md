# Data directory

| Path | Purpose |
| --- | --- |
| `edgecloud.db` | SQLite store created at runtime for measurements, workloads, decisions and experiments |
| `datasets/placement_dataset.csv` | Labelled EDGE/CLOUD training dataset from live dual execution |
| `datasets/experiment_results.csv` | Four-strategy experiment measurements |
| `results/strategy_comparison.csv` | Averages by scenario and strategy |
| `results/strategy_comparison_overall.csv` | Averages by strategy |
| `results/model_metrics.json` | Hold-out metrics, confusion matrices and feature ranges |
| `results/*.png` | Confusion matrices, feature-importance charts and strategy comparison graphs |
| `results/machine.json` | Machine and measurement modes for the saved run |
| `results/eda_class_balance.png` | Placement class balance for the labelled dataset |
| `results/eda_feature_distributions.png` | Feature histograms by measured label |
| `samples/` | Shipped real weather, soil, irrigation, leaf, paddy, UAV and network extracts |
| `samples/plantvillage_eval/` | Fixed PlantVillage slice. The 120/120 score can overlap the reused model's training distribution |
| `samples/plantdoc_eval/` | PlantDoc field-image test subset used as the harder disease evaluation |
| `results/disease_model_eval.json` | Accuracy measured by this project on both evaluation samples |
| `images/` | Optional copies of processed sample images |
| `runtime/` | Current network and load profiles, plus operator uploads |

Regenerate measurements on the current hardware with:

```bash
python scripts/reproduce.py
```
