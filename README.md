# Analytics_Cup_2_0

<!-- M4e:start -->

### Tableau 1 — Cinq signaux Body Pose retenus pour V1

**140 tests** corrigés ensemble par Benjamini–Hochberg (140 prévus). Les deux labels concernent uniquement la conservation. Le tableau présente l’effet pour un écart-type du signal, l’IC à 95 % et q. Les effets sont des odds ratios pour la conservation et la passe vers l’avant, et des écarts-types d’EPV résiduelle pour la valeur. Les estimations regroupent les niveaux de pression, avec ajustement pour la pression initiale.

| Facteur | Conservation · CIES | Conservation · strict | Passe vers l’avant | Valeur créée |
| --- | --- | --- | --- | --- |
| Inclinaison du tronc | 1.102 [0.972 ; 1.249], q=0.5175 | 1.054 [0.932 ; 1.192], q=0.752 | 0.983 [0.864 ; 1.118], q=0.8916 | 0.014 [-0.035 ; 0.063], q=0.8149 |
| Envergure des bras | 0.801 [0.695 ; 0.922], q=0.06868 | 0.903 [0.797 ; 1.024], q=0.4737 | 1.131 [1.005 ; 1.272], q=0.3342 | -0.016 [-0.068 ; 0.037], q=0.8127 |
| Angle bassin–but (plus grand = moins orienté vers le but) | 1.048 [0.913 ; 1.202], q=0.8127 | 1.011 [0.890 ; 1.149], q=0.9176 | 0.745 [0.658 ; 0.842], q=0.000195 | -0.022 [-0.066 ; 0.022], q=0.7097 |
| Inclinaison du tronc vers le presseur | 0.962 [0.848 ; 1.091], q=0.8127 | 0.919 [0.809 ; 1.043], q=0.5705 | 1.188 [1.042 ; 1.355], q=0.1403 | 0.064 [0.029 ; 0.099], q=0.01685 |
| Protection du ballon | 1.015 [0.876 ; 1.177], q=0.9001 | 1.055 [0.921 ; 1.208], q=0.7616 | 0.845 [0.732 ; 0.976], q=0.2186 | -0.056 [-0.102 ; -0.011], q=0.1868 |

Les valeurs de p, les effectifs, les définitions et le catalogue complet figurent dans l’[annexe M4e](docs/annexe_m4e.md).

Commandes de reproduction depuis la racine du dépôt.

```sh
uv sync --frozen
uv run --frozen python scripts/download_data.py --no-tracking
uv run --frozen python scripts/run_extraction.py
uv run --frozen python scripts/m4e_signal_table.py
```

Les deux dernières commandes acceptent des chemins de données personnalisés. L’extraction et les données restent dans des dossiers ignorés par Git.

<!-- M4e:end -->
